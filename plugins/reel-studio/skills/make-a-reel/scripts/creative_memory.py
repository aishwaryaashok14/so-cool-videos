"""Contextual recall and observation records. Only explicit rules change ranking."""

CONDITIONS = {"intent", "audience", "mode", "tag"}


def text(value):
    return isinstance(value, str) and bool(value.strip())


def norm(value):
    return " ".join(value.casefold().split())


def conditions(items):
    result = {}
    for pair in items:
        key, _, value = pair.partition("=")
        if key not in CONDITIONS or not text(value) or key in result:
            raise ValueError("Use one --when key=value per intent, audience, mode or tag")
        result[key] = norm(value)
    return result


def validate_plan(plan):
    runtime = plan.get("runtime", {})
    if not isinstance(runtime, dict):
        raise ValueError("runtime must be an object")
    for key in runtime:
        if key not in {"intent", "intent_source", "situation", "materials", "constraints",
                       "instinct", "explore", "hypothesis"} or not text(runtime[key]):
            raise ValueError(f"Invalid runtime field {key}")
    if "intent" in runtime or "intent_source" in runtime:
        if "intent" not in runtime or runtime.get("intent_source") not in ("creator", "inferred"):
            raise ValueError("Pair intent with intent_source creator or inferred")
    overrides = plan.get("overrides", [])
    if not isinstance(overrides, list) or not all(map(text, overrides)):
        raise ValueError("overrides must be a list of preference keys")
    omitted = plan.get("discarded", [])
    if not isinstance(omitted, list):
        raise ValueError("discarded must be a list")
    titles = {norm(d["title"]) for d in plan["directions"] if text(d.get("title"))}
    for item in omitted:
        if not isinstance(item, dict) or not all(text(item.get(k)) for k in ("title", "reason")):
            raise ValueError("Each discarded idea needs a title and reason")
        title = norm(item["title"])
        if title in titles:
            raise ValueError("Each discarded idea must be distinct from the board and other omissions")
        titles.add(title)


def dimensions(plan):
    return {key: value for key, value in (
        ("mode", plan.get("mode")), ("audience", plan.get("audience")),
        ("intent", plan.get("runtime", {}).get("intent"))) if text(value)}


def recall(events, series, reel, query, current, overrides=()):
    """Resolve explicit instructions. Keep other reels' observations advisory."""
    rules, boards, offers, observations = {}, {}, {}, {}
    current = {k: norm(v) for k, v in current.items() if text(v)}
    for row in events:
        d, kind, source = row["data"], row["kind"], row["reel"]
        same = row["series"] == series
        here = same and source == reel
        if same and kind == "board":
            boards[row["id"]] = d
        if same and kind == "presentation":
            offers[row["id"]] = d
        if kind == "feedback":
            scope = d["scope"]
            if scope == "creator" or (scope == "series" and same) or here:
                bucket = rules.setdefault((scope, d["key"]), {})
                condition = tuple(sorted(d.get("when", {}).items()))
                if d["value"] == "clear":
                    if condition:
                        bucket.pop(condition, None)
                    else:
                        bucket.clear()
                else:
                    bucket[condition] = dict(d, source=source, event=row["id"], series=row["series"])
        if not same or here or kind not in ("feedback", "decision"):
            continue
        if kind == "feedback" and d["scope"] != "reel":
            continue
        key = (source, kind, d["key"] if kind == "feedback" else row["id"])
        if kind == "feedback" and d["value"] == "clear":
            observations.pop(key, None)
            continue
        prior = boards.get(d.get("board"), {})
        matches = sorted(query.intersection(norm(t) for t in prior.get("tags", [])))
        shared = [k for k, v in dimensions(prior).items() if current.get(k) == norm(v)]
        if prior and (query or {"intent", "audience"}.intersection(current)) and not (
                matches or {"intent", "audience"}.intersection(shared)):
            continue
        if prior and not query and set(current) == {"mode"} and not shared:
            continue
        record = dict(event=row["id"], reel=source, kind=kind, evidence=d,
                      shared_tags=matches, shared_context=shared,
                      brief=prior.get("brief"), context=dimensions(prior))
        if kind == "decision":
            record["presentation"] = offers.get(d.get("presentation"))
            record["intent_source"] = prior.get("runtime", {}).get("intent_source")
        if kind == "decision" and d.get("title"):
            route = next(x for x in prior["directions"] if x["title"] == d["title"])
            record["direction"] = {k: route[k] for k in ("arc", "opening", "treatment")}
        observations[key] = record

    prefs, exceptions = {}, []
    for scope in ("creator", "series", "reel"):
        for (level, key), bucket in rules.items():
            if level != scope:
                continue
            eligible = []
            for condition, pref in bucket.items():
                unmet = [k for k, v in condition if
                         (v not in query if k == "tag" else current.get(k) != v)]
                if key in overrides or unmet:
                    exceptions.append(dict(pref, skipped="current instruction" if key in overrides
                                           else "unmatched condition", unmet=unmet))
                else:
                    eligible.append(pref)
            if not eligible:
                continue
            if key in prefs:
                exceptions.append(dict(prefs.pop(key), skipped="narrower scope"))
            specificity = max(len(p.get("when", {})) for p in eligible)
            top = [p for p in eligible if len(p.get("when", {})) == specificity]
            conflict = len({(p["value"], p.get("avoid", False)) for p in top}) > 1
            winner = None if conflict else max(top, key=lambda p: p["event"])
            if winner:
                prefs[key] = winner
            for p in eligible:
                if p is not winner:
                    exceptions.append(dict(p, skipped="conflicting conditions" if conflict and p in top
                                           else "more specific or recent rule"))
    examples = sorted(observations.values(), key=lambda r: (
        "intent" in r["shared_context"], len(r["shared_tags"]), len(r["shared_context"]), r["event"]
    ), reverse=True)
    return dict(preferences=prefs, exceptions=exceptions, observations=examples[:8])


def observation(events, data):
    """Validate what was offered separately from the response and production approval."""
    board = next((row for row in reversed(events) if row["kind"] == "board"), None)
    if not board or type(data.get("board")) is not int or data["board"] != board["id"]:
        raise ValueError("Use the latest board event for this reel")
    titles = {d["title"] for d in board["data"]["directions"]}
    if "offered" in data:
        offered = data["offered"]
        if (not isinstance(offered, list) or not offered or any(not text(t) or t not in titles for t in offered)
                or len(set(offered)) != len(offered) or set(data) - {"board", "offered", "label"}):
            raise ValueError("List the exact offered titles once, in presentation order")
        if "label" not in data or (data["label"] is not None and data["label"] not in offered):
            raise ValueError("Provide the recommended title shown, or null for no label")
        return "presentation"
    if set(data) - {"board", "presentation", "action", "title", "words"}:
        raise ValueError("Unknown decision fields")
    shown = next((row for row in reversed(events)
                  if row["kind"] == "presentation" and row["data"]["board"] == board["id"]), None)
    if not shown or type(data.get("presentation")) is not int or shown["id"] != data["presentation"]:
        raise ValueError("Link the decision to the latest presentation of this board")
    action = data.get("action")
    if action not in ("picked", "rejected", "reworked", "retained", "own", "none"):
        raise ValueError("Choose picked, rejected, reworked, own or none")
    if action in ("picked", "rejected", "reworked", "retained"):
        if data.get("title") not in shown["data"]["offered"]:
            raise ValueError("The named direction was not offered")
    elif "title" in data:
        raise ValueError("An independent idea or rejection of all options has no offered title")
    if ("words" in data or action in ("own", "reworked")) and not text(data.get("words")):
        raise ValueError("Record the creator's actual change or idea")
    return "decision"


def pilot(events, limit=10):
    """First new reels across this creator's series. Count each reel once per milestone."""
    existing, sample = set(), {}
    for row in events:
        key = (row["series"], row["reel"])
        data, kind = row["data"], row["kind"]
        if kind == "feedback" and "board" not in data:
            # Original feedback-only reels sometimes predate their first stored board.
            existing.add(key)
        if kind == "board" and key not in existing:
            existing.add(key)
            if "_trace" in data and len(sample) < limit:
                sample[key] = dict(series=key[0], reel=key[1], boards=0, presentations=0,
                                   decisions=0, finished=False, changed_order=False, revised=False, stopped=None)
        if key not in sample:
            continue
        item = sample[key]
        if kind == "board":
            item["boards"] += 1
            item["revised"] = item["boards"] > 1
            trace = data.get("_trace", {})
            item["changed_order"] |= (trace.get("with_rules") != trace.get("without_rules") or
                                      bool(trace.get("trial",{}).get("changed")))
        elif kind in ("presentation", "decision"):
            item[kind+"s"] += 1
        elif kind == "cancel":
            item["stopped"] = data.get("reason","Unspecified")
        elif kind == "finish":
            item["finished"] = True
    return dict(target=limit, started=len(sample), reels=list(sample.values()),
                **{k: sum(bool(r[k]) for r in sample.values())
                   for k in ("presentations", "decisions", "finished", "changed_order", "revised", "stopped")})
