"""Focused checks for the second, advisory pass on visible action."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"plugins/reel-studio/skills/make-a-reel/scripts"))
import exploration
import divergence

FIXTURES = json.loads((ROOT/"tests/fixtures/direction-pairs.json").read_text())


def rain():
    return json.loads((ROOT/"examples/rain-study.json").read_text())["directions"]


def route(lines):
    return {"beats": [{"action": line} for line in lines]}


class DivergenceTests(unittest.TestCase):
    def test_umbrella_rewrite_slips_past_literal_contrast(self):
        routes = rain()
        rewrite = routes[1]
        rewrite["traits"].update(structure="slow reveal", viewpoint="commuter", payoff="dry together")
        rewrite.update(opening="A dark mark appears.", ending="One canopy for two.",
                       **route(FIXTURES["development"][0]["b"]))
        self.assertEqual(len(exploration.contrast(routes)), 3)
        diagnosis = divergence.compare(routes)
        self.assertEqual(diagnosis["pairs"][0]["status"], "repeated")
        self.assertEqual(diagnosis["retry"]["candidates"], [1])

    def test_same_source_and_location_do_not_determine_story(self):
        routes = rain()
        for d in routes:
            for beat in d["beats"]:
                beat.update(clip="one-take.mp4", at=1)
        before = copy.deepcopy(routes)
        result = divergence.compare(routes)
        self.assertEqual([pair["status"] for pair in result["pairs"]], ["distinct"] * 3)
        self.assertFalse(result["verified"])
        self.assertEqual(result["retry"]["action"], "review")
        self.assertEqual(routes, before)
        self.assertEqual(json.loads(json.dumps(result)), result)
        for pair in result["pairs"]:
            for cite in pair["evidence"]:
                beats = routes[cite["route"]]["beats"]
                for key in ("cause", "turn", "outcome"):
                    shot = cite[key]
                    self.assertEqual(beats[shot["beat"]-1]["action"], shot["action"])

    def test_cosmetic_changes_and_budget(self):
        a = rain()[0]
        b = copy.deepcopy(a)
        b.update(music="march", typography="sans", title="Another film")
        b["beats"][1]["action"] = b["beats"][1]["action"].replace("yellow", "blue")
        for attempt in range(3):
            result = divergence.compare([a, b], attempt=attempt)
            self.assertEqual(result["status"], "repeated")
            self.assertEqual(result["retry"]["remaining"], 2-attempt)
            self.assertEqual(result["retry"]["action"], "replace" if attempt < 2 else "fewer")
            self.assertFalse(result["verified"])
        for attempt in (3, -1, True):
            with self.assertRaises(ValueError):
                divergence.compare([a, b], attempt=attempt)

    def test_unclear_reversed_or_missing_material_is_not_verified(self):
        a = rain()[0]
        for other in (route(["One beat"]), route(["A", "B", "C"]),
                      dict(beats=a["beats"][::-1])):
            result = divergence.compare([a, other])
            self.assertEqual(result["status"], "uncertain")
            self.assertEqual(result["retry"]["candidates"], [])
        self.assertFalse(divergence.compare([a])["verified"])

    def test_review_packet_hides_identity_and_order_and_binds_actions(self):
        routes = rain()[:2]
        routes[0].update(title="SECRET", lens="SECRET", scores={"story": 5}, rank=999)
        routes[0]["beats"][0].update(clip="SECRET", label="SECRET", source="SECRET")
        packets = divergence.packets(routes)
        self.assertEqual(packets, divergence.packets(routes[::-1]))
        self.assertNotIn("SECRET", json.dumps(packets))
        self.assertEqual(set(packets[0]), {"id", "a", "b"})
        key = packets[0]["id"]
        evidence = dict(cause=1, turn=2, outcome=3)
        review = dict(status="distinct", reason="One offers cover, the other offers a seat.",
                      a=evidence, b=evidence, axes=dict(structure="reveal versus exchange",
                      viewpoint="wet arm versus whole bench", payoff="dry versus seated",
                      order="the new arrival precedes lifting the bag"))
        result = divergence.compare(routes, {key: review})
        self.assertTrue(result["verified"])
        self.assertEqual(result["retry"]["action"], "keep")
        for invalid in (dict(review, a=dict(evidence, turn=8)), dict(review, axes={}),
                        dict(review, b=dict(evidence, outcome=True)), {"status": "timeout"},
                        {"status": "uncertain", "reason": "The turn is off screen."}):
            result = divergence.compare(routes, {key: invalid})
            self.assertEqual(result["status"], "uncertain")
            self.assertFalse(result["verified"])
        partial = divergence.compare(rain(), {key: review})
        self.assertFalse(partial["verified"])
        self.assertEqual(partial["status"], "uncertain")
        identical = [routes[0], routes[0]]
        identical_id = divergence.packets(identical)[0]["id"]
        self.assertFalse(divergence.compare(identical, {identical_id: review})["verified"])
        routes[0]["beats"][2]["action"] = "A third stranger runs away."
        self.assertFalse(divergence.compare(routes, {key: review})["verified"])

    def test_same_opening_different_actions_and_payoff_beyond_rain(self):
        start = "The clock strikes eight."
        a = route([start, "A visitor gives her a letter.", "She unfolds the letter."])
        b = route([start, "The visitor catches a bus.", "The bus departs."])
        self.assertEqual(divergence.compare([a, b])["status"], "distinct")
        b["beats"][1]["action"] = "The visitor never catches the bus."
        self.assertEqual(divergence.compare([a, b])["status"], "uncertain")

    def test_independent_counts_include_abstentions_and_guard_overlap(self):
        result = divergence.evaluate(FIXTURES)
        self.assertEqual(result["development"]["n"], 3)
        self.assertEqual(result["development"]["abstentions"], 1)
        self.assertEqual(result["holdout"]["n"], 0)
        self.assertIsNone(result["holdout"]["error_rate"])
        a, b, c = copy.deepcopy(FIXTURES["development"])
        a.update(label="distinct", reviewer="T", blind=True)
        b.update(label="repeated", reviewer="T", blind=True)
        c.update(reviewer="T", blind=True)
        counts = divergence.evaluate(dict(development=[], holdout=[a,b,c]))["holdout"]
        self.assertEqual([counts[k] for k in ("false_alarms", "missed_duplicates", "abstentions")],
                         [1, 1, 1])
        self.assertEqual(counts["error_rate"], 1)
        for row in (dict(a, a=a["b"], b=a["a"]), dict(b, blind=False), dict(c, reviewer="")):
            with self.assertRaises(ValueError):
                divergence.evaluate(dict(development=[a], holdout=[row]))
