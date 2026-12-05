"""Portable, scoped taste rules and three deliberately different editorial assignments."""
from itertools import combinations
import hashlib
import json
from pathlib import Path
import re
import unicodedata

from creative_memory import conditions, dimensions, text

FORMAT = "reel-studio/taste-v1"
ROLES = ("familiar", "contextual", "unexpected")
AXES = ("structure", "viewpoint", "payoff")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def write_new(path, data):
    path = Path(path)
    check(path.suffix.lower() == ".json", "Use a new .json path")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+"\n")


def profile(events, creator, series):
    """Only reusable rules. Retain conditional defaults even when no brief currently matches."""
    active = {}
    for e in events:
        d = e["data"]
        if e["kind"] != "feedback" or d["scope"] == "reel":
            continue
        if d["scope"] == "series" and e["series"] != series:
            continue
        prefix = (d["scope"], d["key"])
        when = d.get("when", {})
        idx = (*prefix, tuple(sorted(when.items())))
        if d["value"] == "clear":
            for previous in list(active):
                if previous == idx or (not when and previous[:2] == prefix):
                    del active[previous]
        else:
            active.pop(idx, None)
            active[idx] = dict(scope=d["scope"], key=d["key"], value=d["value"],
                               avoid=d.get("avoid", False), when=when)
    return dict(format=FORMAT, creator=creator, series=series, rules=list(active.values()))


def load_profile(data, creator, series):
    """Create ephemeral, lower-priority rows. Never write imported instructions as local feedback."""
    check(isinstance(data, dict) and set(data) == {"format","creator","series","rules"}
          and data["format"] == FORMAT, "Unknown taste profile format")
    check((data["creator"], data["series"]) == (creator, series), "Profile creator or series mismatch")
    rules = data["rules"]
    check(isinstance(rules, list), "Profile rules must be a list")
    rows, seen = [], set()
    for i, rule in enumerate(rules):
        check(isinstance(rule, dict) and set(rule) == {"scope","key","value","avoid","when"}
              and rule["scope"] in ("creator","series") and text(rule["key"]) and text(rule["value"])
              and rule["value"] != "clear" and isinstance(rule["avoid"], bool)
              and isinstance(rule["when"], dict) and all(text(v) for v in rule["when"].values()),
              "Malformed portable rule")
        when = conditions([f"{k}={v}" for k,v in rule["when"].items()])
        idx = (rule["scope"], rule["key"], tuple(sorted(when.items())))
        check(idx not in seen, "Duplicate rule in taste profile")
        seen.add(idx)
        rows.append(dict(id=i-len(rules), reel="portable-profile", series=series, kind="feedback",
                         data=dict(rule, when=when, reason="Supplied by the portable taste profile")))
    return rows


def assignments(studio, reel, brief):
    """Drafting packets for the host agent. Do not pass history to the current-brief lane."""
    for key in ("brief", "audience", "takeaway", "mode"):
        check(text(brief.get(key)), f"Missing {key}")
    runtime = brief.get("runtime", {})
    common = {k: brief[k] for k in ("brief","audience","takeaway","mode","tags")}
    for k in ("intent","intent_source","situation","constraints","materials","explore"):
        if k in runtime:
            common[k] = runtime[k]
    ctx = studio.context(reel, brief["tags"], dimensions(brief), brief.get("overrides", []))
    rules = {key: dict(value=p["value"], avoid=p.get("avoid", False))
             for key,p in ctx["preferences"].items()}
    examples = [r["direction"]["arc"] for r in ctx["observations"] if r["kind"] == "decision"
                and r["evidence"]["action"] == "picked" and "direction" in r]
    moves = [
        ("structure", "Begin with the consequence and reveal the cause only at the end."),
        ("viewpoint", "Follow a peripheral participant or object through a moment the narrator would skip."),
        ("payoff", "End on a visible action that answers the opening question without explaining it."),
        ("structure", "Follow two parallel actions until an unexpected detail connects them."),
        ("viewpoint", "Stay in a single observer’s position and let the world change around it."),
    ]
    # Vary the provocation across briefs without changing it on a retry.
    seed = json.dumps(common, sort_keys=True, ensure_ascii=False).encode()
    axis, move = moves[int(hashlib.sha256(seed).hexdigest(), 16) % len(moves)]
    return {
        "contextual": dict(current=common, task="Start here. Use the strongest available evidence for this audience. "
                           "Design a turn that only makes sense for this particular brief."),
        "familiar": dict(current=common, rules=rules, picked_arcs=examples,
                         task="Build from a supported preference or picked structure. With no relevant evidence, "
                              "use a conventional baseline and say so. Never infer a preference from approval."),
        "unexpected": dict(current=common, axis=axis, prompt=move,
                           task="Challenge a narrative default while preserving the current facts and constraints. "
                                "Use another move if the suggested one does not serve the story."),
    }


def canonical(value):
    return re.sub(r"[\W_]+", " ", unicodedata.normalize("NFKC", value).casefold()).strip()


def contrast(routes):
    """Check declared narrative differences alongside actual wording and ordered material."""
    check(len(routes) == 3 and sorted(d.get("lens","") for d in routes) == sorted(ROLES),
          "Supply one familiar, one contextual and one unexpected direction")
    for d in routes:
        check(all(text(d["traits"].get(k)) and canonical(d["traits"][k]) for k in AXES),
              "Describe structure, viewpoint and payoff on all three directions")
        check(text(d.get("departure")), "Explain the editorial choice in departure")
    pairs = []
    for a,b in combinations(routes, 2):
        changes = [key for key in AXES if canonical(a["traits"][key]) != canonical(b["traits"][key])]
        name = f'{a["title"]} / {b["title"]}'
        check(len(changes) >= 2, f"{name} needs at least two narrative differences")
        def sequence(route):
            return [canonical(beat["action"]) for beat in route["beats"]]
        check(sequence(a) != sequence(b), f"{name} repeats the same actions")
        check(any(canonical(a[k]) != canonical(b[k]) for k in ("opening", "ending")),
              f"{name} needs a different opening or ending")
        if all(beat.get("clip") for r in (a,b) for beat in r["beats"]):
            def shots(route):
                return [(str(Path(beat["clip"]).resolve()), beat.get("at",0)) for beat in route["beats"]]
            check(shots(a) != shots(b), f"{name} repeats the same frames")
        pairs.append(dict(lenses=[a["lens"],b["lens"]], changed=changes))
    return pairs
