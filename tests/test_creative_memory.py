import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from test_studio import idea, SKILL, Studio
from creative_memory import pilot


class CreativeMemoryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.html = self.base / "board.html"
        self.s = self.connect()
        self.plan = idea()
        self.plan.pop("draft_for")
        self.first, self.second, self.third = [r["title"] for r in self.plan["directions"]]
        self.plan["directions"][1]["scores"] = self.plan["directions"][0]["scores"].copy()
        self.plan["runtime"] = dict(intent="explain", intent_source="inferred",
                                    hypothesis="Private working note", instinct="Start with a sound")
        self.plan["discarded"] = [dict(title="Quiet kitchen", reason="No ambient recording")]

    def connect(self, creator="one", series="food"):
        s = Studio(self.base, creator, series)
        self.addCleanup(s.db.close)
        return s

    def board(self, name="loaf"):
        return self.s.board(name, self.plan, self.html)

    def present(self):
        board = self.board()["board"]
        offer = self.s.observe("loaf", dict(board=board, offered=[self.second, self.first], label=self.first))
        return dict(board=board, presentation=offer)

    def test_conditions_rerank_without_replacing_creator_choice(self):
        event = self.s.feedback("other", "primary", "drawing", "Show the process", "series",
                                when=["intent= EXPLAIN ", "tag=FOOD", "mode=narrated"])
        result = self.board()
        trace = result["trace"]
        self.assertEqual(trace["rules"], {"primary": event})
        self.assertEqual(trace["without_rules"][0], self.first)
        self.assertEqual(trace["with_rules"][0], self.second)
        self.assertEqual(result["recommended"], self.second)
        self.plan["chosen"] = self.third
        self.assertEqual(self.board()["recommended"], self.third)
        self.assertEqual(self.board()["trace"], trace)
        self.plan.pop("chosen")
        self.plan["runtime"]["intent"] = "remember"
        changed = self.board()
        self.assertEqual(changed["recommended"], self.first)
        self.assertEqual(changed["trace"]["exceptions"][0]["event"], event)
        self.assertNotIn("primary", self.s.context("new", ["food"])["preferences"])
        self.plan["runtime"]["intent"] = "explain"
        self.plan["overrides"] = ["primary"]
        self.assertEqual(self.board()["trace"]["exceptions"][0]["skipped"], "current instruction")

    def test_equal_conflicts_abstain_targeted_clear_and_fallback(self):
        self.s.feedback("a", "pace", "natural", "series default", "series")
        for rule, value in [("mode=silent", "slow"), ("audience=kids", "fast")]:
            self.s.feedback("a", "pace", value, "conditional", "series", when=[rule])
        def recall():
            return self.s.context("other", [], {"mode":"silent", "audience":"kids"})
        self.assertNotIn("pace", recall()["preferences"])
        self.assertEqual(sum(p["skipped"] == "conflicting conditions" for p in recall()["exceptions"]), 2)
        self.s.feedback("a", "pace", "clear", "retire", "series", when=["mode=silent"])
        self.assertEqual(recall()["preferences"]["pace"]["value"], "fast")
        self.s.feedback("a", "pace", "clear", "retire", "series")
        self.assertNotIn("pace", recall()["preferences"])
        with self.assertRaises(ValueError):
            self.s.feedback("a", "pace", "fast", "bad", "series", when=["feeling="])

    def test_board_contains_private_context_without_leaking_into_preview(self):
        one = self.board()
        self.assertEqual(one["board"], self.board()["board"])
        self.assertEqual(len(list(self.s.events())), 1)
        html = self.html.read_text()
        for private in ("Private working note", "Start with a sound", "Quiet kitchen", "_trace"):
            self.assertNotIn(private, html)
        case = self.s.context("new", ["food"])["cases"][0]
        self.assertEqual(len(case["alternatives"]), 2)
        self.assertEqual(case["discarded"], self.plan["discarded"])
        self.plan["discarded"][0]["title"] = self.first
        with self.assertRaises(ValueError):
            self.board()
        self.plan["discarded"] = []
        del self.plan["runtime"]["intent_source"]
        with self.assertRaises(ValueError):
            self.board()

    def test_presentation_is_distinct_from_selection_and_approval(self):
        link = self.present()
        self.assertFalse(self.s.context("new", [])["observations"])
        self.s.observe("loaf", dict(link, action="rejected", title=self.first))
        self.s.observe("loaf", dict(link, action="picked", title=self.second, words="More concrete"))
        ctx = self.connect().context("new", ["food"])
        self.assertEqual(len(ctx["observations"]), 2)
        evidence = ctx["observations"][0]
        self.assertEqual(evidence["evidence"]["words"], "More concrete")
        self.assertEqual(evidence["presentation"]["label"], self.first)
        self.assertEqual(evidence["direction"]["opening"], self.plan["directions"][1]["opening"])
        self.assertEqual(evidence["intent_source"], "inferred")
        self.assertFalse(ctx["preferences"])
        self.assertFalse(self.s.context("new", ["sport"], {"mode":"narrated"})["observations"])
        self.assertTrue(self.s.context("new", ["sport"], {"intent":"explain"})["observations"])
        self.assertFalse(self.connect(creator="two").context("new", [])["observations"])
        self.assertFalse(self.connect(series="other").context("new", [])["observations"])
        with self.assertRaises(ValueError):
            self.s.approved("loaf")

    def test_reject_invalid_offers_choices_and_stale_responses(self):
        link = self.present()
        for bad in (dict(board=link["board"], offered=[self.first], label=self.second),
                    dict(board=link["board"], offered=[self.first, self.first], label=None),
                    dict(link, action="picked", title=self.third),
                    dict(link, action="own"), dict(link, action="reworked", title=self.first),
                    dict(link, action="none", title=self.second)):
            with self.assertRaises(ValueError):
                self.s.observe("loaf", bad)
        new = self.s.observe("loaf", dict(board=link["board"], offered=[self.first], label=None))
        with self.assertRaises(ValueError):
            self.s.observe("loaf", dict(link, action="picked", title=self.first))
        link["presentation"] = new
        self.s.observe("loaf", dict(link, action="own", words="Try the baker's hands"))
        self.assertEqual(self.s.context("next", [])["observations"][0]["evidence"]["action"], "own")
        self.plan["brief"] += " Again"
        self.board()
        with self.assertRaises(ValueError):
            self.s.observe("loaf", dict(link, action="none"))
        with self.assertRaises(ValueError):
            self.s.observe("different", dict(link, action="none"))

    def test_legacy_feedback_is_local_evidence_and_clear_works(self):
        for name, value in (("hill","pause"), ("square","trim")):
            self.s.add(name, "feedback", dict(scope="reel", key="pace", value=value, reason="that shot"))
        result = self.s.context("new", ["travel"])
        self.assertFalse(result["preferences"])
        self.assertEqual({r["evidence"]["value"] for r in result["observations"]}, {"pause", "trim"})
        self.s.feedback("hill", "pace", "clear", "forget that correction")
        self.assertEqual(len(self.s.context("new", [])["observations"]), 1)

    def test_pilot_counts_reels_not_revisions_and_ignores_legacy_boards(self):
        self.s.add("old", "board", idea())
        self.board("old")
        link = self.present()
        self.s.observe("loaf", dict(link, action="none"))
        self.plan["brief"] += " New"
        self.board()
        self.s.add("loaf", "finish", dict(seconds=40))
        self.connect("two").board("another", idea(), self.html)
        for i in range(11):
            self.board(str(i))
        result = pilot(self.s.events())
        self.assertEqual(result["started"], 10)
        self.assertEqual(result["reels"][0]["boards"], 2)
        self.assertEqual(result["reels"][-1]["reel"], "8")
        self.assertEqual((result["presentations"],result["decisions"],result["finished"]), (1,1,1))

    def test_pilot_html_is_offline_escaped_and_omits_private_words(self):
        from pilot_report import render
        self.plan["directions"][1]["title"] = "<script>unsafe</script>"
        board = self.board()["board"]
        offer = self.s.observe("loaf", dict(board=board, offered=[self.first], label=None))
        self.s.observe("loaf", dict(board=board, presentation=offer, action="own", words="private idea"))
        rows = list(self.s.events())
        render(rows, pilot(rows), self.html)
        html = self.html.read_text()
        self.assertIn("Proposed another idea", html)
        self.assertIn("&lt;script&gt;unsafe", html)
        for hidden in ("private idea", "<script>", "Private working note", "https://"):
            self.assertNotIn(hidden, html)
        with self.assertRaises(ValueError):
            render(rows, pilot(rows), self.base/"history.sqlite3")

    def test_trace_only_change_preserves_approval(self):
        p = idea()
        board = self.s.board("loaf", p, self.html)
        self.s.approve("loaf", board["revision"])
        self.s.feedback("other", "unrelated", "yes", "New information", "series")
        again = self.s.board("loaf", p, self.html)
        self.assertNotEqual(board["board"], again["board"])
        self.assertEqual(board["revision"], again["revision"])
        self.assertEqual(self.s.approved("loaf")["script"], p["script"])

    def test_cli_round_trip(self):
        def run(*args):
            cmd = [sys.executable, SKILL/"scripts/studio.py", "--root", self.base, "--creator", "cli", *args]
            return json.loads(subprocess.check_output(cmd, text=True))
        run("feedback","prev","primary","drawing","Show it","--scope","series","--when","intent=explain")
        ctx = run("context","new","food","--intent","explain")
        self.assertIn("primary", ctx["preferences"])
        f = self.base/"input.json"
        f.write_text(json.dumps(self.plan))
        b = run("board","new",f,"--out",self.html)
        f.write_text(json.dumps(dict(board=b["board"], offered=[self.first], label=None)))
        e = run("observe","new",f)
        f.write_text(json.dumps(dict(board=b["board"], presentation=e, action="picked", title=self.first)))
        run("observe","new",f)
        self.assertEqual(run("pilot")["decisions"], 1)
        self.assertEqual(run("pilot")["changed_order"], 1)
