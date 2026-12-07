"""Private creative history and editorial decisions for the Make a Reel agent."""
import argparse
from datetime import date, datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import sqlite3
import sys
from urllib.parse import urlparse

import creative_memory as memory
import creative_spec
import exploration
import divergence
import techniques
import session
from storyboard import render
from footage import inspect_media, check, assemble

MODES = ("narrated", "supplied", "silent", "voice-free")
RUBRIC = {"story": 4, "visual": 3, "feasibility": 3, "emotion": 2, "freshness": 1}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, *keys):
    for key in keys:
        require(isinstance(obj.get(key), str) and obj[key].strip(), f"Missing text field {key}")


def tags(items):
    require(isinstance(items, list) and all(isinstance(x, str) and x.strip() for x in items),
            "Tags must be a list of strings")
    return {x.strip().casefold() for x in items}


def web(url):
    parsed = urlparse(url)
    require(parsed.scheme in ("https", "http") and parsed.hostname, "Expected a web link")


def serial(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False)


def base_score(route):
    return sum(route["scores"][k]*w for k,w in RUBRIC.items())


def fingerprint(obj):
    def stable(value):
        if isinstance(value, dict):
            return {k: stable(v) for k,v in sorted(value.items()) if k not in ("rank","fit")}
        if isinstance(value, list):
            return [stable(v) for v in value]
        return value
    # Evidence can change without changing the draft that was approved.
    content = {k: v for k, v in obj.items() if k != "_trace"}
    return hashlib.sha256(serial(stable(content)).encode()).hexdigest()[:12]


def compare(evidence):
    """Use one snapshot per reel/window. A median is descriptive, never a ranking weight."""
    groups = {}
    snapshots = {(r["reel"], r["platform"], r["window"]):r for r in evidence}
    for row in snapshots.values():
        metrics = row["metrics"]
        key = (row["platform"],row["window"],row["length_group"])
        group = groups.setdefault(key, {})
        for name in ("retention_3s_pct","completion_pct","average_watch_s","satisfaction_5"):
            if name in metrics:
                group.setdefault(name,[]).append(metrics[name])
        if metrics.get("reach"):
            for name in ("saves","shares"):
                if name in metrics:
                    group.setdefault(name+"_per_100_reached",[]).append(100*metrics[name]/metrics["reach"])
    result = []
    for (platform,window,length), values in groups.items():
        sample = {k:dict(n=len(v),median=round(median(v),3)) for k,v in values.items() if len(v)>=2}
        if sample:
            result.append(dict(platform=platform,window=window,length_group=length,metrics=sample))
    return result


def editorial(plan):
    """Authorise the chosen story. Keep layout, timing and unused pitches out."""
    route = plan["directions"][0]
    actions = [b["action"] for b in route["beats"]] if plan["mode"] in ("silent", "voice-free") else []
    subject = dict(route=route.get("id",route["title"]), title=plan.get("draft_for"),
                               mode=plan["mode"], script=plan.get("script"), actions=actions,
                               screen=[b.get("text") for b in route["beats"] if b.get("text")],
                               copy=plan.get("screen_copy"), omit=plan.get("omit_captions",False),
                               locks=plan.get("locks",{}))
    if "visual_policy" in plan:
        subject["visual_policy"]=plan["visual_policy"]
    return session.digest(subject)


def needs_revision(choice, plan):
    return choice["action"] in ("reworked", "own", "none") or (
        choice["action"] == "picked" and choice.get("title") != plan.get("draft_for")) or (
        choice["action"] == "rejected" and choice.get("title") == plan.get("draft_for"))


class Studio:
    """One local database per workspace. Creator and series filter every query."""
    def __init__(self, root, creator, series, taste=None):
        self.creator, self.series = creator, series
        self.imported = exploration.load_profile(taste, creator, series) if taste is not None else []
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(root / "history.sqlite3", timeout=10)
        self.root, self.mode, self.branch = root, "production", None
        try:
            self.workspace, self.epoch = session.migrate(root, self.db)
        except Exception:
            self.db.close()
            raise

    def add(self, reel, kind, data):
        now = datetime.now(timezone.utc).isoformat()
        with session.transaction(self.db):
            session.check_access(self)
            event = self.db.execute("INSERT INTO events VALUES(NULL,?,?,?,?,?,?)",
                (self.creator, self.series, reel, kind, now, serial(data))).lastrowid
            self.db.execute("INSERT INTO formats VALUES(?,1)", (event,))
            return event

    def events(self, reel=None):
        session.check_access(self)
        sql = "SELECT id,series,reel,kind,recorded,data FROM events WHERE kind!='removed' AND creator=?"
        params = [self.creator]
        if reel is not None:
            sql += " AND series=? AND reel=?"
            params.extend([self.series, reel])
        for i, series, name, kind, stamp, data in self.db.execute(sql+" ORDER BY id", params):
            yield dict(id=i, series=series, reel=name, kind=kind, recorded=stamp, data=json.loads(data))

    def context(self, reel, query, current=None, overrides=()):
        query = tags(query)
        events = list(self.events())
        recalled = memory.recall(self.imported + events, self.series, reel, query, current or {}, overrides)
        cases, techniques, stats, revisions = {}, {}, {}, {}
        for row in events:
            d, kind = row["data"], row["kind"]
            same = row["series"] == self.series
            if same and kind == "reference":
                techniques[d["url"]] = d
            elif same and kind == "outcome":
                key=(row["reel"], d.get("cut"), d["platform"], d["window"])
                stats.pop(key,None)
                stats[key]=d
            elif same and kind == "board":
                revisions[row["reel"]] = revisions.get(row["reel"],0)+1
                best = d["directions"][0]
                cases[row["reel"]] = dict(reel=row["reel"], brief=d["brief"], title=best["title"],
                    tags=d["tags"], treatment=best["treatment"], why=best["why"], status="proposed",
                    seconds=d.get("seconds"), traits=best["traits"], arc=best["arc"],
                    board=row["id"], runtime=d.get("runtime", {}), chosen=d.get("chosen"),
                    alternatives=[dict(title=r["title"], arc=r["arc"], why=r["why"]) for r in d["directions"][1:]],
                    discarded=d.get("discarded", []))
            elif same and kind in ("approve", "finish") and row["reel"] in cases:
                cases[row["reel"]].update(status=kind, **{k:v for k,v in d.items() if k not in ("status","timeline","source","instruction")})
        def related(items):
            ranked = sorted(reversed(list(items)), key=lambda x: len(tags(x["tags"]) & query), reverse=True)
            return [x for x in ranked if not query or query & tags(x["tags"])][:5]
        evidence = []
        for (name, _, _, _), d in stats.items():
            if name in cases and (not query or query & tags(cases[name]["tags"])):
                seconds = d["seconds"]
                length = "up to 30s" if seconds<=30 else "31-60s" if seconds<=60 else "over 60s"
                evidence.append(dict(reel=name,length_group=length,**d))
        selected = related(c for c in cases.values() if c["reel"] != reel)
        for item in selected:
            item["revisions"] = revisions[item["reel"]] - 1
        reviews = []
        for item in selected:
            if item["revisions"] >= 2:
                reviews.append(dict(reel=item["reel"], action="Inspect repeated revisions for a reusable fix"))
        for ref in related(techniques.values()):
            if ref["status"] == "candidate":
                reviews.append(dict(url=ref["url"], action="Compare this technique against the same beat without it"))
            elif ref["status"] == "tested" and (date.today()-date.fromisoformat(ref["observed"])).days>=90:
                reviews.append(dict(url=ref["url"], action="Recheck the original before citing current performance"))
        recent = [r for r in events if r["series"] == self.series and r["reel"] == reel
                  and r["kind"] not in ("material","job")][-3:]
        return dict(**recalled, cases=selected, research_queue=reviews,
                    techniques=related(x for x in techniques.values() if x["status"] == "tested"),
                    candidates=related(x for x in techniques.values() if x["status"] == "candidate"),
                    outcomes=evidence[-10:], comparisons=compare(evidence),
                    current=[{**e, "data":{k:v for k,v in e["data"].items() if k not in ("timeline","source")}}
                             for e in recent])

    def board(self, reel, plan, target):
        fields(plan, "brief", "takeaway", "audience", "mode")
        require(plan["mode"] in MODES, f"Choose one of {MODES}")
        require(tags(plan["tags"]), "Add at least one story tag")
        memory.validate_plan(plan)
        creative_spec.check_policy(plan.get("visual_policy",{}))
        recall = self.context(reel, plan["tags"], memory.dimensions(plan), plan.get("overrides", []))
        prefs = recall["preferences"]
        routes = plan["directions"]
        require(1 <= len(routes) <= 3, "Use one to three distinct directions")
        seen, openings, sequences = set(), set(), set()
        for route in routes:
            fields(route, "title", "opening", "arc", "treatment", "emotion", "edit", "why", "ending")
            require(route["title"].casefold() not in seen, "Repeated direction")
            seen.add(route["title"].casefold())
            require(len(route["beats"]) >= 3, "Show the opening, turn and ending")
            for beat in route["beats"]:
                fields(beat, "action")
            opening = " ".join(route["opening"].casefold().split())
            sequence = tuple(" ".join(b["action"].casefold().split()) for b in route["beats"])
            require(opening not in openings or sequence not in sequences, "Routes repeat the same opening and action")
            require(len(set(sequence))>=3, "Show three different visual actions")
            openings.add(opening)
            sequences.add(sequence)
            scores = route["scores"]
            require(set(scores) == set(RUBRIC) and all(type(n) is int and 0 <= n <= 4
                    for n in scores.values()), "Score each rubric dimension from 0 to 4")
            require(isinstance(route.get("traits"), dict), "Supply treatment traits")
            matches, conflicts = [], []
            for key, p in prefs.items():
                if key in route["traits"]:
                    hit = route["traits"][key] == p["value"]
                    if p.get("avoid") and not hit:
                        continue
                    (matches if hit and not p.get("avoid") else conflicts).append(key)
            route["fit"] = dict(matches=matches, conflicts=conflicts)
            route["rank"] = base_score(route) + max(-6,min(6,3*(len(matches)-len(conflicts))))
            for ref in route.get("references", []):
                fields(ref, "label", "url")
                web(ref["url"])
        exploratory = any("lens" in route for route in routes)
        contrasts = exploration.contrast(routes) if exploratory else []
        locked = plan.get("chosen")
        require(not locked or any(d["title"] == locked for d in routes), "Chosen title is missing")
        def order(score):
            return sorted(routes, key=lambda d: (not bool(d.get("missing")), score(d),
                          d["scores"]["story"], d["scores"]["visual"]), reverse=True)
        baseline = order(base_score)
        ranked = order(lambda d: d["rank"])
        trace = dict(without_rules=[d["title"] for d in baseline],
                     with_rules=[d["title"] for d in ranked],
                     rules={k: v["event"] for k,v in prefs.items()},
                     exceptions=[dict(event=p["event"], skipped=p["skipped"]) for p in recall["exceptions"]],
                     observations=[r["event"] for r in recall["observations"]])
        if len(routes) > 1:
            trace["divergence"] = divergence.compare(routes, plan.get("reviews"),
                                                     attempt=plan.get("attempt",0))
        if contrasts:
            trace["contrasts"] = contrasts
        if self.imported:
            trace["portable"] = {str(e["id"]):e["data"] for e in self.imported
                                 if e["id"] in trace["rules"].values()}
        _, trial = techniques.evaluate(self.events(),self.series,reel,dict(plan,_trace=trace))
        trace["trial"]=trial
        if trial["used"]:
            ranked.sort(key=lambda d: trial["order"].index(d["title"]))
        plan = dict(plan, directions=sorted(ranked, key=lambda d: d["title"] != locked), _trace=trace)
        routes = plan["directions"]
        selected = routes[0]
        if plan.get("draft_for"):
            require(plan["draft_for"] == selected["title"],
                    "Top route changed to " + selected["title"] + ". Attach its own script before presenting.")
            require(isinstance(plan.get("script"), str), "Include exact copy (empty only for wordless work)")
            if plan["mode"] in ("narrated", "supplied"):
                fields(plan, "script")
            require(isinstance(plan.get("seconds"), (float,int)) and plan["seconds"] > 0, "Include runtime")
        render(plan, target)
        revision = fingerprint(plan)
        last = self.latest(reel, "board")
        if not last or fingerprint(last["data"]) != revision or last["data"].get("_trace") != trace:
            board_id = self.add(reel, "board", plan)
        else:
            board_id = last["id"]
        return dict(revision=revision, board=board_id, trace=trace,
                    recommended=selected["title"], preview=str(target.resolve()),
                    order=[(x["title"],x["fit"]) for x in routes])

    def observe(self, reel, data):
        kind = memory.observation(list(self.events(reel)), data)
        with session.transaction(self.db):
            recorded = self.add(reel, kind, data)
            if kind=="decision":
                techniques.close_conflicts(self,reel)
                board = self.latest(reel,"board")
                if needs_revision(data,board["data"]):
                    self.add(reel,"request",dict(board=board["id"],decision=recorded))
            return recorded

    def feedback(self, reel, key, value, reason, scope="reel", avoid=False, when=(), cut=None):
        fields(dict(key=key, value=value, reason=reason), "key", "value", "reason")
        require(scope in ("creator", "series", "reel"), "Unknown preference scope")
        board = self.latest(reel, "board")
        link = {"board":board["id"] if board else None}
        if cut is not None:
            finished = self.cut(reel,cut)
            link = dict(cut=cut, board=finished["data"]["board"], digest=finished["data"]["digest"])
        return self.add(reel, "feedback", dict(key=key, value=value, reason=reason, scope=scope,
                        avoid=avoid, when=memory.conditions(when), **link))

    def latest(self, reel, kind):
        return next((e for e in reversed(list(self.events(reel))) if e["kind"] == kind), None)

    def copy(self, reel, path):
        plan = self.approved(reel)
        require(plan["mode"] == "narrated", "Only a newly narrated reel needs a synthesis script")
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("x",encoding="utf-8") as out:
            out.write(plan["script"])
        return dict(script=str(path),revision=fingerprint(plan))

    def cut(self, reel, cut):
        result = next((e for e in self.events(reel) if e["id"]==cut and e["kind"]=="finish"),None)
        require(result and type(cut) is int and result["data"].get("digest"), "Choose a verified cut on this reel")
        return result

    def approve(self, reel, revision, origin="cli", instruction="Approve current revision"):
        with session.transaction(self.db):
            return self._approve(reel,revision,origin,instruction)

    def _approve(self,reel,revision,origin,instruction):
        brief = self.latest(reel,"brief")
        require(not brief or brief["data"]["limit"]=="film","This request stops before production")
        last = self.latest(reel, "board")
        require(last and fingerprint(last["data"]) == revision, "The draft has changed. Check the latest version.")
        p = last["data"]
        require(p.get("draft_for"), "A direction alone cannot be approved as a script")
        fields(dict(instruction=instruction),"instruction")
        for event in self.events(reel):
            if event["id"] > last["id"]:
                require(event["kind"] not in ("request","cancel") and not (
                    event["kind"]=="decision" and needs_revision(event["data"], p)),
                    "Revise this draft before approval")
        return self.add(reel,"approve",dict(revision=revision,title=p["draft_for"],mode=p["mode"],
                        subject=editorial(p),board=last["id"],origin=origin,instruction=instruction))

    def approved(self, reel):
        last, approval = self.latest(reel, "board"), self.latest(reel, "approve")
        brief = self.latest(reel,"brief")
        require(not brief or brief["data"]["limit"]=="film","This request stops before production")
        error="No approval recorded for the current draft"
        require(approval and last,error)
        auth = approval["data"]
        if "subject" in auth:
            require(editorial(last["data"]) == auth["subject"],error)
        else:
            require(fingerprint(last["data"])==auth["revision"],error)
        for event in self.events(reel):
            if event["id"] <= approval["id"]:
                continue
            kind,data = event["kind"],event["data"]
            require(kind not in ("request","cancel") and not (
                kind=="decision" and needs_revision(data,last["data"])), error)
            if kind=="board" and "subject" in auth:
                require(editorial(data)==auth["subject"],error)
        return last["data"]

    def reference(self, reel, data):
        fields(data, "url", "observed", "technique", "use_when", "limitation", "status")
        web(data["url"])
        require(date.fromisoformat(data["observed"]) <= date.today(), "Future observation date")
        require(tags(data["tags"]), "Tag the technique")
        require(data["status"] in ("candidate", "tested", "retired"), "Invalid reference status")
        if data["status"] == "tested":
            fields(data, "test", "result")
            require(any(r["kind"]=="reference" and r["data"]["url"]==data["url"]
                        and r["data"]["status"]=="candidate" and r["series"]==self.series
                        for r in self.events()), "Record a candidate before testing")
        techniques.validate_reference(self,data)
        return self.add(reel, "reference",data)

    def outcome(self, reel, data):
        fields(data,"platform","window","observed")
        finished = self.cut(reel,data["cut"]) if "cut" in data else self.latest(reel,"finish")
        require(finished, "Link analytics to a finished reel")
        if finished["data"].get("digest"):
            data.update(cut=finished["id"],digest=finished["data"]["digest"],board=finished["data"]["board"])
        data["seconds"] = finished["data"]["seconds"]
        data["revision"] = finished["data"]["revision"]
        require(date.fromisoformat(data["observed"]) <= date.today(), "Future observation date")
        metrics = data["metrics"]
        require(metrics, "Supply observed metrics")
        for key, value in metrics.items():
            require(key in ("plays","reach","saves","shares","replays","completion_pct","retention_3s_pct",
                        "dropoff_s","satisfaction_5","average_watch_s"), "Unknown metric "+key)
            require(type(value) in (int,float) and math.isfinite(value) and 0 <= value, "Invalid metric")
            if key.endswith("_pct"):
                require(value <= 100, "Percentages range from 0 to 100")
            if key == "satisfaction_5":
                require(value <= 5, "Satisfaction ranges from 0 to 5")
        return self.add(reel, "outcome",data)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path(".reel-studio"))
    cli.add_argument("--creator", default="default")
    cli.add_argument("--series", default="general")
    cli.add_argument("--taste", type=Path, help="Apply a matching profile for this invocation only")
    sub = cli.add_subparsers(dest="cmd",required=True)
    p = sub.add_parser("study")
    p.add_argument("reel")
    p.add_argument("--motion", action="store_true")
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("benchmark")
    p.add_argument("trials", type=Path, nargs="*")
    p.add_argument("--reviews", type=Path)
    sub.add_parser("taste").add_argument("--out", type=Path, required=True)
    p = sub.add_parser("explore")
    p.add_argument("reel")
    p.add_argument("file", type=Path)
    p.add_argument("--out", type=Path, required=True)
    sub.add_parser("pilot").add_argument("--out", type=Path)
    for name in ("context","board","observe","feedback","history","approve","copy","reference","outcome","finish","cut","check"):
        p = sub.add_parser(name)
        p.add_argument("reel")
        if name in ("board","observe","reference","outcome","cut","check","finish"):
            p.add_argument("file",type=Path)
        if name in ("board","cut","copy"):
            p.add_argument("--out",type=Path,required=True)
        if name == "context":
            p.add_argument("tags",nargs="*")
            p.add_argument("--intent")
            p.add_argument("--audience")
            p.add_argument("--mode", choices=MODES)
            p.add_argument("--override", action="append", default=[])
        if name == "feedback":
            p.add_argument("key")
            p.add_argument("value")
            p.add_argument("reason")
            p.add_argument("--scope", choices=["creator","series","reel"], default="reel")
            p.add_argument("--avoid",action="store_true")
            p.add_argument("--when", action="append", default=[], metavar="KEY=VALUE")
        if name == "approve":
            p.add_argument("revision")
    p = sub.add_parser("inspect")
    p.add_argument("media",type=Path,nargs="+")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--samples",type=int,default=5)
    a = cli.parse_args()
    if a.cmd == "inspect":
        return inspect_media(a.media,a.out,a.samples)
    if a.taste and a.cmd not in ("board", "context", "explore"):
        cli.error("--taste applies only to board, context and explore")
    if a.cmd == "benchmark":
        from individuality import attribution, benchmark
        require(a.reviews or a.trials, "Supply trial exports or blind reviews")
        report = benchmark([json.loads(p.read_text(encoding="utf-8")) for p in a.trials]) if a.trials else {}
        if a.reviews:
            report["independent_reviews"] = attribution(json.loads(a.reviews.read_text(encoding="utf-8")))
        return report
    profile = json.loads(a.taste.read_text(encoding="utf-8")) if a.taste else None
    if a.taste:
        require(isinstance(profile, dict), "Invalid profile")
    s = Studio(a.root, a.creator, a.series, profile)
    if a.cmd == "study":
        from individuality import study
        board = s.latest(a.reel, "board")
        require(board, "Create an exploration board first")
        return study(board["data"], a.out, a.motion)
    if a.cmd == "taste":
        data = exploration.profile(s.events(), s.creator, s.series)
        exploration.write_new(a.out, data)
        return dict(rules=len(data["rules"]), path=str(a.out.resolve()))
    if a.cmd == "pilot":
        events = list(s.events())
        report = memory.pilot(events)
        if a.out:
            from pilot_report import render as render_report
            render_report(events, report, a.out)
            report["preview"] = str(a.out.resolve())
        return report
    r = a.reel
    if a.cmd == "context":
        return s.context(r, a.tags, dict(intent=a.intent, audience=a.audience, mode=a.mode), a.override)
    if a.cmd == "history":
        return list(s.events(r))
    if a.cmd == "feedback":
        return s.feedback(r, a.key, a.value, a.reason, a.scope, a.avoid, a.when)
    if a.cmd == "copy":
        return s.copy(r,a.out)
    if a.cmd == "approve":
        return s.approve(r,a.revision)
    data = json.loads(a.file.read_text(encoding="utf-8"))
    if a.cmd == "explore":
        require(isinstance(data, dict) and data.get("mode") in MODES and tags(data.get("tags")), "Invalid brief")
        memory.validate_plan(dict(data, directions=[]))
        tasks = exploration.assignments(s, r, data)
        a.out.mkdir(mode=0o700, parents=True, exist_ok=False)
        for name, task in tasks.items():
            exploration.write_new(a.out/(name+".json"), task)
        return dict(directory=str(a.out.resolve()), draft_order=list(tasks))
    if a.cmd == "observe":
        require(isinstance(data, dict), "Supply one presentation or decision object")
        return s.observe(r, data)
    if a.cmd == "board":
        return s.board(r,data,a.out)
    if a.cmd == "reference":
        return s.reference(r,data)
    if a.cmd == "outcome":
        return s.outcome(r,data)
    plan = s.approved(r)
    if a.cmd == "cut":
        return assemble(data["shots"],a.out)
    report = check(plan,data)
    if a.cmd == "finish":
        require(not report["errors"], serial(report["errors"]))
        fields(data, "review", "lesson")
        s.add(r,"finish",dict(export=data["export"],lesson=data["lesson"],review=data["review"],
                              revision=fingerprint(plan),seconds=report["media"]["seconds"],warnings=report["warnings"],timeline=data))
    if report["errors"]:
        print(serial(report))
        sys.exit(1)
    return report


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2,allow_nan=False))
    except (ValueError,KeyError,TypeError,IndexError,OSError,sqlite3.Error) as exc:
        sys.exit(f"Studio: {exc}")
