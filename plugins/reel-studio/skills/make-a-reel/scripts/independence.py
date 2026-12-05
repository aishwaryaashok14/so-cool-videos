"""Record and describe a voluntary longitudinal study in a dedicated private root."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing, contextmanager
from itertools import combinations, product
import json
import os
from pathlib import Path
import random
import re
import secrets
import sqlite3
from statistics import mean
import sys

from exploration import AXES, check
from study_session import digest, packed

VERSION = "independence/1"
ARMS = ("unaided", "generic", "personalised")
PERIODS = ("baseline", "session", "followup")
SECONDARY = ("composition", "timing", "emotion")
SCHEMA = (
    "CREATE TABLE protocol(version, content, fingerprint)",
    "CREATE TABLE people(id TEXT PRIMARY KEY, arm TEXT, rules TEXT)",
    """CREATE TABLE trials(person REFERENCES people ON DELETE CASCADE, task, day, data,
       PRIMARY KEY(person,task))""",
    "CREATE TABLE pieces(id TEXT PRIMARY KEY, person REFERENCES people ON DELETE CASCADE, story, authored)",
    """CREATE TABLE reviews(piece REFERENCES pieces ON DELETE CASCADE, judge, data,
       PRIMARY KEY(piece,judge))""",
    "CREATE TABLE exclusions(person REFERENCES people ON DELETE CASCADE, reason)",
)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def code(value):
    return text(value) and re.fullmatch(r"[A-Za-z0-9_-]{3,48}", value)


def rating(value):
    return value is None or type(value) is int and 1 <= value <= 5


def validate_protocol(p):
    check(p["kind"] in ("synthetic", "participant"), "Label synthetic and participant studies separately")
    check(all(text(p[k]) for k in ("terms", "coding", "model", "prompt", "missing", "exclusions")),
          "Freeze terms, guide, model, prompt, missingness and exclusions")
    check(isinstance(p["treatments"], list) and p["treatments"] and all(map(text, p["treatments"])),
          "Specify available treatments")
    start, end = p["delay_days"]
    check(type(start) is type(end) is int and 0 < start <= end, "Invalid follow-up window")
    families, briefs = defaultdict(set), set()
    for task, spec in p["tasks"].items():
        period, family = spec["period"], spec["family"]
        check(text(task) and period in PERIODS and text(family) and text(spec["materials"])
              and text(spec["brief"]), "Invalid frozen task")
        brief = spec["brief"].strip().casefold()
        check(brief not in briefs and family not in families[period], "Duplicate brief or period/family")
        families[period].add(family)
        briefs.add(brief)
    check(families["session"] and families["baseline"] and families["baseline"] == families["followup"],
          "Match baseline and unfamiliar follow-up families and specify session tasks")


class Longitudinal:
    def __init__(self, root, protocol=None):
        folder = Path(root) / "independence-v1"
        self.path = folder / "study.sqlite3"
        if protocol is not None:
            validate_protocol(protocol)
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        check(folder.is_dir() and not folder.is_symlink() and not self.path.is_symlink(),
              "Initialise a private study first")
        if os.name == "posix":
            check(folder.stat().st_mode & 0o077 == 0, "Restrict the study folder to its owner")
        if protocol is not None and not self.path.exists():
            os.close(os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        check(self.path.is_file() and self.path.stat().st_nlink == 1, "Expected a private study database")
        with self.transaction() as db:
            if protocol is not None and not db.execute("SELECT 1 FROM sqlite_master").fetchone():
                for sql in SCHEMA:
                    db.execute(sql)
                db.execute("INSERT INTO protocol VALUES(?,?,?)", (VERSION, packed(protocol), digest(protocol)))
            version, content, self.fingerprint = db.execute("SELECT * FROM protocol").fetchone()
            self.protocol = json.loads(content)
            check(version == VERSION and digest(self.protocol) == self.fingerprint
                  and (protocol is None or digest(protocol) == self.fingerprint), "Frozen protocol mismatch")
        self.tasks = self.protocol["tasks"]
        self.periods = {p: [t for t, s in self.tasks.items() if s["period"] == p] for p in PERIODS}

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA secure_delete=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db

    def packet(self, authored=False):
        """Reviewer input contains no assignment, author key, task position or scores."""
        with self.transaction() as db:
            rows = [dict(piece=k, story=s) for k, s in db.execute(
                "SELECT id,story FROM pieces WHERE authored>=?", (int(authored),))]
        random.SystemRandom().shuffle(rows)
        return rows

    def withdraw(self, participant):
        with self.transaction() as db:
            removed = db.execute("DELETE FROM people WHERE id=?", (participant,)).rowcount
            # Another creator's attribution distractors can also identify this person.
            for piece, judge, raw in db.execute("SELECT * FROM reviews").fetchall():
                review = json.loads(raw)
                if participant in review.get("choices", []):
                    del review["choices"], review["guess"]
                    db.execute("UPDATE reviews SET data=? WHERE piece=? AND judge=?",
                               (packed(review), piece, judge))
            return removed

    def record(self, event):
        check(isinstance(event, dict), "Expected an event object")
        with self.transaction() as db:
            db.execute("SAVEPOINT input")
            person = event.get("participant")
            try:
                if event["action"] in ("review", "resolve"):
                    key = db.execute("SELECT person,authored FROM pieces WHERE id=?", (event["piece"],)).fetchone()
                    check(key, "Unknown piece")
                    person = key[0]
                    check(key[1] or "guess" not in event, "No authorship guesses for proposals")
                    return self.review(db, event, person)
                check(code(person), "Expected a study pseudonym")
                return self.collect(db, event, person)
            except (KeyError, TypeError, ValueError) as error:
                db.execute("ROLLBACK TO input")
                # Retain only a fixed reason, and only for participants who have consented.
                reason = str(error) if type(error) is ValueError else "invalid event"
                if code(person) and db.execute("SELECT 1 FROM people WHERE id=?", (person,)).fetchone():
                    db.execute("INSERT INTO exclusions VALUES(?,?)", (person, reason))
        raise ValueError(reason)

    def review(self, db, e, author):
        check(e.get("coding") == self.protocol["coding"], "coding mismatch")
        judge, piece, axes = e["judge"], e["piece"], e["axes"]
        people = {row[0] for row in db.execute("SELECT id FROM people")}
        check(code(judge) and judge not in people and e["blind"] is True, "Independent blind judge required")
        check(isinstance(axes, dict) and axes.keys() <= set(AXES + SECONDARY)
              and all(map(text, axes.values())), "Invalid codes")
        prior = [json.loads(r[0]) for r in db.execute("SELECT data FROM reviews WHERE piece=?", (piece,))]
        check(all(r["judge"] != judge for r in prior), "duplicate judge")
        entry = dict(action=e["action"], judge=judge, axes=axes)
        if e["action"] == "resolve":
            check(len(prior) == 2 and prior[0]["axes"] != prior[1]["axes"]
                  and text(e["reason"]), "Resolve a dispute with a third reader")
            a, b = (r["axes"] for r in prior)
            check(axes and all(a.get(k) != b.get(k) for k in axes), "Resolve disputed codes only")
            entry.update(reason=e["reason"])
        else:
            check(len(prior) < 2 and text(e["actions"]) and text(e["ending"]) and rating(e.get("craft")),
                  "Supply two independent action and ending reviews per piece")
            entry.update(actions=e["actions"], ending=e["ending"], craft=e.get("craft"))
            if "guess" in e or "choices" in e:
                choices = e["choices"]
                check(isinstance(choices, list) and len(set(choices)) == len(choices) >= 2
                      and set(choices) <= people and author in choices and e["guess"] in choices,
                      "Invalid authorship choices")
                entry.update(choices=choices, guess=e["guess"])
        db.execute("INSERT INTO reviews VALUES(?,?,?)", (piece, judge, packed(entry)))
        return dict(saved=True)

    def collect(self, db, e, person):
        action = e["action"]
        row = db.execute("SELECT arm,rules IS NOT NULL FROM people WHERE id=?", (person,)).fetchone()
        if action == "consent":
            check(e["agreed"] is True and e["terms"] == self.protocol["terms"], "Explicit consent required")
            check(not row, "duplicate participant")
            check(not db.execute("SELECT 1 FROM reviews WHERE judge=?", (person,)).fetchone(),
                  "Judge cannot enrol")
            db.execute("INSERT INTO people(id) VALUES(?)", (person,))
            return dict(saved=True)
        check(row, "Consent required")
        arm, has_rules = row
        trials = {k: (day, json.loads(data)) for k, day, data in
                  db.execute("SELECT task,day,data FROM trials WHERE person=?", (person,))}
        if action == "assign":
            check(arm is None and e["arm"] in ARMS and all(t in trials for t in self.periods["baseline"]),
                  "Assign once after unaided baseline")
            db.execute("UPDATE people SET arm=? WHERE id=?", (e["arm"], person))
            return dict(assigned=e["arm"])
        if action == "preferences":
            check(arm in ARMS[1:] and not has_rules and e["agreed"] is True, "Rule consent required")
            check(isinstance(e["rules"], list) and all(set(rule) == {"family", "treatment"}
                  and text(rule["family"]) and rule["treatment"] in self.protocol["treatments"]
                  for rule in e["rules"]), "Invalid explicit preferences")
            db.execute("UPDATE people SET rules=? WHERE id=?", (packed(e["rules"]), person))
            return dict(saved=True)
        task = e["task"]
        check(task in self.tasks, "unknown task")
        spec = self.tasks[task]
        if action == "choice":
            check(task in trials and "order" in trials[task][1] and "choice" not in trials[task][1],
                  "An open assisted draft is required")
            data = trials[task][1]
            check(packed(e["seen"]) == packed(data["order"]), "unconfirmed order")
            choice = e["choice"]
            check(choice == "own" or type(choice) is int and choice in data["order"], "Invalid selection")
            check(e["final"] is None or text(e["final"]), "Invalid final")
            data.update(choice=choice, final=self.piece(db, person, e["final"]) if e["final"] else None,
                        **self.ratings(e, bool(e["final"])))
            day = e.get("day", trials[task][0])
            check(type(day) is int and day >= max(d for d, _ in trials.values()), "invalid study day")
            db.execute("UPDATE trials SET data=?,day=? WHERE person=? AND task=?", (packed(data), day, person, task))
            return dict(saved=True)

        check(task not in trials, "duplicate task")
        check(e["brief"] == spec["brief"], "brief mismatch")
        day = e["day"]
        check(type(day) is int and day >= max([0, *(d for d, _ in trials.values())]), "invalid study day")
        period = spec["period"]
        if period != "baseline":
            check(arm, "Assignment required")
        if period == "followup":
            sessions = self.periods["session"]
            check(all(t in trials and ("choice" in trials[t][1] or arm == "unaided") for t in sessions),
                  "Complete sessions before follow-up")
            start, end = self.protocol["delay_days"]
            check(start <= day - max(trials[t][0] for t in sessions) <= end, "outside follow-up window")
        if period == "session" and arm != "unaided":
            check(action == "draft" and has_rules and e["isolated"] is True
                  and all(e[k] == self.protocol[k] for k in ("model", "prompt")), "isolated draft required")
            data = self.draft(db, person, spec["family"], e["options"], arm)
        else:
            check(action == "work" and e["unaided"] is True and text(e["story"]), "Unaided story required")
            data = dict(unaided=self.piece(db, person, e["story"]), **self.ratings(e, True))
        db.execute("INSERT INTO trials VALUES(?,?,?,?)", (person, task, day, packed(data)))
        return dict(order=data["order"]) if "order" in data else dict(saved=True)

    @staticmethod
    def ratings(e, made):
        check(rating(e.get("identity")) and (made or e.get("identity") is None)
              and e.get("agency") in (None, "voluntary", "constrained"), "Invalid self-report")
        return dict(identity=e.get("identity"), agency=e.get("agency"))

    @staticmethod
    def piece(db, person, story, authored=True):
        key = secrets.token_urlsafe(18)
        db.execute("INSERT INTO pieces VALUES(?,?,?,?)", (key, person, story, authored))
        return key

    @staticmethod
    def matching_rules(db, person, family):
        raw, = db.execute("SELECT rules FROM people WHERE id=?", (person,)).fetchone()
        return [r["treatment"] for r in json.loads(raw) if r["family"] == family]

    def draft(self, db, person, family, options, arm):
        check(isinstance(options, list) and all(text(o["story"]) and type(o["score"]) is int
              and o["treatment"] in self.protocol["treatments"] for o in options)
              and len({o["story"] for o in options}) == len(options), "Invalid draft options")
        # The supplied current-only draft is already ordered. Rules can break ties only.
        check(all(a["score"] >= b["score"] for a, b in zip(options, options[1:])), "Unsorted draft")
        base = list(range(len(options)))
        proposals = [self.piece(db, person, o["story"], False) for o in options]
        retrieved = self.matching_rules(db, person, family) if arm == "personalised" else []
        applied = [v for v in retrieved if any(o["treatment"] == v for o in options)]
        order = sorted(base, key=lambda i: (-options[i]["score"], options[i]["treatment"] not in applied))
        return dict(proposals=proposals,
                    scores=[o["score"] for o in options], treatments=[o["treatment"] for o in options],
                    order=order, retrieved=len(retrieved), applied=len(applied),
                    changed=base != order, content_changed=False)

    def report(self):
        with self.transaction() as db:
            people = dict(db.execute("SELECT id,arm FROM people ORDER BY id"))
            trials = {(who, t): json.loads(data) for who, t, data in db.execute("SELECT person,task,data FROM trials")}
            # Eligibility in the generic arm is an after-the-fact audit only.
            for (who, t), data in trials.items():
                if "order" in data:
                    data["eligible"] = len(self.matching_rules(db, who, self.tasks[t]["family"]))
            exclusions = dict(db.execute("SELECT reason,count(*) FROM exclusions GROUP BY reason"))
            scores = Scores(db)
        arms = {a: self.arm([p for p in people if people[p] == a], a, trials, scores) for a in ARMS}
        changes = {a: arms[a]["transfer"]["mean"] for a in ARMS}
        transfer = {a + "_minus_" + b: changes[a] - changes[b]
                    if None not in (changes[a], changes[b]) else None for a, b in combinations(ARMS[::-1], 2)}
        delivered = any(arms["personalised"]["tasks"][t]["exposure"]["changed"]
                        and arms["generic"]["tasks"][t]["exposure"]["seen"] for t in self.periods["session"])
        return dict(format=VERSION, kind=self.protocol["kind"], protocol=self.fingerprint,
                    consented=len(people), unassigned=list(people.values()).count(None), exclusions=exclusions,
                    arms=arms, coding=scores.coding, attribution=scores.attribution, transfer=transfer,
                    delivered_personalisation="order change observed" if delivered else None,
                    limits="Descriptive only. Pairs share creators. Null means unknown. "
                           "The host attests isolation, assignment, timing and blinding. "
                           "No causal, population or inferred-learning estimate.")

    def arm(self, creators, arm, trials, scores):
        tasks, within, exposure = {}, {}, Counter()
        for task, spec in self.tasks.items():
            rows = {p: trials[p, task] for p in creators if (p, task) in trials}
            summary = tasks[task] = dict(started=len(rows), missing=len(creators)-len(rows))
            if spec["period"] != "session" or arm == "unaided":
                summary["unaided"] = scores.stage(rows, "unaided")
                continue
            confirmed = {p: r for p, r in rows.items() if "choice" in r}
            summary.update(outside=sum(r["choice"] == "own" for r in confirmed.values()),
                           missing_decision=len(rows)-len(confirmed), routes=sum(len(r["proposals"]) for r in rows.values()),
                           abstentions=sum(not r["proposals"] for r in rows.values()))
            for stage in ("proposals", "selection", "final"):
                summary[stage] = scores.stage(rows if stage == "proposals" else confirmed, stage)
            counts = {k: sum(r[k] for r in confirmed.values())
                      for k in ("eligible", "retrieved", "applied", "changed", "content_changed")}
            counts.update(seen=len(confirmed), unchanged=len(confirmed)-counts["changed"])
            summary["exposure"] = counts
            summary["seen_order"] = {p: r["order"] for p, r in confirmed.items()}
            exposure.update(counts)
        missing, changes = 0, []
        for who in creators:
            periods = {}
            for period in ("baseline", "followup"):
                periods[period] = {self.tasks[t]["family"]: trials[who, t]["unaided"]
                                   for t in self.periods[period] if (who, t) in trials}
            missing += len(periods["followup"]) < len(self.periods["followup"])
            common = {f for f in periods["followup"] if all(scores.complete(v[f]) for v in periods.values())}
            detail = within[who] = {p: scores.range(v.values()) for p, v in periods.items()}
            paired = {p: scores.range(v[f] for f in common) for p, v in periods.items()}
            detail.update(matched_families=sorted(common), change=None)
            if len(common) >= 2:
                detail["change"] = paired["followup"]["mean"] - paired["baseline"]["mean"]
                changes.append(detail["change"])
        aggregates = {}
        for period, task_ids in self.periods.items():
            stages = ("unaided",) if period != "session" or arm == "unaided" else ("proposals", "selection", "final")
            aggregates[period] = {}
            for stage in stages:
                groups = {p: {t: stage_keys(trials[p, t], stage) for t in task_ids if (p, t) in trials}
                          for p in creators}
                aggregates[period][stage] = scores.period(groups, trials, stage)
                if period == "session":
                    for p, groups_for_person in groups.items():
                        within[p].setdefault("session", {})[stage] = scores.cross_task(groups_for_person)
        return dict(assigned=len(creators), tasks=tasks, within=within, periods=aggregates, exposure=dict(exposure),
                    missing_followup=missing, transfer=summary_of(changes, len(creators)))


def average(values):
    return mean(values) if values else None


def summary_of(values, total):
    return dict(n=len(values), mean=average(values), missing=total-len(values))


def stage_keys(row, stage):
    if stage == "selection":
        return [] if row.get("choice", "own") == "own" else [row["proposals"][row["choice"]]]
    if stage == "proposals":
        return row["proposals"]
    return [row[stage]] if row.get(stage) else []


class Scores:
    """Use the creator key only after the blinded coding pass."""
    def __init__(self, db):
        reviews = defaultdict(list)
        agreements = []
        self.guesses = {}
        self.codes, self.craft = {}, {}
        for piece, raw in db.execute("SELECT piece,data FROM reviews"):
            reviews[piece].append(json.loads(raw))
        for piece, author, authored in db.execute("SELECT id,person,authored FROM pieces"):
            judges = [r for r in reviews[piece] if r["action"] == "review"]
            self.craft[piece] = [r["craft"] for r in judges if r["craft"] is not None]
            if authored:
                self.guesses[piece] = [(author == r["guess"], 1 / len(r["choices"]))
                                       for r in judges if "guess" in r]
            self.codes[piece] = {}
            if len(judges) == 2:
                a, b = (r["axes"] for r in judges)
                agreements.extend(a[k] == b[k] for k in AXES if k in a and k in b)
                self.codes[piece] = {k: v for k, v in a.items() if b.get(k) == v}
                for r in reviews[piece]:
                    if r["action"] == "resolve":
                        self.codes[piece].update(r["axes"])
        self.coding = dict(pieces=len(self.codes), uncertain=sum(not self.complete(k) for k in self.codes),
                           compared_dimensions=len(agreements), agreed=sum(agreements), agreement=average(agreements))
        self.attribution = self.guessing(self.guesses)

    def guessing(self, keys):
        entries = [review for key in keys for review in self.guesses[key]]
        guesses = [hit for hit, _ in entries]
        return dict(reviews=len(entries), hits=sum(guesses), accuracy=average(guesses),
                    uniform_guess=average([chance for _, chance in entries]), missing=2*len(keys)-len(entries))

    def complete(self, key):
        return all(axis in self.codes[key] for axis in AXES)

    def distance(self, a, b, axes=AXES):
        left, right = self.codes[a], self.codes[b]
        if all(k in left and k in right for k in axes):
            return mean(left[k] != right[k] for k in axes)
        return None

    def range(self, keys):
        values = [d for a, b in combinations(keys, 2) if (d := self.distance(a, b)) is not None]
        return dict(pairs=len(values), mean=average(values))

    def compare(self, left, right, axes=AXES):
        return average([v for x, y in product(left, right) if (v := self.distance(x, y, axes)) is not None])

    def cross_task(self, groups):
        values = [v for x, y in combinations(groups.values(), 2) if (v := self.compare(x, y)) is not None]
        return dict(pairs=len(values), mean=average(values))

    def between(self, groups, axes=AXES):
        # First average matched tasks per pair. Then give each creator equal weight.
        peers = defaultdict(list)
        pairs = 0
        for (a, left), (b, right) in combinations(groups.items(), 2):
            values = [v for t in left.keys() & right.keys()
                      if (v := self.compare(left[t], right[t], axes)) is not None]
            if values:
                peers[a].append(mean(values))
                peers[b].append(mean(values))
                pairs += 1
        eligible = sum(any(all(k in self.codes[key] for k in axes) for keys in tasks.values() for key in keys)
                       for tasks in groups.values())
        return dict(creators=eligible, pairs=pairs, mean=average([mean(v) for v in peers.values()]))

    def period(self, groups, trials, stage):
        summary = dict(between=self.between(groups))
        if stage in ("final", "unaided"):
            craft, identity = [], []
            for who, tasks in groups.items():
                rated = [mean(self.craft[k]) for pieces in tasks.values() for k in pieces if self.craft[k]]
                self_reports = [trials[who, t]["identity"] for t, pieces in tasks.items()
                                if pieces and trials[who, t]["identity"] is not None]
                if rated:
                    craft.append(mean(rated))
                if self_reports:
                    identity.append(mean(self_reports))
            summary.update(craft=summary_of(craft, len(groups)), identity=summary_of(identity, len(groups)))
        return summary

    def stage(self, rows, stage):
        pieces = {who: stage_keys(r, stage) for who, r in rows.items()}
        groups = {who: {0: keys} for who, keys in pieces.items()}
        keys = [k for group in pieces.values() for k in group]
        summary = dict(works=len(keys), coded=sum(self.complete(k) for k in keys),
                       between=self.between(groups),
                       secondary={axis: self.between(groups, (axis,)) for axis in SECONDARY})
        if stage == "proposals":
            ranges = [self.range(group) for group in pieces.values()]
            values = [r["mean"] for r in ranges if r["pairs"]]
            summary["contrasts"] = dict(pairs=sum(r["pairs"] for r in ranges), creators=len(values),
                                        mean=average(values))
        if stage in ("final", "unaided"):
            summary["attribution"] = self.guessing(keys)
            summary["identity"] = summary_of([r["identity"] for r in rows.values() if r["identity"]], len(keys))
            summary["agency"] = dict(Counter(r["agency"] or "unknown" for r in rows.values()))
            summary["craft"] = summary_of([v for k in keys for v in self.craft[k]], 2*len(keys))
        return summary


def load(path):
    return json.load(sys.stdin) if path == "-" else json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("init").add_argument("protocol")
    commands.add_parser("record").add_argument("event")
    commands.add_parser("packet").add_argument("--authored", action="store_true")
    commands.add_parser("report")
    commands.add_parser("withdraw").add_argument("--participant", required=True)
    args = parser.parse_args()
    try:
        study = Longitudinal(args.root, load(args.protocol) if args.action == "init" else None)
        if args.action == "init":
            result = dict(format=VERSION, protocol=study.fingerprint)
        elif args.action == "record":
            result = study.record(load(args.event))
        elif args.action == "withdraw":
            result = dict(removed=study.withdraw(args.participant))
        elif args.action == "packet":
            result = study.packet(args.authored)
        else:
            result = study.report()
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, AttributeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
