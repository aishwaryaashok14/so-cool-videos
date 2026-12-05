"""Replay opt-in tie breaks and record reviewed, same-beat production tests."""
from collections import Counter

from creative_memory import norm, text
import hypotheses
from session import digest, transaction


LIMIT = 3


def _support(row, before=None):
    return [e["event"] for e in row["evidence"]
            if e.get("role") == "support" and (before is None or e["event"] < before)]


def _trials(events):
    """Count stored boards, never previews, repeated reads or edits of the same brief."""
    trials = {}
    for e in events:
        d = e["data"]
        if e["kind"] == "learning":
            if d["decision"] == "trial":
                trials[d["id"]] = dict(state="active", grant=e["id"], support=d["support"],
                                        boards={}, changed=set())
            else:
                state = {"decline": "declined", "retire": "retired", "conflict": "review"}
                trials.setdefault(d["id"], dict(boards={}, changed=set()))["state"] = state[d["decision"]]
        elif e["kind"] == "board":
            trace = d.get("_trace", {}).get("trial", {})
            t = trials.get(trace.get("used"))
            if t and t["state"] == "active" and trace.get("grant") == t["grant"]:
                brief = norm(d["brief"])
                t["boards"][e["id"]] = brief
                t["last"] = (e["reel"], brief)
                if trace["changed"]:
                    t["changed"].add(brief)
    return trials


def evaluate(events, series, reel, plan):
    """Project live permission separately from the hypothetical effect and actual choice."""
    events = [e for e in events if e["series"] == series]
    rows = hypotheses.derive(events, series, reel, plan)
    trials = _trials(events)
    before = plan.get("_trace", {}).get("with_rules", [r["title"] for r in plan.get("directions", [])])
    trace = dict(order=list(before), used=None, changed=False, evidence_ids=[],
                 reason="No permitted trial applies to an eligible tie.")
    for row in rows:
        t = trials.get(row["id"])
        if not t:
            row["trial"] = dict(state="inactive", briefs=0, changed=0, responses=0, outcomes={})
            continue
        briefs = set(t["boards"].values())
        # Use the latest comparable decision per brief. No response stays unknown.
        responses = {t["boards"][e["board"]]: e["role"] for e in row["evidence"]
                     if e["board"] in t["boards"] and "role" in e}
        state = t["state"]
        support = _support(row, t.get("grant"))
        if state == "active":
            if not row["trial_eligible"] or digest(support) != t["support"]:
                state = "review"
            elif len(briefs) >= LIMIT:
                state = "expired"
        row["trial"] = dict(state=state, briefs=len(briefs), changed=len(t["changed"]),
                            responses=len(responses), outcomes=dict(Counter(responses.values())))
        # A script attachment on the third board is still part of that brief.
        retry = state == "expired" and (reel, norm(plan.get("brief", ""))) == t["last"]
        if not row["shadow"]["eligible_tie"] or (state != "active" and not retry):
            continue
        order = row["shadow"]["with"]
        if t["grant"] < trace.get("grant", 0):
            continue
        # Overlapping permissions never stack. The most recent applicable one wins.
        trace = dict(order=order, used=row["id"], grant=t["grant"], changed=order != before,
                     evidence_ids=support, key=row["key"], value=row["value"],
                     reason="The trial broke a tie." if order != before else
                            "The preferred route already led the tie.")
    return rows, trace


def control(s, reel, hypothesis_id, decision):
    if decision not in ("trial", "retire", "decline"):
        raise ValueError("Choose trial, retire or decline")
    with transaction(s.db):
        rows, _ = evaluate(s.events(), s.series, reel, {})
        row = next((r for r in rows if r["id"] == hypothesis_id and r["kind"] == "inferred"), None)
        if not row:
            raise ValueError("Choose an existing inference from this series")
        data = dict(id=hypothesis_id, decision=decision)
        if decision == "trial":
            if not row["trial_eligible"] or row["trial"]["state"] == "active":
                raise ValueError("A trial requires two independent briefs, no conflict and no active trial")
            data["support"] = digest(_support(row))
        return s.add(reel, "learning", data)


def close_conflicts(s, reel):
    """Persist only the stop, so forgetting a contradiction cannot restore permission."""
    events = [e for e in s.events() if e["series"] == s.series]
    trials = _trials(events)
    if not trials:
        return
    for row in hypotheses.derive(events, s.series, reel, {}):
        if row["conflicting_briefs"] and trials.get(row["id"], {}).get("state") == "active":
            s.add(reel, "learning", dict(id=row["id"], decision="conflict"))


def _latest(s, url):
    return next((e for e in reversed(list(s.events())) if e["series"] == s.series
                 and e["kind"] == "reference" and e["data"]["url"] == url), None)


def _validate_test(test):
    if (not isinstance(test, dict) or type(test.get("candidate")) is not int
            or type(test.get("passed")) is not bool
            or not all(text(test.get(k)) for k in ("beat", "without", "with_technique", "reason"))
            or norm(test["without"]) == norm(test["with_technique"])):
        raise ValueError("Describe the same beat, two different edits, a boolean result and a reason")


def validate_reference(s, data):
    """Keep legacy manual test/result records readable and bind comparisons to their candidate."""
    test = data.get("comparison")
    if data["status"] == "candidate":
        if "comparison" in data:
            raise ValueError("A candidate cannot supply its own test")
        return
    latest = _latest(s, data["url"])
    if data["status"] == "retired" and (test is None or (latest and latest["data"].get("comparison") == test)):
        return
    if not latest or latest["data"]["status"] != "candidate" or any(
            data[k] != latest["data"][k] for k in ("technique", "tags", "limitation", "use_when")):
        raise ValueError("Use the current candidate and preserve its tested limits")
    if "comparison" in data:
        _validate_test(test)
        if test["candidate"] != latest["id"] or test["passed"] != (data["status"] == "tested"):
            raise ValueError("The comparison must match the candidate and result")


def compare(s, reel, candidate_id, beat, without, with_technique, passed, reason):
    test = dict(candidate=candidate_id, beat=beat, without=without, with_technique=with_technique,
                passed=passed, reason=reason)
    _validate_test(test)
    with transaction(s.db):
        candidate = next((e for e in s.events() if e["series"] == s.series
                          and e["id"] == candidate_id and e["kind"] == "reference"), None)
        if not candidate or candidate["data"]["status"] != "candidate":
            raise ValueError("Choose a candidate from this series")
        ref = candidate["data"]
        if _latest(s, ref["url"])["id"] != candidate_id:
            raise ValueError("The candidate has been superseded")
        return s.reference(reel, dict(ref, comparison=test, status="tested" if passed else "retired",
                                      test=beat, result=reason))
