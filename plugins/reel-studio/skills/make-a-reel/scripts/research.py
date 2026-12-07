"""Local, descriptive evidence for one creator and series. Never updates ranking."""
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
import json
import os
from statistics import mean

import creative_memory as memory
import execution
import materials
import session
import techniques

AXES = ("structure", "viewpoint", "payoff")
STYLE = ("composition", "typography", "palette", "pace", "rhythm", "transition", "primary")
WINDOW = 3


def traits(route):
    return {k:memory.norm(v) for k,v in route.get("traits",{}).items()
            if k in AXES+STYLE and memory.text(v)}


def story(route):
    """Keep editorial content, never local paths, raw observations, scores or private notes."""
    return dict(title=route.get("title"), opening=route.get("opening"), ending=route.get("ending"),
                treatment=route.get("treatment"), traits=traits(route),
                beats=[b["action"] for b in route.get("beats",[]) if memory.text(b.get("action"))])


def reading(s,reel):
    """Give a fresh host only the current brief and selected, permitted material."""
    with session.transaction(s.db):
        first=s.latest(reel,"brief")
        if not first:
            raise ValueError("Start a brief first")
        events=[e for e in s.events(reel) if e["id"]>first["id"]]
        sources=materials.evidence(e["data"] for e in events if e["kind"]=="material")
        items=[{k:v for k,v in r.items() if k in
                ("id","kind","anchor","observations","properties","visual","permission")}
               for r in sources["available"]]
        return dict(brief=first["data"]["brief"], constraints=first["data"].get("constraints",[]),
                    limit=first["data"]["limit"], materials=items,
                    gaps=[r["id"] for r in sources["gaps"]],
                    instructions=[{k:e["data"].get(k) for k in ("key","value","avoid","when","reason")}
                                  for e in events if e["kind"]=="feedback" and not e["data"].get("board")],
                    own=[e["data"]["words"] for e in events if e["kind"]=="decision"
                         and e["data"].get("action")=="own" and not e["data"].get("presentation")],
                    task="Write a complete first reading from this packet alone. Include concrete beats, "
                         "editorial traits, runtime and exact copy. Return the plan before any recall.")


def source_key(records):
    """Bind the available selection, independent of local filenames or relinks."""
    rows=materials.evidence(records)["available"]
    return session.digest([{k:r.get(k) for k in ("id","kind","digest","anchor","permission","observations")}
                           for r in sorted(rows,key=lambda r:r["id"])])


def freeze(plan,initial,first,records):
    # The host may have supplied alternatives. Only the first direction is the baseline.
    exact=bool(plan.get("draft_for")) and plan["draft_for"]==first.get("title") and isinstance(plan.get("script"),str)
    runtime=plan.get("runtime",{})
    return dict(direction=first,brief=plan["brief"],tags=plan["tags"],dimensions=memory.dimensions(plan),
                overrides=plan.get("overrides",[]),constraints=initial.get("constraints",[]),
                intent_source=runtime.get("intent_source","unknown"),
                runtime={k:runtime[k] for k in ("situation","materials","constraints","instinct","explore","hypothesis")
                         if memory.text(runtime.get(k))},
                sources=source_key(records),exposure="unknown",script=plan["script"] if exact else None,
                seconds=plan.get("seconds") if exact else None)


def compare(frozen,plan):
    if not frozen or not plan or not plan.get("directions"):
        return None
    before=story(frozen["direction"])
    after=story(plan["directions"][0])
    before.update(script=frozen.get("script"),seconds=frozen.get("seconds"))
    after.update(script=plan.get("script") if plan.get("draft_for")==after["title"] else None,
                 seconds=plan.get("seconds") if plan.get("draft_for")==after["title"] else None)
    known=[k for k in ("opening","beats","ending","treatment","script","seconds")
           if before[k] is not None and after[k] is not None]
    changed=[k for k in known if before[k]!=after[k]]
    shifts=[k for k in AXES+STYLE if k in before["traits"] and k in after["traits"]
            and before["traits"][k]!=after["traits"][k]]
    # Reordering a surviving route is different from changing its actual beats.
    def same_story(route):
        item=story(route)
        return all(item[k]==before[k] for k in ("opening","beats","ending"))
    position=next((i+1 for i,r in enumerate(plan["directions"]) if same_story(r)),None)
    trace=plan.get("_trace",{})
    order=trace.get("with_rules",[])
    baseline=trace.get("without_rules",[])
    old=frozen.get("dimensions",{})
    new=memory.dimensions(plan)
    changed_context=[k for k in ("intent","audience","mode") if old.get(k)!=new.get(k)]
    if "runtime" in frozen:
        changed_context.extend(k for k in ("situation","materials","constraints","instinct","explore","hypothesis")
                               if frozen["runtime"].get(k)!=plan.get("runtime",{}).get(k))
    same_sources=(frozen["sources"]==plan["_sources"] if "sources" in frozen and "_sources" in plan else None)
    return dict(before=before,after=after,changed=changed,compared=known,shifts=shifts,
                original_position=position,same_sources=same_sources,context_change=changed_context,
                context={k:new.get(k) for k in ("intent","audience","mode")},
                exposure=frozen.get("exposure","unknown"),base=baseline,explicit=order,
                trial=trace.get("trial",{}).get("order",order),
                chosen=plan.get("chosen"), rules=sorted(trace.get("rules",{})),
                skipped=[item.get("skipped") for item in trace.get("exceptions",[])],
                reranked=(baseline!=order or bool(trace.get("trial",{}).get("changed"))) if baseline else None)


def group(plan):
    d=memory.dimensions(plan)
    intent=d.get("intent")
    if not intent:
        tags=sorted({memory.norm(t) for t in plan.get("tags",[]) if memory.text(t)})
        if not tags:
            return None
        intent="tags / "+", ".join(tags)
    if not d.get("mode") or not d.get("audience"):
        return None
    return tuple(map(memory.norm,(intent,d["audience"],d["mode"])))


def signature(route):
    t=traits(route)
    if all(k in t for k in AXES):
        return tuple(t[k] for k in AXES)


def distance(items):
    pairs=[sum(x!=y for x,y in zip(a,b))/len(AXES) for a,b in combinations(items,2)]
    return round(mean(pairs),4) if pairs else None


def evolution(records):
    """Avoid treating a retitle, retry, or repeated brief as another independent task."""
    cohorts=defaultdict(dict)
    for row in records:
        if row["context"] and row["pick"] and row["signature"] and row["spread"] is not None:
            grouped=cohorts[row["context"]]
            previous=grouped.get(row["brief_key"])
            if not previous or row["decision"]>previous["decision"]:
                grouped[row["brief_key"]]=row
    summaries=[]
    for key,items in cohorts.items():
        ordered=sorted(items.values(),key=lambda x:x["decision"])
        def window(rows):
            return dict(n=len(rows), offered=round(mean(x["spread"] for x in rows),4),
                        chosen=distance([x["signature"] for x in rows]),
                        events=[r["decision"] for r in rows])
        early=late=None
        signal="waiting"
        if len(ordered)>=2*WINDOW:
            early,late=window(ordered[-2*WINDOW:-WINDOW]),window(ordered[-WINDOW:])
            signal="stable"
            if late["offered"] < early["offered"]:
                signal="narrower offers"
            elif late["chosen"] < early["chosen"]:
                signal="narrower choices"
            elif late["chosen"] > early["chosen"]:
                signal="wider choices"
            elif late["offered"] > early["offered"]:
                signal="wider offers"
        summaries.append(dict(context=key,n=len(ordered),earlier=early,recent=late,signal=signal))
    return sorted(summaries,key=lambda row:-row["n"])


def _case(name,events):
    proposals={e["id"]:e["data"] for e in events if e["kind"]=="board"}
    if not proposals:
        return
    offers={e["id"]:e["data"] for e in events if e["kind"]=="presentation"
            and e["data"].get("board") in proposals}
    replies=[e for e in events if e["kind"]=="decision" and e["data"].get("presentation") in offers
             and offers[e["data"]["presentation"]]["board"]==e["data"].get("board")]
    reply=replies[-1] if replies else None
    response=reply["data"] if reply else {}
    offer=offers[response["presentation"]] if reply else next(reversed(offers.values()),{})
    bid=offer.get("board",next(reversed(proposals)))
    plan=proposals[bid]
    routes={r["title"]:r for r in plan["directions"] if not r.get("missing")}
    available=[routes[t] for t in offer.get("offered",[]) if t in routes]
    pick=response.get("title") if response.get("action") in ("picked","retained") else None
    if pick not in offer.get("offered",[]) or pick not in routes:
        pick=None
    signatures=[signature(r) for r in available]
    spread=distance(signatures) if all(signatures) else None
    def latest(kind):
        return next((e["data"] for e in reversed(events) if e["kind"]==kind),{})
    notes=[e for e in events if e["kind"]=="reflection" and e["data"].get("board") in proposals]
    frozen=latest("freeze")
    review=latest("finish")
    first_plan=next(iter(proposals.values()))
    first_comparison=compare(frozen,first_plan)
    chosen_traits=traits(routes[pick]) if pick else {}
    contrast={}
    for k in STYLE:
        options=[traits(r).get(k) for r in available]
        if pick and all(options) and len(set(options))>1:
            contrast[k]=dict(picked=chosen_traits[k],offered=sorted(set(options)))
    return dict(reel=name,board=bid,brief_key=memory.norm(plan["brief"]),context=group(plan),
                sequence=(None if not first_comparison else
                          "changed" if not first_comparison["original_position"] else
                          "retained" if first_comparison["original_position"]==1 else "moved"),
                first=next(iter(proposals)),revisions=len(proposals)-1,shown=len(offers),
                presented=offer.get("offered",[]),label=offer.get("label"),answer=response.get("action"),
                decision=reply["id"] if reply else None,pick=pick,
                independent=any(e["kind"]=="decision" and e["data"].get("action")=="own"
                                and e["data"].get("presentation") is None for e in events),
                edit=any(e["kind"]=="edit" for e in events),contrast=contrast,
                signature=signature(routes[pick]) if pick else None,spread=spread,
                reflection=notes[-1]["data"] if notes else None,
                visual=review.get("visual"),finished=bool(review),
                comparison=compare(frozen,plan), intent_source=plan.get("runtime",{}).get("intent_source","unknown"))


def profile(cases):
    tally=defaultdict(lambda: [0,0,0])
    for c in cases:
        if not c["context"]:
            continue
        for key,d in c["contrast"].items():
            for value in d["offered"]:
                row=tally[c["context"],key,value]
                row[0]+=1
                if d["picked"]==value:
                    row[1]+=1
                    row[2]+=int(bool(c["label"] and c["label"]==c["pick"]))
    return [dict(context=context,key=key,value=value,available=n,picked=p,recommended=r)
            for (context,key,value),(n,p,r) in sorted(tally.items(), key=lambda x:-x[1][1])]


def report(s,reel):
    with session.transaction(s.db):
        if not s.latest(reel,"freeze"):
            raise ValueError("Freeze the first reading before opening research")
        events=[e for e in s.events() if e["series"]==s.series]
        return project(events,s.series,reel,s.mode)


def project(events,series,reel,mode):
    by_reel=defaultdict(list)
    for e in events:
        if e["series"]==series:
            by_reel[e["reel"]].append(e)
    cases=[c for name,rows in by_reel.items() if (c:=_case(name,rows))]
    cases.sort(key=lambda c:c["first"])
    metrics=evolution(cases)
    visual=profile(cases)
    labelled=[c for c in cases if c["pick"] and c["label"] and c["label"] in c["presented"]]
    reflections=[c["reflection"] for c in cases if c["reflection"]]
    count=Counter(c["answer"] for c in cases if c["answer"])
    latest={e["kind"]:e["data"] for e in by_reel[reel]}
    plan=latest.get("board",{})
    first_board=next((e["data"] for e in by_reel[reel] if e["kind"]=="board"),{})
    hypotheses,_=techniques.evaluate(events,series,reel,plan)
    patterns=[{k:h[k] for k in ("key","value","status","supporting_briefs","conflicting_briefs",
                "reason","context","trial")} for h in hypotheses if h["kind"]=="inferred"]
    def ratings(key):
        values=[r[key] for r in reflections if key in r]
        return dict(n=len(values),mean=round(mean(values),2) if values else None)
    for c in cases:
        for k in ("brief_key","signature","contrast"):
            c.pop(k)
        if c["comparison"]:
            for side in ("before","after"):
                c["comparison"][side].pop("script",None)
                c["comparison"][side].pop("beats",None)
    return dict(format="reel-research/1",mode=mode,series=series,current=reel,window=WINDOW,
                executions=execution.groups(by_reel[reel]),
                cases=cases,windows=metrics,styles=visual,patterns=patterns,
                current_reading=compare(latest.get("freeze"),plan),
                first_proposal=compare(latest.get("freeze"),first_board),
                counts=dict(boards=len(cases),shown=sum(bool(c["shown"]) for c in cases),
                   answered=sum(count.values()),finished=sum(c["finished"] for c in cases),
                   edited=sum(c["edit"] for c in cases),before_offer=sum(c["independent"] for c in cases),
                   sequences=dict(Counter(c["sequence"] for c in cases if c["sequence"])),
                   actions=dict(count),labelled=len(labelled),matched=sum(c["pick"]==c["label"] for c in labelled),
                   reranked=sum(bool((c["comparison"] or {}).get("reranked")) for c in cases)),
                recognition=ratings("recognition"),surprise=ratings("surprise"),freedom=ratings("freedom"))


def guidance(s,reel,plan):
    """Advice only after freeze. Leave inference permission and ranking to the existing system."""
    data=report(s,reel)
    key=group(plan)
    trend=next((w for w in data["windows"] if w["context"]==key),None)
    styles=[v for v in data["styles"] if v["context"]==key]
    task="Keep a viable alternative that challenges one assumption. Leave the creator free to repeat a choice."
    if trend and trend["signal"]=="narrower offers":
        task="The recent offers varied less. Change the cause, viewpoint or ending in one feasible route."
    elif trend and trend["signal"]=="narrower choices":
        task="Choices varied less while offers held or widened. Preserve the familiar option and offer a departure."
    return dict(context=key,trend=trend,styles=styles,task=task)


def page(data=None,nonce=None):
    """One template for the authenticated live view and an explicitly saved offline snapshot."""
    template=Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    payload=json.dumps(data,ensure_ascii=False,allow_nan=False).replace("<","\\u003c")
    return template.replace("@NONCE@",nonce or "offline").replace("@REPORT@",payload)


def export(data,target):
    dest=Path(target)
    if dest.suffix.lower()!=".html":
        raise ValueError("Choose a new HTML file")
    with os.fdopen(os.open(dest,os.O_WRONLY|os.O_EXCL|os.O_CREAT,0o600),"w",encoding="utf-8") as out:
        out.write(page(data))
    return dict(snapshot=str(dest.resolve()),mode=data["mode"])
