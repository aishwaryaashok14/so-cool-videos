"""Offline action screening, blind review packets and separate labelled evaluations."""
import argparse
import hashlib
from itertools import combinations
import json
from pathlib import Path
import re
import unicodedata


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def _pairs(routes):
    # Keep the private index map out of the material sent to the reviewer.
    sides = [[{k: beat[k] for k in ("action", "duration") if k in beat}
              for beat in route["beats"]] for route in routes]
    for i, j in combinations(range(len(sides)), 2):
        order = sorted((i, j), key=lambda n: _digest(sides[n]))
        a, b = (sides[n] for n in order)
        yield (i, j), order, dict(id=_digest([a, b]), a=a, b=b)


def packets(routes):
    """Give only this projection to the host doing the independent comparison."""
    return sorted((p for _, _, p in _pairs(routes)), key=lambda p: p["id"])


def _words(action):
    return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", action).casefold())


# A deliberately bounded English screen. Require an action AND its subject or
# object. Shared props or different nouns alone tell us little about the turn.
_CUES = {
    "gets wet": ("wet damp soaks soaked rain raindrops darkens drenched water",
                 "sleeve shoulder arm cuff shirt coat jacket fabric"),
    "moves cover": ("slides slips moves enters opens reaches swings tilts shifts appears extends glides covers arrives spreads",
                    "umbrella canopy parasol brolly"),
    "shares cover": ("two both together share shares shared pair side strangers",
                     "umbrella canopy parasol brolly"),
    "clears space": ("lifts moves removes picks shifts clears takes pulls grabs raises",
                     "bag backpack suitcase parcel luggage box"),
    "sits down": ("sits sit settles seated", "newcomer stranger passenger commuter visitor beside down bench seat"),
    "sidesteps": ("shuffles steps scoots shifts", "sideways aside across edge over"),
    "matches steps": ("mirror mirrors match matches line align follow follows", "feet shoes toes boots steps shuffle"),
    "hands over": ("hands gives passes offers", "ticket keys key letter note envelope card book"),
    "reads": ("reads opens unfolds", "letter note book envelope card"),
    "boards": ("boards enters catches", "bus train tram ferry"),
    "leaves": ("leaves departs exits misses", "bus train tram ferry"),
}
_CUES = {name: (set(verbs.split()), set(objects.split())) for name, (verbs, objects) in _CUES.items()}
_COLOURS = set("red blue green yellow orange purple black white pink brown grey gray".split())


def _actions(beats):
    return [[w for w in _words(beat["action"]) if w not in _COLOURS] for beat in beats]


def _cues(words):
    return {name for name, (verbs, nouns) in _CUES.items() if words & verbs and words & nouns}


def _screen(a, b):
    sequences = [_actions(a), _actions(b)]
    if not all(sequences) or any(not words for seq in sequences for words in seq):
        return "uncertain", "Visible action is missing."
    if sequences[0] == sequences[1]:
        return "repeated", "The same visible actions occur in the same order."
    if any(len(seq) != 3 for seq in sequences):
        return "uncertain", "A reviewer must locate the turn in this sequence."
    sequences = [[set(words) for words in seq] for seq in sequences]
    if any(words & {"never", "no", "not", "without", "instead", "refuses", "away"}
           for seq in sequences for words in seq):
        return "uncertain", "Check the direction of the action or a possible reversal."
    left, right = ([_cues(words) for words in seq] for seq in sequences)
    if all(len(events) == 1 for events in left + right) and left == right and left[1] != left[2]:
        return "repeated", "Both show " + " → ".join(next(iter(events)) for events in left) + "."
    if (all(len(events) == 1 for events in left[1:] + right[1:])
            and not set.union(*left[1:]) & set.union(*right[1:])):
        return "distinct", "Different turns and outcomes. " + " / ".join(
            " → ".join(next(iter(events)) for events in side[1:]) for side in (left, right))
    return "uncertain", "The screen cannot establish the causal difference from these actions."


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _review(packet, review):
    if not isinstance(review, dict):
        return "uncertain", "Missing blind review."
    status = review.get("status")
    if status == "timeout":
        return "uncertain", "Comparison timed out."
    if status == "uncertain" and _text(review.get("reason")):
        return status, review["reason"]
    axes = review.get("axes")
    if (status not in ("distinct", "repeated") or not _text(review.get("reason"))
            or not isinstance(axes, dict) or not all(_text(axes.get(k))
                for k in ("structure", "viewpoint", "payoff", "order"))):
        return "uncertain", "Supply a decision, reason and comparisons on all four axes."
    for side in ("a", "b"):
        refs = review.get(side)
        if not isinstance(refs, dict):
            return "uncertain", "Cite both sequences."
        numbers = [refs.get(k) for k in ("cause", "turn", "outcome")]
        if (not all(type(n) is int and 1 <= n <= len(packet[side]) for n in numbers)
                or len(set(numbers)) != 3):
            return "uncertain", "Cite three different, available beats per sequence."
    if status == "distinct" and _actions(packet["a"]) == _actions(packet["b"]):
        return "uncertain", "The cited action sequences are identical after cosmetic changes."
    return status, review["reason"]


def compare(routes, reviews=None, *, attempt=0):
    """Return advisory diagnostics. The caller owns the brief's retry history."""
    if type(attempt) is not int or not 0 <= attempt <= 2:
        raise ValueError("Use attempt 0, 1 or 2 for this brief")
    pairs, candidates = [], set()
    for indices, order, packet in _pairs(routes):
        key = packet["id"]
        review = reviews.get(key) if isinstance(reviews, dict) else None
        if reviews is None:
            status, reason = _screen(packet["a"], packet["b"])
        else:
            status, reason = _review(packet, review)
        reviewed = reviews is not None and status != "uncertain"
        pair = dict(id=key, routes=list(indices), status=status, reason=reason,
                    source="screen" if reviews is None else "review", evidence=[])
        if reviewed:
            pair["axes"] = {k: review["axes"][k] for k in ("structure", "viewpoint", "payoff", "order")}
        for side, idx in zip(("a", "b"), order):
            beats = packet[side]
            refs = review[side] if reviewed else dict(
                cause=1, turn=2 if len(beats) == 3 else None, outcome=len(beats))
            cite = dict(route=idx, side=side)
            for role in ("cause", "turn", "outcome"):
                n = refs[role]
                if n and beats:
                    cite[role] = dict(beat=n, action=beats[n-1]["action"])
            pair["evidence"].append(cite)
        pairs.append(pair)
        if status == "repeated" and indices[0] not in candidates:
            candidates.add(indices[1])
    statuses = {p["status"] for p in pairs}
    status = "distinct" if statuses == {"distinct"} else "uncertain"
    if "repeated" in statuses:
        status = "repeated"
    verified = reviews is not None and status == "distinct"
    action = "keep" if verified else "review"
    if candidates:
        action = "replace" if attempt < 2 else "fewer"
    return dict(status=status, verified=verified, pairs=pairs,
                retry=dict(action=action, remaining=2-attempt, candidates=sorted(candidates)))


def evaluate(fixtures):
    """Run the screen without labels, accounting separately for blind holdouts."""
    seen, result = set(), {}
    for group in ("development", "holdout"):
        counts = dict(n=0, distinct=0, repeated=0, false_alarms=0, missed_duplicates=0, abstentions=0)
        for row in fixtures[group]:
            label = row["label"]
            if label not in ("distinct", "repeated"):
                raise ValueError("Invalid reference label")
            if group == "holdout" and (row.get("blind") is not True or not _text(row.get("reviewer"))):
                raise ValueError("Holdouts require a blind reviewer code")
            sides = [row["a"], row["b"]]
            if not all(isinstance(s, list) and s and all(map(_text, s)) for s in sides):
                raise ValueError("Each side must contain visible actions")
            key = _digest(sorted([_words(line) for line in s] for s in sides))
            if key in seen:
                raise ValueError("Repeated pair within or across evaluation sets")
            seen.add(key)
            prediction, _ = _screen(*[[dict(action=line) for line in s] for s in sides])
            counts["n"] += 1
            counts[label] += 1
            if prediction == "uncertain":
                counts["abstentions"] += 1
            elif prediction != label:
                counts["false_alarms" if label == "distinct" else "missed_duplicates"] += 1
        decided = counts["n"] - counts["abstentions"]
        errors = counts["false_alarms"] + counts["missed_duplicates"]
        result[group] = dict(counts, decided=decided, error_rate=errors/decided if decided else None)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("packets", "compare", "evaluate"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--attempt", type=int, default=0)
    args = parser.parse_args()
    data = json.loads(args.file.read_text())
    if args.action == "evaluate":
        output = evaluate(data)
    elif args.action == "packets":
        output = packets(data["directions"])
    else:
        reviews = json.loads(args.reviews.read_text()) if args.reviews else None
        output = compare(data["directions"], reviews, attempt=args.attempt)
    print(json.dumps(output, indent=2, ensure_ascii=False))
