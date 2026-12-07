"""Shared project actions for the host agent, command line and local studio."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import secrets
import sqlite3
import sys

import adapters
import execution
import creative_memory
import exploration
import session
import jobs
import takes
import techniques
import materials
import divergence
import research
import shutil
from studio import require, fields, fingerprint, needs_revision


def state(s, reel):
    """A snapshot is a projection, never a new presentation or approval."""
    with session.transaction(s.db):
        return _snapshot(s,reel)


def _snapshot(s,reel):
    events = list(s.events(reel))
    last = {e["kind"]: e for e in events}
    brief = last.get("brief")
    board = last.get("board")
    plan = board["data"] if board else None
    offer = last.get("presentation")
    if offer and (not board or offer["data"]["board"] != board["id"]):
        offer = None
    choice = last.get("decision")
    status = "empty"
    if brief:
        status = "awaiting_host" if "freeze" not in last else "awaiting_draft"
    if board:
        status = "draft"
        try:
            s.approved(reel)
            status = "approved"
        except ValueError:
            pass
        if choice and choice["id"] > board["id"] and needs_revision(choice["data"], plan):
            status = "awaiting_revision"
    job = last.get("job",{}).get("data")
    review = None
    if status=="approved" and job and job["board"]==board["id"] and job["approval"]==last["approve"]["id"]:
        if job["status"]=="review":
            status="review"
            review={k:job[k] for k in ("export","digest","seconds","warnings","build")}
            if len(job.get("engine",[]))==3:
                review["execution"]=job["engine"][2]
            if last.get("finish",{}).get("data",{}).get("build")==job["build"]:
                status="finished"
                review=None
        elif job["status"]=="rendering":
            status="rendering"
    else:
        job=None
    for e in events:
        if e["id"]>last.get("board",{}).get("id",0):
            if e["kind"]=="request":
                status="awaiting_revision"
            if e["kind"]=="cancel":
                status="cancelled"
    result = dict(reel=reel, version=session.version(s,reel), status=status,
                  mode=s.mode, branch=s.branch, brief=brief["data"] if brief else None,
                  board=board["id"] if board else None, plan=plan,
                  revision=fingerprint(plan) if plan else None,
                  presentation=offer["id"] if offer else None, offer=offer["data"] if offer else None,
                  decision=choice["data"] if choice else None,
                  request=last.get("request",{}).get("data"), review=review,
                  job={k:job[k] for k in ("status","build")} if job else None,
                  memory=[e for e in events if e["kind"] in ("decision","feedback","reflection","edit")],
                  hypotheses=techniques.evaluate(s.events(),s.series,reel,plan)[0] if plan else [],
                  frozen=last.get("freeze",{}).get("data"),
                  cuts=[dict(id=e["id"], **{k:e["data"].get(k) for k in
                       ("digest","seconds","revision","review","export","build")})
                        for e in events if e["kind"]=="finish"])
    pending=takes.pending(s,reel)
    if pending:
        result["job"]={**(result["job"] or {}),"pending":pending,"outstanding":True}
    if brief:
        if "freeze" in last:
            rules=creative_memory.recall(list(s.events()),s.series,reel,
                     {str(t).casefold() for t in result["frozen"].get("tags",[])},
                     result["frozen"].get("dimensions",{}),result["frozen"].get("overrides",[]))["preferences"]
            rejected=[dict(property=k,value=r["value"]) for k,r in rules.items() if r.get("avoid")]
        else:
            rejected=[dict(property=e["data"]["key"],value=e["data"]["value"])
                      for e in events if e["kind"]=="feedback" and e["data"].get("avoid")]
        result["materials"]=materials.evidence(jobs.records(s,reel),excluded=rejected)
    if status=="awaiting_host":
        result["task"] = "Draft one interpretation using current evidence alone. Save it with freeze."
    elif status in ("awaiting_draft","awaiting_revision"):
        result["task"] = "Host needed. Read the frozen brief and latest response. Return an exact draft."
    return result


def context(s,reel):
    with session.transaction(s.db):
        frozen=s.latest(reel,"freeze")
        require(frozen,"Freeze this story before retrieving preferences")
        d=frozen["data"]
        ctx=s.context(reel,d.get("tags",[]),d.get("dimensions"),d.get("overrides",[]))
        dims=d.get("dimensions",{})
        target=dict(tags=d.get("tags",[]),mode=dims.get("mode"),audience=dims.get("audience"),
                    runtime={"intent":dims.get("intent")})
        return dict(ctx,research=research.guidance(s,reel,target))


def draft(s,reel,data,initial):
    frozen=s.latest(reel,"freeze")
    require(frozen, "Freeze the first interpretation before retrieving preferences")
    p=deepcopy(data["plan"])
    require(p["brief"]==initial["brief"],"The brief changed. Start a different reel.")
    previous=s.latest(reel,"board")
    choice=s.latest(reel,"decision")
    if previous and choice and choice["id"]>previous["id"]:
        decision=choice["data"]
        if decision["action"]=="picked":
            require(p.get("draft_for")==decision["title"]==p.get("chosen"),
                    "Write the selected direction's own draft")
        if needs_revision(decision,previous["data"]):
            require(p.get("script")!=previous["data"].get("script") or
                    p["directions"][0]["beats"]!=previous["data"]["directions"][0]["beats"],
                    "Revise the actual wording or beats before resubmitting")
    if previous:
        pending = [e for e in s.events(reel) if e["kind"] in ("request","cancel") and e["id"]>previous["id"]]
        if pending:
            require(fingerprint(p)!=fingerprint(previous["data"]), "Submit the requested revision")
    by_title={d["title"]:d.get("id") for d in previous["data"]["directions"]} if previous else {}
    for route in p["directions"]:
        route.setdefault("id", by_title.get(route["title"]) or secrets.token_hex(8))
    require(len({r["id"] for r in p["directions"]})==len(p["directions"]), "Duplicate route identity")
    require(p.get("draft_for") or initial["limit"]=="board","Attach the exact draft")
    index={r["id"]:r for r in jobs.records(s,reel)}
    p["_sources"]=research.source_key(index.values())
    for route in p["directions"]:
        for beat in route["beats"]:
            if beat.get("clip") or beat.get("material"):
                record=index.get(beat.get("material"))
                require(record,"Select permitted material before previewing a frame")
                materials.validate(record)
                require(record["kind"] in materials.CLIPS and beat.get("clip",record["path"])==record["path"],
                        "Use an inspected clip")
                start,end=record["anchor"]["interval"]
                require(start<=beat.get("at",0)<end,"Frame falls outside the selection")
                beat.update(clip=record["path"],clip_digest=record["digest"],crop=record["anchor"]["crop"])
    if len(p["directions"])>1:
        attempt=sum(1 for e in s.events(reel) if e["kind"]=="retry")
        p["attempt"]=min(2,attempt)
        check=divergence.compare(p["directions"],p.get("reviews"),attempt=p["attempt"])
        if any(pair["source"]=="review" and pair["status"]=="repeated" for pair in check["pairs"]):
            require(attempt<2,"Keep fewer distinct choices after two attempts")
            s.add(reel,"retry",dict(attempt=attempt+1))
            return {"replace":check}
    target=s.root/"boards"/(session.digest([s.creator,s.series,reel,p])+".html")
    s.board(reel,p,target)
    return {"preview":str(target)}


def change(s,reel,data,origin):
    action=data["action"]
    initial=s.latest(reel,"brief")
    if action=="start":
        if s.mode=="temporary":
            require(not any(e["reel"]!=reel for e in s.events()),"Start a separate temporary branch")
        require(not initial and not s.latest(reel,"board"),"Choose a new reel ID")
        fields(data,"brief")
        limit=data.get("limit","film")
        require(limit in ("film","draft","board"),"Unknown scope")
        s.add(reel,"brief",dict(brief=data["brief"],limit=limit,exposure="unknown",
                constraints=data.get("constraints",[])))
        return {}
    require(initial,"Start with a brief")
    initial=initial["data"]
    if action in ("material","relink","revoke"):
        if action=="material":
            row=materials.capture(dict(data["spec"],scope=[s.creator,s.series,reel]))
        else:
            row=next((r for r in jobs.records(s,reel) if r["id"]==data["id"]),None)
            require(row,"Unknown material")
            row=materials.revoke(row) if action=="revoke" else materials.relink(row,data["path"])
        s.add(reel,"material",row)
    elif action=="independent":
        fields(data,"words")
        require(not s.latest(reel,"presentation"),"Use an own response after seeing proposals")
        s.add(reel,"decision",dict(action="own",words=data["words"]))
    elif action=="freeze":
        require(not s.latest(reel,"freeze"),"The initial direction is already frozen")
        p=data["plan"]
        require(p["brief"]==initial["brief"],"Use the current brief")
        first=p["directions"][0]
        fields(first,"opening","ending","why")
        require(len(first["beats"])>=3,"Include opening, turn and ending")
        for beat in first["beats"]:
            fields(beat,"action")
        s.add(reel,"freeze",research.freeze(p,initial,first,jobs.records(s,reel)))
        packets=exploration.assignments(s,reel,p)
        return {"packets":{k:v for k,v in packets.items() if k!="contextual"},
                "research":research.guidance(s,reel,p)}
    elif action=="draft":
        return draft(s,reel,data,initial)
    elif action=="edit":
        board=s.latest(reel,"board")
        require(board,"Wait for the host draft")
        p=deepcopy(board["data"])
        route=p["directions"][0]
        beats=data["beats"]
        require(isinstance(beats,list) and len(beats)==len(route["beats"]) and
                all(isinstance(b,str) and b.strip() for b in beats),"Edit each visible beat")
        p["script"]=data["script"]
        for b,words in zip(route["beats"],beats):
            b["action"]=words
        route["opening"],route["ending"]=beats[0],beats[-1]
        p["chosen"]=p["draft_for"]=route["title"]
        p.pop("reviews",None)
        changed_copy=p.get("script")!=board["data"].get("script")
        changed_beats=[i+1 for i,(old,new) in enumerate(zip(board["data"]["directions"][0]["beats"],beats))
                       if old["action"]!=new]
        require(changed_copy or changed_beats,"Change the copy or a beat before saving")
        result=draft(s,reel,{"plan":p},initial)
        if "preview" in result:
            s.add(reel,"edit",dict(board=board["id"],revision=s.latest(reel,"board")["id"],
                                   script=changed_copy,beats=changed_beats,origin=origin))
        return result
    elif action=="reflect":
        board=s.latest(reel,"board")
        require(board and type(data.get("board")) is int and data["board"]==board["id"],"Choose the current board")
        ratings={k:data[k] for k in ("recognition","surprise","freedom") if k in data}
        require(ratings and all(type(v) is int and 1<=v<=5 for v in ratings.values()),
                "Rate at least one question from 1 to 5")
        s.add(reel,"reflection",dict(board=board["id"],**ratings))
    elif action=="request":
        fields(data,"words")
        s.add(reel,"request",dict(words=data["words"]))
    elif action=="reject_voice":
        fields(data,"reason")
        takes.reject(s,reel,data["reason"])
        s.add(reel,"request",dict(words=data["reason"],kind="voice"))
    elif action=="cancel":
        s.add(reel,"cancel",dict(reason=data.get("reason","Stopped by creator")))
    elif action in ("present","decide"):
        snapshot=state(s,reel)
        row={"board":snapshot["board"]}
        if action=="present":
            row.update(offered=data["offered"],label=data["label"])
        else:
            row.update(presentation=snapshot["presentation"],action=data["choice"])
            row.update({k:data[k] for k in ("words","title") if k in data})
        s.observe(reel,row)
    elif action=="approve":
        require(initial["limit"]=="film","This request stops before production")
        require(state(s,reel)["status"]=="draft","The exact current draft must be ready")
        require(origin=="ui" or str(data.get("instruction","")).strip(),"Record the creator's approval")
        s.approve(reel,data["revision"],origin=origin,instruction=data.get("instruction","Approve this version"))
    elif action=="feedback":
        s.feedback(reel,data["key"],data["value"],data["reason"],data.get("scope","reel"),
                   data.get("avoid",False),data.get("when",[]),cut=data.get("cut"))
    elif action=="outcome":
        s.outcome(reel,{k:v for k,v in data.items() if k!="action"})
    elif action=="finish":
        jobs.finish(s,reel,data)
    elif action=="control":
        techniques.control(s,reel,data["id"],data["decision"])
    elif action=="compare":
        techniques.compare(s,reel,**{k:v for k,v in data.items() if k!="action"})
    elif action=="forget":
        return session.forget(s,reel,data["event"])
    else:
        raise ValueError("Unknown project action")
    return {}


def act(s,reel,data,expected,op=None,origin="host"):
    op=op or secrets.token_hex(16)
    if data["action"]=="render":
        jobs.perform(s,reel,data,expected,op)
        return state(s,reel)
    if data["action"] in ("synthesize","reconcile"):
        result=takes.perform(s,reel,data,expected,op)
        if s.mode=="temporary" and data["action"]=="reconcile" and not s.latest(reel,"brief") and not s.latest(reel,"board"):
            return {**purge(s,reel,session.version(s,reel)),**result}
        return {**state(s,reel),**result}
    if data["action"]=="purge" or (s.mode=="temporary" and data["action"]=="cancel"):
        return purge(s,reel,expected)
    # A retry must never restore an earlier display after rights changed.
    with session.transaction(s.db):
        def apply():
            return dict(extra=change(s,reel,data,origin),version=session.version(s,reel))
        saved=session.transact(s,reel,expected,op,data,apply)
        snapshot=state(s,reel)
        extra=saved.get("extra",{}) if saved.get("version")==snapshot["version"] else {}
        return {**extra,**snapshot}


def purge(s,reel,expected):
    require(s.mode=="temporary","Only temporary branches can be purged")
    with session.transaction(s.db):
        require(expected==session.version(s,reel),"Refresh before removing the branch")
        require(not any(e["reel"]!=reel or e["series"]!=s.series for e in s.events()),
                "Choose the correct private project before removal")
        pending=takes.pending(s,reel)
        session.invalidate(s)
    s.db.close()
    shutil.rmtree(s.root)
    return dict(status="removed",pending=pending)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(".reel-studio"))
    parser.add_argument("--creator",default="default")
    parser.add_argument("--series",default="general")
    parser.add_argument("--mode",choices=["production","temporary","rehearsal"],default="production")
    parser.add_argument("--branch")
    parser.add_argument("--version")
    parser.add_argument("--op")
    parser.add_argument("--out",type=Path,help="New private JSON file for a portable handoff")
    parser.add_argument("--limit",choices=["film","draft","board"],default="film")
    parser.add_argument("reel")
    parser.add_argument("action",nargs="?",default="status")
    parser.add_argument("input",nargs="?",help="Story for start, otherwise a JSON file or - for stdin")
    a=parser.parse_args()
    if a.mode!="production" and a.action!="start" and not a.branch:
        parser.error("Supply the private branch returned by start")
    s=session.open_studio(a.root,a.creator,a.series,a.mode,a.branch)
    try:
        if a.action in ("spec","adapt","options","variations"):
            with session.transaction(s.db):
                if a.action=="variations":
                    result=execution.groups(s.events(a.reel))
                else:
                    target=(a.input or "auto") if a.action=="adapt" else a.action
                    result=execution.project(s,a.reel,target)
            return adapters.save(result,a.out)
        if a.out:
            parser.error("Use --out only with spec, adapt, options or variations")
        if a.action=="reading":
            return research.reading(s,a.reel)
        if a.action=="research":
            data=research.report(s,a.reel)
            return research.export(data,a.input) if a.input else data
        if a.action=="context":
            return context(s,a.reel)
        if a.action=="status":
            return state(s,a.reel)
        if a.action=="start":
            data={"brief":a.input,"limit":a.limit}
        else:
            if not a.version:
                parser.error("Pass --version from the last response. Refresh status on a conflict.")
            data=json.load(sys.stdin) if a.input=="-" else (
                json.loads(Path(a.input).read_text()) if a.input else {})
        return act(s,a.reel,dict(data,action=a.action),a.version or session.version(s,a.reel),a.op)
    finally:
        s.db.close()


if __name__=="__main__":
    try:
        print(json.dumps(main(),ensure_ascii=False,indent=2,allow_nan=False))
    except (KeyError,IndexError,TypeError,ValueError,OSError,sqlite3.Error) as e:
        sys.exit(f"Studio: {e}")
