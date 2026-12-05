"""Rebuild advisory observations from a creator's surviving Studio.events() rows.

derive returns JSON records keyed by a stable id within the creator's series.
A fact preserves a response or local edit. Only an inferred row proposes a
(key, value) for the recorded context. evidence_ids point to response events,
with board and presentation links in evidence. independent_contrasts counts
distinct brief/offer pairs. supporting_briefs excludes recommendation uptake.
conflicting_briefs counts contrary choices where that value was available or
explicitly rejected. Neither count implies causation.

trial_eligible concerns the evidence. applicable concerns this particular brief.
shadow compares the supplied explicit-rule order with a single hypothetical
tie-break. It never edits the plan, grants permission or activates a trial.
"""

from datetime import date, timedelta
from hashlib import sha256
from itertools import groupby
import json

from creative_memory import dimensions, norm, text


def _id(*parts):
    return sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:24]


def _context(plan):
    context = {k: norm(v) for k, v in dimensions(plan).items()}
    # Without an intent, require the same subject tags as well as audience/mode.
    if "intent" not in context:
        context["tags"] = sorted({norm(t) for t in plan.get("tags", []) if text(t)})
    return context


def _candidate(route):
    # A retitle, score change, reordering or new label is the same exposure.
    actions = [norm(b["action"]) for b in route.get("beats", []) if text(b.get("action"))]
    return _id(actions or norm(route["title"]))


def _contrast(routes):
    """Abstain if the offered material cannot isolate one recorded trait."""
    if len(routes) < 2:
        return None, "Fewer than two available directions were offered."
    traits = [r.get("traits", {}) for r in routes]
    if any(set(t) != set(traits[0]) or not all(map(text, t.values())) for t in traits):
        return None, "The directions have incomplete or incomparable traits."
    varied = [k for k in traits[0] if len({t[k] for t in traits}) > 1]
    if len(varied) != 1:
        return None, ("Several traits varied together. The choice cannot isolate one."
                      if varied else "No recorded trait distinguishes the options.")
    return varied[0], None


def _observations(events, series):
    """Resolve links within one reel. Missing dependencies invalidate the response."""
    briefs, boards, offers, edits = {}, {}, {}, {}
    for row in events:
        if row["series"] != series:
            continue
        source, kind, data = row["reel"], row["kind"], row["data"]
        index = (source, row["id"])
        if kind == "brief":
            briefs[source] = data
        elif kind == "board":
            boards[index] = data
        elif kind == "presentation":
            offers[index] = data
        elif kind == "feedback" and data.get("scope") == "reel":
            when = tuple(sorted(data.get("when", {}).items()))
            key = (source, data["key"], when)
            if data["value"] == "clear":
                for old in list(edits):
                    if old == key or (not when and old[:2] == key[:2]):
                        edits.pop(old)
            else:
                edits[key] = row
        elif kind == "decision":
            action = data.get("action")
            if action == "own" and data.get("board") is None and data.get("presentation") is None:
                yield row, {**briefs.get(source, {}), **data}, None, []
                continue
            board = boards.get((source, data.get("board")))
            offer = offers.get((source, data.get("presentation")))
            if not board or not offer or offer.get("board") != data.get("board"):
                continue
            routes = {r["title"]: r for r in board["directions"]}
            shown = offer["offered"]
            if not all(t in routes for t in shown) or (
                    action not in ("own", "none") and data.get("title") not in shown):
                continue
            yield row, board, offer, [routes[t] for t in shown if not routes[t].get("missing")]
    for row in edits.values():
        board_id = row["data"].get("board")
        board = boards.get((row["reel"], board_id))
        if board or board_id is None:
            yield row, board or {}, None, []


def _evidence(row, board, offer, routes):
    data = row["data"]
    event = dict(event=row["id"], reel=row["reel"], recorded=row.get("recorded"),
                 board=data.get("board"), presentation=data.get("presentation"),
                 brief=board.get("brief"), action=data.get("action", "feedback"),
                 intent_source=board.get("runtime", {}).get("intent_source"),
                 tags=board.get("tags", []))
    for field in ("title", "words", "reason", "avoid", "when"):
        if field in data:
            event[field] = data[field]
    if event["action"] == "own":
        event.update(provenance="after_offer" if offer else "independent",
                     exposure="offered" if offer else board.get("exposure", "unknown"))
    if offer:
        event.update(offered=offer["offered"], label=offer.get("label"),
                     accepted_label=bool(offer.get("label") == data.get("title")
                                         and event["action"] in ("picked", "retained")),
                     candidate_set=_id(sorted(map(_candidate, routes))))
        if len(routes) >= 2:
            event["contrast"] = _id(norm(board["brief"]), event["candidate_set"])
    return event


def _groups(events, series):
    facts, contrasts = {}, {}
    for row, board, offer, routes in _observations(events, series):
        event = _evidence(row, board, offer, routes)
        context = _context(board)
        action = event["action"]
        key = value = None
        if action == "feedback":
            key, value = row["data"]["key"], row["data"]["value"]
            reason = "The creator gave a local instruction for this reel."
        elif action in ("picked", "retained", "rejected"):
            selected = next((r for r in routes if r["title"] == event["title"]), None)
            key, reason = _contrast(routes)
            if not selected:
                key, reason = None, "The named direction was unavailable."
            if key:
                event.update(observed_value=selected["traits"][key],
                             available_values=sorted({r["traits"][key] for r in routes}))
                contrasts.setdefault((_id(context), key), (context, []))[1].append(event)
                continue
        elif action == "own":
            reason = ("The creator supplied an idea after an offer." if offer else
                      "The creator independently supplied an idea.")
        elif action == "reworked":
            reason = "A revision gives no credit for implicit retention."
        elif action == "none":
            reason = "Declining the whole set does not isolate a trait."
        else:
            continue
        identity = _id(series, "fact", context, action, key, value, event["reel"],
                       event.get("contrast"), reason)
        facts.setdefault(identity, (context, key, value, reason, []))[-1].append(event)

    for identity, (context, key, value, reason, evidence) in facts.items():
        yield identity, context, key, value, reason, evidence
    for (_, key), (context, observations) in contrasts.items():
        for value in sorted({e["observed_value"] for e in observations}):
            evidence = []
            for e in observations:
                if e["action"] == "rejected":
                    if e["observed_value"] != value:
                        continue
                    role = "conflict"
                elif value not in e["available_values"]:
                    continue
                elif e["observed_value"] != value:
                    role = "conflict"
                else:
                    role = "exposure" if e["accepted_label"] else "support"
                evidence.append(dict(e, role=role))
            rejection_only = all(e["action"] == "rejected" for e in evidence
                                 if e["observed_value"] == value)
            if rejection_only:
                evidence = [e for e in evidence if e["action"] == "rejected"]
                reason = "A rejected direction does not establish a preferred alternative."
            else:
                reason = None
            yield _id(series, context, key, value), context, key, value, reason, evidence


def _shadow(plan, key, value, blocker):
    routes = {r["title"]: r for r in plan.get("directions", [])}
    before = plan.get("_trace", {}).get("with_rules", list(routes))
    after = list(before)
    eligible_tie = False

    def tie(title):
        r = routes[title]
        scores = r.get("scores", {})
        criteria = (r.get("rank"), scores.get("feasibility"), scores.get("story"), scores.get("visual"))
        if r.get("missing") or None in criteria or not text(r.get("traits", {}).get(key)):
            return (title,)
        # A rule bonus cannot cancel a weaker base score and manufacture a tie.
        fit = r.get("fit", {})
        bonus = len(fit.get("matches", [])) - len(fit.get("conflicts", []))
        return criteria + (max(-2, min(2, bonus)),)

    if not blocker and set(before) == set(routes):
        after = []
        for _, group in groupby(before, tie):
            titles = list(group)
            preferred = [t for t in titles if routes[t].get("traits", {}).get(key) == value]
            if 0 < len(preferred) < len(titles):
                eligible_tie = True
                titles.sort(key=lambda t: t not in preferred)
            after.extend(titles)
    changed = before != after
    reason = blocker or ("The preferred trait breaks an exact tie in this comparison."
                         if changed else "No eligible tie would change the order.")
    return {"without": before, "with": after, "changed": changed, "reason": reason,
            "eligible_tie": eligible_tie}


def derive(events, series, reel, plan):
    """Consume ordered, creator-scoped events once, including history outside recall."""
    results = []
    for identity, context, key, value, fact, evidence in _groups(events, series):
        support = [e for e in evidence if e.get("role") == "support"]
        conflicts = {norm(e["brief"]) for e in evidence if not fact and e.get("role") == "conflict"}
        briefs = {norm(e["brief"]) for e in support}
        sets = {e["candidate_set"] for e in support}
        eligible = len(briefs) >= 2 and len(sets) >= 2 and not conflicts
        if fact:
            reason = fact
        elif conflicts:
            reason = "Contrary evidence requires review before any trial."
        elif not support:
            reason = "Accepting a recommendation alone provides no independent support."
        elif not eligible:
            reason = "A trial needs two distinct briefs and different sets of options."
        else:
            reason = "Independent choices support a possible trial."

        blocker = fact
        if not blocker:
            if key in plan.get("overrides", []) or key in plan.get("_trace", {}).get("rules", {}):
                blocker = "The creator's instruction takes precedence."
            elif plan.get("chosen"):
                blocker = "The creator already chose a direction."
            elif context != _context(plan) or not (context.get("intent") or context.get("tags")):
                blocker = "The current context differs or is unknown."
            elif any(e["reel"] == reel or norm(e["brief"]) == norm(plan.get("brief", "")) for e in evidence):
                blocker = "This is a repeat of an observed brief."

        last = evidence[-1]["recorded"]
        # Advisory check-in, never a clock-based change in eligibility.
        review = date.fromisoformat(last[:10]) if last else None
        if review and not conflicts:
            review += timedelta(days=30)
        results.append(dict(
            id=identity, series=series, context=context, kind="fact" if fact else "inferred",
            scope="reel" if fact else "series", behavior=sorted({e["action"] for e in evidence}),
            key=key, value=value, evidence_ids=[e["event"] for e in evidence], evidence=evidence,
            independent_contrasts=len({e["contrast"] for e in evidence if "contrast" in e}),
            supporting_briefs=len(briefs), conflicting_briefs=len(conflicts),
            last_seen=last, review_on=review.isoformat() if review else None,
            reason=reason, status="review" if conflicts else "eligible" if eligible else "observation",
            applicable=not blocker, trial_eligible=eligible,
            alternative_explanations=["The story, available material or presentation order may have mattered.",
                                      "A displayed recommendation may have influenced the response."] if not fact else [],
            disconfirm=("A different choice with this trait available, or its explicit rejection, would trigger review."
                        if not fact else None),
            shadow=_shadow(plan, key, value, blocker or (None if eligible else reason))))
    return results
