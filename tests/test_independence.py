"""Entirely fictional longitudinal rehearsals, isolated from creative memory."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/reel-studio/skills/make-a-reel/scripts"
sys.path.insert(0, str(SCRIPTS))
from independence import Longitudinal
from study_session import Study


PROTOCOL = dict(kind="synthetic", terms="voluntary-v1", coding="guide-v1", model="fixture",
                prompt="current-only-v1", treatments=["paper", "film"], delay_days=[7, 14],
                exclusions="wrong task or version", missing="no imputation",
                tasks={t: dict(period=p, brief="Brief " + t, family=t[1], materials="kit-" + t[1])
                       for p, tasks in [("baseline", "b1 b2"), ("session", "s1 s2"),
                                        ("followup", "f1 f2")] for t in tasks.split()})
OPTIONS = [dict(story="A", treatment="film", score=4), dict(story="B", treatment="paper", score=4)]
X = dict(structure="linear", viewpoint="visitor", payoff="arrival")
Y = dict(structure="loop", viewpoint="resident", payoff="departure")


class ResearchTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.study = Longitudinal(self.root, PROTOCOL)

    def send(self, person, action, **data):
        return self.study.record(dict(participant=person, action=action, **data))

    def task(self, person, task, story, day=0, **kwargs):
        return self.send(person, "work", task=task, brief="Brief " + task, day=day,
                         story=story, unaided=True, **kwargs)

    def enroll(self, person, arm="unaided", family="1"):
        self.send(person, "consent", agreed=True, terms="voluntary-v1")
        self.task(person, "b1", "A")
        self.task(person, "b2", "B")
        self.send(person, "assign", arm=arm)
        if arm != "unaided":
            self.send(person, "preferences", agreed=True, rules=[dict(family=family, treatment="paper")])

    def draft(self, person, task, options=OPTIONS):
        return self.send(person, "draft", task=task, brief="Brief " + task, day=1, isolated=True,
                         model="fixture", prompt="current-only-v1", options=options)

    def submit(self, person, task, draft, selected=0, final="A"):
        self.send(person, "choice", task=task, seen=draft["order"], choice=selected,
                  final=final, identity=4 if final else None, agency="voluntary")

    def judge(self, piece, judge, axes, **kwargs):
        return self.study.record(dict(action="review", judge=judge, piece=piece, axes=axes,
                                      actions="walk", ending="arrival", blind=True, coding="guide-v1",
                                      **kwargs))

    def score(self):
        for piece in self.study.packet():
            self.assertEqual(set(piece), {"piece", "story"})
            for judge in ("J01", "J02"):
                self.judge(piece["piece"], judge, X if piece["story"].startswith("A") else Y, craft=3)

    def test_protocol_consent_sequence_and_exclusion(self):
        with self.assertRaises(ValueError):
            Longitudinal(self.root, dict(PROTOCOL, coding="guide-v2"))
        self.assertIsNone(self.study.report()["transfer"]["personalised_minus_generic"])
        for action, attrs in [("consent", dict(agreed=False, terms="voluntary-v1")),
                              ("assign", dict(arm="generic"))]:
            with self.assertRaises(ValueError):
                self.send("P01", action, **attrs)
        self.assertEqual(self.study.report()["consented"], 0)
        self.send("P01", "consent", agreed=True, terms="voluntary-v1")
        with self.assertRaises(ValueError):
            self.send("P01", "assign", arm="generic")
        with self.assertRaises(ValueError):
            self.send("P01", "consent", agreed=True, terms="voluntary-v1")
        with self.assertRaises(ValueError):
            self.send("P01", "work", task="b1", brief="other", day=0, story="A", unaided=True)
        self.task("P01", "b1", "A")
        with self.assertRaises(ValueError):
            self.task("P01", "b1", "B")
        piece, = self.study.packet()
        with self.assertRaises(ValueError):
            self.study.record(dict(action="review", piece=piece["piece"], coding="guide-v2"))
        report = self.study.report()
        self.assertEqual(report["unassigned"], 1)
        self.assertEqual(report["exclusions"]["brief mismatch"], 1)
        self.assertEqual(report["exclusions"]["coding mismatch"], 1)
        self.assertEqual(report["exclusions"]["duplicate participant"], 1)
        self.assertEqual(report["exclusions"]["duplicate task"], 1)
        self.assertEqual(len(self.study.packet()), 1)

    def test_only_personalised_tie_moves_and_actual_exposure_is_confirmed(self):
        for who, arm in [("P01", "generic"), ("P02", "personalised")]:
            self.enroll(who, arm)
            d = self.draft(who, "s1")
            self.assertEqual(d["order"], [0, 1] if arm == "generic" else [1, 0])
            with self.assertRaises(ValueError):
                self.send(who, "choice", task="s1", seen=d["order"][::-1], choice=0, final="A")
            self.assertEqual(self.study.report()["arms"][arm]["exposure"]["seen"], 0)
            self.submit(who, "s1", d)
            d = self.draft(who, "s2")
            self.assertEqual(d["order"], [0, 1])
            self.submit(who, "s2", d, "own", None)
        result = Longitudinal(self.root).report()
        for arm in ("generic", "personalised"):
            summary = result["arms"][arm]
            self.assertEqual(summary["exposure"]["eligible"], 1)
            self.assertEqual(summary["exposure"]["retrieved"], int(arm == "personalised"))
            self.assertEqual(summary["exposure"]["changed"], int(arm == "personalised"))
            self.assertEqual(summary["exposure"]["unchanged"], 2 - int(arm == "personalised"))
            self.assertEqual(summary["tasks"]["s2"]["outside"], 1)
            self.assertEqual(summary["missing_followup"], 1)
            self.assertIsNone(summary["tasks"]["s1"]["final"]["between"]["mean"])
            self.assertIsNone(summary["transfer"]["mean"])
        self.assertFalse((self.root / "studio.sqlite3").exists())

    def test_options_selections_and_edits_have_different_denominators(self):
        for who in ("P01", "P02"):
            self.enroll(who, "generic")
            self.submit(who, "s1", self.draft(who, "s1"), int(who == "P02"))
            options = [OPTIONS[0], dict(OPTIONS[1], story="A2")]
            self.submit(who, "s2", self.draft(who, "s2", options), 0, "A" if who == "P01" else "B")
        self.score()
        tasks = self.study.report()["arms"]["generic"]["tasks"]
        self.assertEqual(tasks["s1"]["proposals"]["contrasts"]["pairs"], 2)
        self.assertEqual(tasks["s1"]["proposals"]["contrasts"]["mean"], 1)
        self.assertEqual(tasks["s1"]["selection"]["between"]["mean"], 1)
        self.assertEqual(tasks["s1"]["final"]["between"]["mean"], 0)
        self.assertEqual(tasks["s2"]["proposals"]["contrasts"]["mean"], 0)
        self.assertEqual(tasks["s2"]["final"]["between"]["mean"], 1)
        self.assertEqual(tasks["s1"]["final"]["identity"]["n"], 2)
        self.assertEqual(tasks["s1"]["final"]["craft"]["n"], 4)
        self.assertEqual(tasks["s1"]["final"]["agency"], {"voluntary": 2})
        self.assertIsNone(self.study.report()["delivered_personalisation"])

    def test_paired_transfer_attrition_and_secure_withdrawal(self):
        for who in ("P01", "P02", "P03"):
            self.enroll(who)
            self.task(who, "s1", "A", day=1)
            self.task(who, "s2", "B", day=1)
            with self.assertRaises(ValueError):
                self.task(who, "f1", "A", day=7)
            if who != "P03":
                self.task(who, "f1", "A", day=8)
                self.task(who, "f2", "B" if who == "P01" else "A", day=9)
        self.score()
        arm = self.study.report()["arms"]["unaided"]
        self.assertEqual(arm["assigned"], 3)
        self.assertEqual(arm["missing_followup"], 1)
        self.assertEqual(arm["transfer"], dict(n=2, mean=-.5, missing=1))
        self.assertEqual(arm["within"]["P02"]["baseline"]["pairs"], 1)
        self.assertEqual(arm["within"]["P02"]["change"], -1)
        self.assertEqual(arm["tasks"]["f2"]["unaided"]["between"], dict(creators=2, pairs=1, mean=1))
        self.assertEqual(self.study.withdraw("P02"), 1)
        self.assertEqual(self.study.withdraw("P02"), 0)
        current = Longitudinal(self.root).report()
        self.assertNotIn("P02", json.dumps(current))
        self.assertNotIn(b"P02", self.study.path.read_bytes())
        self.assertEqual(current["arms"]["unaided"]["transfer"]["mean"], 0)
        self.assertIsNone(current["arms"]["unaided"]["tasks"]["f2"]["unaided"]["between"]["mean"])
        self.assertEqual(len(self.study.packet()), 10)

    def test_blind_dispute_attribution_and_withdrawal_of_distractor(self):
        self.enroll("P01")
        key = self.study.packet()[0]["piece"]
        self.enroll("P02")
        self.judge(key, "J01", X, craft=4, choices=["P01", "P02"], guess="P01")
        for who in ("J01", "P02"):
            with self.assertRaises(ValueError):
                self.judge(key, who, X)
        self.judge(key, "J02", Y)
        result = self.study.report()
        self.assertEqual(result["coding"]["uncertain"], 4)
        self.assertEqual(result["coding"]["agreement"], 0)
        self.assertEqual(result["attribution"]["hits"], 1)
        self.assertEqual(result["attribution"]["uniform_guess"], .5)
        self.study.record(dict(action="resolve", coding="guide-v1", judge="J03", blind=True,
                               piece=key, axes=X, reason="The ending is an arrival."))
        self.assertEqual(self.study.report()["coding"]["uncertain"], 3)
        self.study.withdraw("P02")
        self.assertEqual(self.study.report()["attribution"]["reviews"], 0)
        self.assertNotIn(b"P02", self.study.path.read_bytes())

    def test_missing_codes_abstentions_and_equal_creator_weight(self):
        for who in ("P01", "P02", "P03"):
            self.enroll(who, "generic")
            d = self.draft(who, "s1", [] if who == "P03" else OPTIONS)
            self.submit(who, "s1", d, "own" if who == "P03" else 0, None if who == "P03" else "A")
            if who == "P01":
                self.submit(who, "s2", self.draft(who, "s2"), 1, "B")
        for item in self.study.packet():
            if item["story"] == "A":
                self.judge(item["piece"], "J01", X, craft=5)
                self.judge(item["piece"], "J02", X)
            else:
                self.judge(item["piece"], "J01", Y, craft=1)
                self.judge(item["piece"], "J02", dict(viewpoint="resident", payoff="departure"))
        arm = self.study.report()["arms"]["generic"]
        self.assertEqual(arm["tasks"]["s1"]["abstentions"], 1)
        self.assertEqual(arm["tasks"]["s2"]["final"]["coded"], 0)
        self.assertEqual(arm["tasks"]["s1"]["proposals"]["contrasts"]["pairs"], 0)
        # Mean of creator means (5 + 1) / 2 and 5, with no work for P03.
        finals = arm["periods"]["session"]["final"]
        self.assertEqual(finals["craft"], dict(n=2, mean=4, missing=1))
        self.assertEqual(finals["between"]["pairs"], 1)
        self.assertEqual(finals["between"]["mean"], 0)
        self.assertEqual(arm["within"]["P01"]["session"]["final"]["pairs"], 0)

    def test_generic_ranking_never_reads_the_rules(self):
        self.enroll("P01", "generic")
        with patch.object(Longitudinal, "matching_rules", side_effect=AssertionError("rules accessed")):
            self.assertEqual(self.draft("P01", "s1"), {"order": [0, 1]})
        self.assertEqual(len(self.study.packet(authored=True)), 2)
        self.assertEqual(len(self.study.packet()), 4)

    def test_no_exposure_difference_and_no_preferences_leak(self):
        for who, arm in [("P01", "personalised"), ("P02", "generic")]:
            self.enroll(who, arm, family="irrelevant")
            with self.assertRaises(ValueError):
                self.send(who, "draft", task="s1", brief="Brief s1", day=1,
                          isolated=False, model="fixture", prompt="current-only-v1", options=OPTIONS)
            d = self.draft(who, "s1")
            self.assertEqual(d, {"order": [0, 1]})
            self.submit(who, "s1", d)
        report = self.study.report()
        self.assertEqual(report["arms"]["personalised"]["exposure"]["unchanged"], 1)
        self.assertIsNone(report["delivered_personalisation"])
        self.assertNotIn("irrelevant", json.dumps(report))

    def test_standalone_cli_and_two_pass_store_are_separate(self):
        label = Study(self.root)
        cli = [sys.executable, "-B", str(SCRIPTS / "independence.py"), "--root", str(self.root)]
        def run(*args, data=None):
            proc = subprocess.run([*cli, *args], input=json.dumps(data), capture_output=True,
                                  text=True, cwd=self.root, timeout=10)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)
        run("record", "-", data=dict(action="consent", participant="P01", agreed=True, terms="voluntary-v1"))
        self.assertEqual(run("report")["consented"], 1)
        self.assertEqual(run("withdraw", "--participant", "P01"), {"removed": 1})
        self.assertEqual(run("report")["consented"], 0)
        self.assertEqual(label.export()["trials"], [])
