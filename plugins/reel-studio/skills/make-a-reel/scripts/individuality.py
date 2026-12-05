"""Blind comparison and descriptive analysis of separately exported, voluntary trials."""
import base64
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
from statistics import mean
from tempfile import TemporaryDirectory

from exploration import AXES, ROLES, canonical, check, contrast
from footage import assemble, frame, probe, run

VERSION = "whose-taste/1"


def digest(data):
    packed = json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(packed.encode()).hexdigest()[:24]


def movie(beats, root):
    shots = []
    for beat in beats:
        start, seconds = beat.get("at", 0), beat.get("duration", 2)
        check(type(start) in (float,int) and type(seconds) in (float,int) and seconds > 0,
              "Each beat needs a positive duration and numeric start")
        shots.append({"source":beat["clip"], "in":start, "out":start+seconds})
    cut = root/"selects.mp4"
    assemble(shots, cut)
    run("ffmpeg", "-v", "error", "-nostdin", "-i", cut, "-an", "-vf", "scale=360:640",
               "-map_metadata", "-1", "-c:v", "libx264", "-crf", "22", "-movflags", "+faststart",
               root/"small.mp4")
    info = probe(root/"small.mp4")
    check(info["video"] == "h264" and not info["audio"], "Expected silent H.264")
    data = (root/"small.mp4").read_bytes()
    return dict(seconds=info["seconds"], poster=frame(cut,0),
                video="data:video/mp4;base64,"+base64.b64encode(data).decode("ascii"))


def study(plan, target, motion=False):
    routes = plan["directions"]
    contrast(routes)
    check(not plan.get("chosen"), "Use a board prepared before the creator chose")
    check(target.suffix.lower() == ".html", "Use an HTML study path")
    check(not any(d.get("missing") for d in routes), "Resolve missing material before testing")
    picks = {}
    for route in routes:
        if motion:
            check(all(b.get("clip") for b in route["beats"]), "Each motion beat needs existing footage")
            with TemporaryDirectory() as tmp:
                material = movie(route["beats"], Path(tmp))
        else:
            material = dict(beats=[b["action"] for b in route["beats"]], opening=route["opening"])
        picks[route["lens"]] = dict(title=route["title"], explanation=route["departure"],
                                     axes={k:canonical(route["traits"][k]) for k in AXES}, **material)
    if motion:
        times = [p["seconds"] for p in picks.values()]
        check(max(times)-min(times) < .05, "Match the three cut durations to one frame")
    stimuli = [digest({k:v for k,v in option.items() if k in ("video","opening","beats")})
               for option in picks.values()]
    check(len(set(stimuli)) == 3, "Two study stimuli are identical")
    payload = dict(format=VERSION, brief=plan["brief"], recommended=routes[0]["lens"], cuts=picks)
    payload["task"] = digest(payload)
    template = Path(__file__).with_name("comparison.html").read_text(encoding="utf-8")
    encoded = json.dumps(payload, ensure_ascii=True).replace("<", r"\u003c")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(template.replace("__STUDY_DATA__", encoded), encoding="utf-8")
    return dict(study=str(target.resolve()), task=payload["task"], motion=motion)


def validate(row):
    check(isinstance(row,dict) and row.get("format")==VERSION, "Invalid trial format")
    check(isinstance(row.get("participant"),str) and re.fullmatch(r"[a-zA-Z0-9_-]{3,32}", row["participant"]),
          "Expected a participant code")
    check(isinstance(row.get("task"),str) and re.fullmatch("[0-9a-f]{24}",row["task"]), "Invalid task ID")
    check(type(row.get("session")) is int and 1 <= row["session"] <= 999, "Invalid session")
    check(isinstance(row.get("order"),list) and sorted(row["order"])==sorted(ROLES),
          "Invalid presentation order")
    check(row.get("recommended") in ROLES and type(row.get("revealed")) is bool, "Invalid recommendation")
    for k in ("blind","final"):
        check(row.get(k) in (*ROLES,"own"), "Invalid decision")
    for k in ("quality","identity"):
        value = row[k]
        check(value is None or (type(value) is int and 1 <= value <= 5), "Invalid rating")
        check(row["final"] != "own" or value is None, "An unmade alternative has no ratings")
    check(set(row["axes"]) == set(ROLES), "Incomplete axes")
    for axes in row["axes"].values():
        check(set(axes) == set(AXES) and all(isinstance(x,str) and canonical(x) for x in axes.values()),
              "Invalid editorial axes")


def diversity(values):
    """Chance that two different respondents selected different offered directions."""
    counts = Counter(v for v in values if v != "own")
    n = sum(counts.values())
    return dict(n=n, pair_disagreement=round(1-sum(c*(c-1) for c in counts.values())/(n*(n-1)), 4)
                if n > 1 else None)


def arm(rows):
    eligible = [r for r in rows if r["blind"] != r["recommended"]]
    return dict(n=len(rows), switched=sum(r["blind"] != r["final"] for r in rows),
                eligible_to_switch_to_top=len(eligible),
                switched_to_top=sum(r["final"] == r["recommended"] for r in eligible),
                own=sum(r["final"]=="own" for r in rows),
                blind=diversity(r["blind"] for r in rows), final=diversity(r["final"] for r in rows))


def benchmark(rows):
    """One response per participant per task. Compare only identical candidates and briefs."""
    tasks, people = defaultdict(dict), defaultdict(dict)
    check(rows, "Select at least one session export")
    for r in rows:
        validate(r)
        person, task = r["participant"], r["task"]
        check(person not in tasks[task], "Repeated participant on the same task")
        check(r["session"] not in people[person], "Give each participant a distinct session number per brief")
        if tasks[task]:
            other = next(iter(tasks[task].values()))
            check(all(r[k]==other[k] for k in ("recommended","axes")), "Inconsistent task metadata")
        tasks[task][person] = r
        people[person][r["session"]] = r
    results = {}
    for task, cohort in tasks.items():
        ratings = {}
        for k in ("quality","identity"):
            values = [r[k] for r in cohort.values() if r[k] is not None]
            ratings[k] = dict(n=len(values), mean=round(mean(values),2) if values else None)
        results[task] = dict(n=len(cohort), self_ratings=ratings,
            control=arm([r for r in cohort.values() if not r["revealed"]]),
            labelled=arm([r for r in cohort.values() if r["revealed"]]),
            blind_choices=dict(Counter(r["blind"] for r in cohort.values())),
            final_choices=dict(Counter(r["final"] for r in cohort.values())))
    change = {}
    for person, sessions in people.items():
        # Avoid comparing across a missing unobserved choice or assuming numbered sessions are contiguous.
        series = [sessions[s] for s in sorted(sessions)]
        pairs = [(a,b) for a,b in zip(series,series[1:]) if a["final"]!="own" and b["final"]!="own"]
        counts = {k:sum(canonical(a["axes"][a["final"]][k]) != canonical(b["axes"][b["final"]][k])
                        for a,b in pairs) for k in AXES}
        change[person] = dict(sessions=len(series), comparable_pairs=len(pairs),
                              changed_dimensions=counts if pairs else None)
    return dict(tasks=results, trajectories=change,
                limits="Descriptive only. Identity and quality are self-reports. Different briefs and available choices can change the trajectory. No causal or authorship claim.")


def attribution(reviews):
    """Score independent, externally blinded authorship guesses for finished work."""
    check(isinstance(reviews, list) and reviews, "Provide a list of blind reviews")
    unique, artists, quality = set(), {}, []
    hits, expected = 0, 0
    for review in reviews:
        check(isinstance(review,dict) and set(review) == {"judge","piece","author","choices","guess","quality"},
              "Expected judge, piece, author, choices, guess and quality")
        choices = review["choices"]
        check(isinstance(choices,list) and len(choices) >= 2 and
              all(isinstance(v,str) and re.fullmatch("[a-zA-Z0-9_-]{1,48}",v)
                  for v in [review["judge"],review["piece"],*choices]) and len(set(choices)) == len(choices),
              "Use distinct pseudonyms and at least two authors")
        check(review["author"] in choices and review["guess"] in choices and review["judge"] not in choices,
              "Judge must be independent and both author and guess must be listed")
        pair = review["judge"],review["piece"]
        check(pair not in unique, "Duplicate review")
        unique.add(pair)
        check(artists.setdefault(review["piece"],review["author"]) == review["author"],
              "One piece cannot have conflicting authors")
        rating = review["quality"]
        check(type(rating) is int and 1 <= rating <= 5, "Quality must be 1–5")
        quality.append(rating)
        hits += review["author"] == review["guess"]
        expected += 1 / len(choices)
    return dict(pieces=len(artists), reviews=len(unique), hits=hits, accuracy=round(hits/len(unique),4),
                uniform_guess=round(expected/len(unique),4), mean_quality=round(mean(quality),2))
