"""Synthetic, local trials and same-beat production comparisons."""
from datetime import date
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/reel-studio/skills/make-a-reel/scripts"))
import exploration
import session
from studio import Studio
import techniques


def plan(brief):
    return dict(brief=brief, audience="Neighbours", tags=["street"], mode="silent",
                takeaway="The customer still knows the routine.",
                runtime=dict(intent="reflect", intent_source="creator"),
                directions=[dict(title=t, traits=dict(pace=t), rank=40,
                                 opening=f"Open on the {brief}", treatment="Documentary",
                                 arc="Handoff", emotion="Relief", edit=t, why="Show the routine.",
                                 ending="The shutter closes.",
                                 scores=dict(feasibility=3, story=4, visual=3, emotion=3, freshness=3),
                                 beats=[dict(action=f"{brief} {t}"), dict(action="Pass the parcel"),
                                        dict(action="Lock the door")]) for t in ("trim", "hold")],
                _trace=dict(with_rules=["trim", "hold"]))


class LearningTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = Studio(Path(tmp.name), "owner", "walks")
        self.addCleanup(self.s.db.close)

    def pick(self, reel, title="hold", label=None, board=None):
        b = board or self.s.add(reel, "board", plan(reel))
        p = self.s.observe(reel, dict(board=b, offered=["trim", "hold"], label=label))
        return self.s.observe(reel, dict(board=b, presentation=p, action="picked", title=title))

    def view(self, current=None):
        rows, trace = techniques.evaluate(self.s.events(), "walks", "next", current or plan("next"))
        return next(h for h in rows if h["value"] == "hold"), trace

    def grant(self, decision="trial"):
        support = [self.pick("canal"), self.pick("market")]
        row, trace = self.view()
        self.assertIsNone(trace["used"])
        self.assertTrue(row["shadow"]["changed"])
        self.identity = row["id"]
        techniques.control(self.s, "canal", self.identity, decision)
        return support

    def board(self, brief):
        fresh = plan(brief)
        _, trace = self.view(fresh)
        fresh["_trace"]["trial"] = trace
        return self.s.add(brief, "board", fresh), trace

    def test_opt_in_explicit_choices_and_rollback(self):
        support = self.grant()
        row, trace = self.view()
        self.assertEqual(trace["used"], self.identity)
        self.assertEqual(trace["order"], ["hold", "trim"])
        self.assertEqual(trace["evidence_ids"], support)
        self.assertEqual(row["trial"]["state"], "active")
        for change in (dict(chosen="trim"), dict(overrides=["pace"]), dict(mode="narrated"),
                       dict(_trace=dict(rules=dict(pace=1))), dict(brief="canal")):
            self.assertIsNone(self.view(dict(plan("next"), **change))[1]["used"])
        for change in (dict(rank=42), dict(missing="consent"), dict(fit=dict(matches=["lens"], conflicts=[])),
                       dict(scores=dict(feasibility=3, story=3, visual=3))):
            current = plan("next")
            current["directions"][1].update(change)
            self.assertIsNone(self.view(current)[1]["used"])
        board, _ = self.board("shutter")
        chosen = self.pick("shutter", board=board, label="hold")
        techniques.control(self.s, "shutter", self.identity, "retire")
        row, trace = self.view()
        self.assertEqual(trace["order"], ["trim", "hold"])
        self.assertEqual(row["trial"]["state"], "retired")
        self.assertIn(chosen, row["evidence_ids"])
        self.assertEqual(row["trial"]["responses"], 1)
        self.assertEqual(row["trial"]["outcomes"], {"exposure": 1})
        self.assertFalse(exploration.profile(self.s.events(), "owner", "walks")["rules"])

    def test_studio_board_replays_and_preserves_explicit_choice(self):
        support = self.grant()
        output = self.s.root / "board.html"
        fresh = self.s.board("gate", plan("gate"), output)
        self.assertEqual(fresh["recommended"], "hold")
        self.assertEqual(fresh["trace"]["trial"]["evidence_ids"], support)
        self.assertEqual(fresh["trace"]["without_rules"], ["trim", "hold"])
        self.assertEqual(fresh["trace"]["with_rules"], ["trim", "hold"])
        self.assertEqual(self.s.board("gate", plan("gate"), output)["board"], fresh["board"])
        locked = self.s.board("arch", dict(plan("arch"), chosen="trim"), output)
        self.assertEqual(locked["recommended"], "trim")
        self.assertFalse(locked["trace"].get("trial", {}).get("used"))
        self.assertEqual(self.view()[0]["trial"]["briefs"], 1)
        self.pick("gate", "trim", board=fresh["board"])
        self.assertEqual(self.view()[0]["trial"]["state"], "review")
        self.assertEqual(self.s.board("bus", plan("bus"), output)["recommended"], "trim")

    def test_distinct_eligible_briefs_expire_without_restarting(self):
        self.grant()
        for name in ("gate", "  GATE ", "arch", "bench"):
            self.assertEqual(self.board(name)[1]["used"], self.identity)
        row, trace = self.view()
        self.assertEqual(row["trial"]["briefs"], 3)
        self.assertEqual(row["trial"]["state"], "expired")
        self.assertIsNone(trace["used"])
        self.assertIsNone(self.board("river")[1]["used"])

    def test_matching_order_counts_as_an_eligible_tie(self):
        self.grant()
        current = plan("gate")
        current["_trace"]["with_rules"].reverse()
        _, trace = self.view(current)
        self.assertEqual(trace["used"], self.identity)
        self.assertFalse(trace["changed"])
        current["_trace"]["trial"] = trace
        self.s.add("gate", "board", current)
        self.assertEqual(self.view()[0]["trial"]["briefs"], 1)

    def test_contradiction_stops_even_after_removal(self):
        self.grant()
        board, _ = self.board("bus")
        counter = self.pick("bus", "trim", board=board)
        self.assertIsNone(self.view()[1]["used"])
        with self.assertRaises(ValueError):
            techniques.control(self.s, "bus", self.identity, "trial")
        session.forget(self.s, "bus", counter)
        row, trace = self.view()
        self.assertNotIn(counter, row["evidence_ids"])
        self.assertIsNone(trace["used"])
        self.assertEqual(row["trial"]["state"], "review")

    def test_forgotten_support_cannot_be_substituted_under_old_permission(self):
        old, _ = self.grant()
        self.pick("door")
        session.forget(self.s, "canal", old)
        row, trace = self.view()
        self.assertNotIn(old, row["evidence_ids"])
        self.assertTrue(row["trial_eligible"])
        self.assertIsNone(trace["used"])

    def test_decline_leaves_observations_only(self):
        self.grant("decline")
        row, trace = self.view()
        self.assertEqual(row["trial"]["state"], "declined")
        self.assertIsNone(trace["used"])
        self.assertEqual(row["supporting_briefs"], 2)

    def test_exposure_and_metrics_cannot_grant_permission(self):
        for name in ("rain", "hill"):
            self.pick(name, label="hold")
        self.s.add("rain", "outcome", dict(metrics=dict(plays=999999)))
        row, _ = self.view()
        with self.assertRaises(ValueError):
            techniques.control(self.s, "rain", row["id"], "trial")
        self.assertFalse(exploration.profile(self.s.events(), "owner", "walks")["rules"])

    def test_untrusted_or_mismatched_reference_cannot_test_itself(self):
        ref = dict(url="https://example.org/cut", observed=str(date.today()), status="candidate",
                   tags=["street"], technique="match cut", use_when="same anchor", limitation="low light")
        with self.assertRaises(ValueError):
            self.s.reference("gate", dict(ref, comparison={"passed": True}))
        event = self.s.reference("gate", ref)
        other = Studio(self.s.root, "owner", "food")
        self.addCleanup(other.db.close)
        with self.assertRaises(ValueError):
            techniques.compare(other, "gate", event, "opening", "hold", "cut", True, "clear")
        with self.assertRaises(ValueError):
            self.s.reference("gate", dict(ref, status="tested", limitation="none", test="A/B", result="helped"))
        self.assertFalse(self.s.context("next", [])["techniques"])

    def test_comparison_preserves_failure_and_limits_reuse(self):
        ref = dict(url="https://example.org/cut", observed=str(date.today()), status="candidate",
                   tags=["street"], technique="match cut", use_when="same anchor", limitation="low light")
        first = self.s.reference("gate", ref)
        with self.assertRaises(ValueError):
            techniques.compare(self.s, "gate", first, "opening", "cut", "cut", True, "unchanged")
        failed = techniques.compare(self.s, "gate", first, "opening", "hold", "cut", False, "anchor moved")
        self.assertFalse(self.s.context("next", ["street"])["techniques"])
        failure = self.s.latest("gate", "reference")
        self.assertEqual(failure["id"], failed)
        self.assertFalse(failure["data"]["comparison"]["passed"])
        with self.assertRaises(ValueError):
            techniques.compare(self.s, "gate", first, "opening", "hold", "cut", True, "stale")
        second = self.s.reference("arch", ref)
        techniques.compare(self.s, "arch", second, "opening", "hold", "cut", True, "same position")
        tested, = self.s.context("next", ["street"])["techniques"]
        self.assertEqual(tested["limitation"], ref["limitation"])
        self.assertEqual(tested["comparison"]["candidate"], second)
        self.assertFalse(self.s.context("next", ["food"])["techniques"])
        self.s.reference("arch", dict(tested, status="retired"))
        self.assertFalse(self.s.context("next", ["street"])["techniques"])
        self.assertFalse(exploration.profile(self.s.events(), "owner", "walks")["rules"])
