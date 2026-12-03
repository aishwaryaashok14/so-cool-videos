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


def fingerprint(obj):
    def stable(value):
        if isinstance(value, dict):
            return {k: stable(v) for k,v in sorted(value.items()) if k not in ("rank","fit")}
        if isinstance(value, list):
            return [stable(v) for v in value]
        return value
    return hashlib.sha256(serial(stable(obj)).encode()).hexdigest()[:12]


def compare(evidence):
    """Use one snapshot per reel/window. A median is descriptive, never a ranking weight."""
    groups = {}
    for row in evidence:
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


class Studio:
    """One local database per workspace. Creator and series filter every query."""
    def __init__(self, root, creator, series):
        self.creator, self.series = creator, series
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.db = sqlite3.connect(root / "history.sqlite3", timeout=10)
        self.db.execute("""CREATE TABLE IF NOT EXISTS events (
          id INTEGER PRIMARY KEY, creator TEXT, series TEXT, reel TEXT,
          kind TEXT, recorded TEXT, data TEXT)""")
        self.db.execute("CREATE INDEX IF NOT EXISTS scope ON events(creator,series,reel,kind)")

    def add(self, reel, kind, data):
        now = datetime.now(timezone.utc).isoformat()
        with self.db:
            return self.db.execute("INSERT INTO events VALUES(NULL,?,?,?,?,?,?)",
                (self.creator, self.series, reel, kind, now, serial(data))).lastrowid

    def events(self, reel=None):
        sql = "SELECT id,series,reel,kind,recorded,data FROM events WHERE creator=?"
        params = [self.creator]
        if reel:
            sql += " AND series=? AND reel=?"
            params.extend([self.series, reel])
        for i, series, name, kind, stamp, data in self.db.execute(sql+" ORDER BY id", params):
            yield dict(id=i, series=series, reel=name, kind=kind, recorded=stamp, data=json.loads(data))

    def context(self, reel, query):
        query = tags(query)
        prefs, cases, techniques, stats, revisions = {}, {}, {}, {}, {}
        for row in self.events():
            d, kind = row["data"], row["kind"]
            same = row["series"] == self.series
            here = same and row["reel"] == reel
            if kind == "feedback":
                scope = d["scope"]
                if scope == "creator" or (scope == "series" and same) or here:
                    prefs[scope, d["key"]] = dict(d, source=row["reel"], event=row["id"])
            elif same and kind == "reference":
                techniques[d["url"]] = d
            elif same and kind == "outcome":
                stats[row["reel"], d["platform"], d["window"]] = d
            elif same and kind == "board":
                revisions[row["reel"]] = revisions.get(row["reel"],0)+1
                best = d["directions"][0]
                cases[row["reel"]] = dict(reel=row["reel"], brief=d["brief"], title=best["title"],
                    tags=d["tags"], treatment=best["treatment"], why=best["why"], status="proposed",
                    seconds=d.get("seconds"), traits=best["traits"], arc=best["arc"])
            elif same and kind in ("approve", "finish") and row["reel"] in cases:
                cases[row["reel"]].update(status=kind, **{k:v for k,v in d.items() if k!="timeline"})
        active = {}
        for scope in ("creator", "series", "reel"):
            for (s, key), pref in prefs.items():
                if s == scope and pref["value"] != "clear":
                    active[key] = pref
        def related(items):
            ranked = sorted(reversed(list(items)), key=lambda x: len(tags(x["tags"]) & query), reverse=True)
            return [x for x in ranked if not query or query & tags(x["tags"])][:5]
        evidence = []
        for (name, _, _), d in stats.items():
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
        return dict(preferences=active, cases=selected, research_queue=reviews,
                    techniques=related(x for x in techniques.values() if x["status"] == "tested"),
                    candidates=related(x for x in techniques.values() if x["status"] == "candidate"),
                    outcomes=evidence[-10:], comparisons=compare(evidence),
                    current=[{**e, "data":{k:v for k,v in e["data"].items() if k!="timeline"}}
                             for e in list(self.events(reel))[-3:]])

    def board(self, reel, plan, target):
        fields(plan, "brief", "takeaway", "audience", "mode")
        require(plan["mode"] in MODES, f"Choose one of {MODES}")
        require(tags(plan["tags"]), "Add at least one story tag")
        prefs = self.context(reel, plan["tags"])["preferences"]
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
                if key in route["traits"] and key not in plan.get("overrides", []):
                    hit = route["traits"][key] == p["value"]
                    if p.get("avoid") and not hit:
                        continue
                    (matches if hit and not p.get("avoid") else conflicts).append(key)
            route["fit"] = dict(matches=matches, conflicts=conflicts)
            route["rank"] = sum(scores[k]*w for k,w in RUBRIC.items()) + max(-6,min(6,3*(len(matches)-len(conflicts))))
            for ref in route.get("references", []):
                fields(ref, "label", "url")
                web(ref["url"])
        locked = plan.get("chosen")
        require(not locked or any(d["title"] == locked for d in routes), "Chosen title is missing")
        routes.sort(key=lambda d: (d["title"] == locked, not bool(d.get("missing")),
                    d["rank"], d["scores"]["story"], d["scores"]["visual"]), reverse=True)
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
        if not last or fingerprint(last["data"]) != revision:
            self.add(reel, "board", plan)
        return dict(revision=revision, recommended=selected["title"], preview=str(target.resolve()),
                    order=[(x["title"],x["fit"]) for x in routes])

    def latest(self, reel, kind):
        return next((e for e in reversed(list(self.events(reel))) if e["kind"] == kind), None)

    def copy(self, reel, path):
        plan = self.approved(reel)
        require(plan["mode"] == "narrated", "Only a newly narrated reel needs a synthesis script")
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("x",encoding="utf-8") as out:
            out.write(plan["script"])
        return dict(script=str(path),revision=fingerprint(plan))

    def approve(self, reel, revision):
        last = self.latest(reel, "board")
        require(last and fingerprint(last["data"]) == revision, "The draft has changed. Check the latest version.")
        p = last["data"]
        require(p.get("draft_for"), "A direction alone cannot be approved as a script")
        return self.add(reel,"approve",dict(revision=revision,title=p["draft_for"],mode=p["mode"]))

    def approved(self, reel):
        last, approval = self.latest(reel, "board"), self.latest(reel, "approve")
        require(approval and last and fingerprint(last["data"]) == approval["data"]["revision"],
                "No approval recorded for the current draft")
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
        return self.add(reel, "reference",data)

    def outcome(self, reel, data):
        fields(data,"platform","window","observed")
        finished = self.latest(reel,"finish")
        require(finished, "Link analytics to a finished reel")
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
    sub = cli.add_subparsers(dest="cmd",required=True)
    for name in ("context","board","feedback","history","approve","copy","reference","outcome","finish","cut","check"):
        p = sub.add_parser(name)
        p.add_argument("reel")
        if name in ("board","reference","outcome","cut","check","finish"):
            p.add_argument("file",type=Path)
        if name in ("board","cut","copy"):
            p.add_argument("--out",type=Path,required=True)
        if name == "context":
            p.add_argument("tags",nargs="*")
        if name == "feedback":
            p.add_argument("key")
            p.add_argument("value")
            p.add_argument("reason")
            p.add_argument("--scope", choices=["creator","series","reel"], default="reel")
            p.add_argument("--avoid",action="store_true")
        if name == "approve":
            p.add_argument("revision")
    p = sub.add_parser("inspect")
    p.add_argument("media",type=Path,nargs="+")
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--samples",type=int,default=5)
    a = cli.parse_args()
    if a.cmd == "inspect":
        return inspect_media(a.media,a.out,a.samples)
    s = Studio(a.root,a.creator,a.series)
    r = a.reel
    if a.cmd == "context":
        return s.context(r,a.tags)
    if a.cmd == "history":
        return list(s.events(r))
    if a.cmd == "feedback":
        return s.add(r,"feedback",dict(key=a.key,value=a.value,reason=a.reason,scope=a.scope,avoid=a.avoid))
    if a.cmd == "copy":
        return s.copy(r,a.out)
    if a.cmd == "approve":
        return s.approve(r,a.revision)
    data = json.loads(a.file.read_text(encoding="utf-8"))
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
