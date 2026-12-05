"""Replay fixtures use the creator-filtered rows yielded by Studio.events()."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins/reel-studio/skills/make-a-reel/scripts"))
from hypotheses import derive


def plan(brief="Crossing", intent="reflect"):
    return dict(brief=brief, audience="Neighbours", mode="silent", tags=["street"],
                runtime=dict(intent=intent, intent_source="creator"),
                directions=[dict(title=t, traits=dict(pace=t), rank=40,
                                 scores=dict(feasibility=3, story=4, visual=3),
                                 beats=[dict(action=f"{brief} {t}")]) for t in ("trim", "hold")])


class HypothesisTests(unittest.TestCase):
    def setUp(self):
        self.rows = []

    def add(self, reel, kind, data, series="walks"):
        index = len(self.rows) + 1
        self.rows.append(dict(id=index, series=series, reel=reel, kind=kind, data=data,
                              recorded=f"2026-03-{min(index, 31):02}T00:00:00+00:00"))
        return index

    def choice(self, reel, title="hold", *, board=None, label=None, action="picked",
               offered=("trim", "hold"), series="walks", **extra):
        b = self.add(reel, "board", board or plan(reel), series)
        p = self.add(reel, "presentation", dict(board=b, offered=list(offered), label=label), series)
        data = dict(board=b, presentation=p, action=action, **extra)
        if title:
            data["title"] = title
        return self.add(reel, "decision", data, series)

    def view(self, current=None):
        return derive(iter(self.rows), "walks", "next", current or plan())

    def hold(self, current=None):
        return next(x for x in self.view(current) if x["value"] == "hold")

    def test_reorder_and_label_are_exposures_not_new_contrasts(self):
        ids = [self.choice("rain"), self.choice("rain", offered=("hold", "trim")),
               self.choice("duplicate", board=plan("  RAIN "), label="hold")]
        row = self.hold()
        self.assertEqual(row["evidence_ids"], ids)
        self.assertEqual(row["independent_contrasts"], 1)
        self.assertEqual(row["supporting_briefs"], 1)
        self.assertEqual([e["label"] for e in row["evidence"]], [None, None, "hold"])
        self.assertEqual(row["evidence"][1]["offered"], ["hold", "trim"])
        self.assertFalse(row["trial_eligible"])
        self.assertFalse(row["shadow"]["changed"])
        self.assertTrue(row["reason"] and row["alternative_explanations"] and row["disconfirm"])
        self.assertEqual(row["last_seen"], self.rows[-1]["recorded"])
        self.assertTrue(row["review_on"])

    def test_accepted_recommendations_and_recycled_set_cannot_qualify(self):
        for name in ("rain", "hill"):
            self.choice(name, label="hold")
        self.assertEqual(self.hold()["supporting_briefs"], 0)
        self.choice("gate", board=plan("gate"))
        self.choice("bus", board=dict(plan("gate"), brief="bus"))
        self.assertFalse(self.hold()["trial_eligible"])

    def test_full_history_pure_replay_and_fresh_tie_only(self):
        ids = [self.choice(str(i), label="trim") for i in range(10)]
        self.choice("elsewhere", "trim", series="trains")
        current = plan()
        before = deepcopy((self.rows, current))
        row = self.hold(current)
        self.assertEqual((self.rows, current), before)
        self.assertEqual(row["evidence_ids"], ids)
        self.assertEqual(row["supporting_briefs"], 10)
        self.assertEqual(row["kind"], "inferred")
        self.assertTrue(row["trial_eligible"])
        self.assertEqual(row["shadow"]["without"], ["trim", "hold"])
        self.assertEqual(row["shadow"]["with"], ["hold", "trim"])
        for alteration in (dict(chosen="trim"), dict(overrides=["pace"]),
                           dict(_trace=dict(rules={"pace": 91})), dict(brief="0"),
                           dict(runtime={"intent": "sell"})):
            self.assertFalse(self.hold(dict(current, **alteration))["shadow"]["changed"])
        for field in ("story", "visual", "feasibility", "rank", "missing"):
            stronger = plan()
            if field == "missing":
                stronger["directions"][1]["missing"] = "permission"
            elif field == "rank":
                stronger["directions"][0]["rank"] += 1
            else:
                stronger["directions"][1]["scores"][field] -= 1
            self.assertFalse(self.hold(stronger)["shadow"]["changed"], field)

    def test_conflicting_pick_is_a_counterexample_without_inferring_rejection(self):
        self.choice("hill")
        self.choice("lane")
        prior = self.hold()
        counter = self.choice("bus", "trim")
        row = self.hold()
        self.assertEqual(row["id"], prior["id"])
        self.assertEqual(row["status"], "review")
        self.assertEqual(row["conflicting_briefs"], 1)
        self.assertFalse(row["trial_eligible"])
        self.assertEqual(row["evidence"][-1]["action"], "picked")
        self.assertEqual(row["evidence_ids"][-1], counter)
        self.rows.pop()
        self.assertEqual(self.hold(), prior)
        self.rows.pop(1)  # Removing a presentation invalidates its dependent decision.
        self.assertEqual(self.hold()["supporting_briefs"], 1)

    def test_only_offered_feasible_contrasts_and_unambiguous_traits(self):
        ambiguous = plan()
        ambiguous["directions"][0]["traits"]["style"] = "paper"
        ambiguous["directions"][1]["traits"]["style"] = "ink"
        self.choice("rain", board=ambiguous)
        self.choice("solo", offered=("hold",))
        missing = plan("bus")
        missing["directions"][0]["missing"] = "no consent"
        self.choice("bus", board=missing)
        self.assertTrue(self.view())
        self.assertTrue(all(x["kind"] == "fact" and x["key"] is None for x in self.view()))
        self.assertEqual(self.view()[0]["supporting_briefs"], 0)

    def test_local_edits_and_independent_work_keep_provenance(self):
        for name, value in (("hill", "hold"), ("market", "trim")):
            b = self.add(name, "board", plan(name, intent=name))
            self.add(name, "feedback", dict(board=b, scope="reel", key="pace", value=value,
                                            reason="Only here"))
        self.choice("gate", None, action="own", words="Turn around")
        rows = self.view(dict(plan(), overrides=["pace"]))
        self.assertEqual({x["value"] for x in rows}, {"trim", "hold", None})
        self.assertTrue(all(x["kind"] == "fact" and not x["applicable"] for x in rows))
        own = next(x for x in rows if x["value"] is None)
        self.assertEqual(own["evidence"][0]["words"], "Turn around")
        self.add("hill", "feedback", dict(scope="reel", key="pace", value="clear"))
        self.assertNotIn("hold", [x["value"] for x in self.view()])

    def test_independent_submission_distinguished_from_post_offer_idea(self):
        self.add("rain", "brief", dict(brief="Under the umbrella", exposure="unknown"))
        self.add("rain", "decision", dict(action="own", words="Start with the wet sleeve"))
        self.choice("bus", None, action="own", words="Show the seat")
        before, after = [x["evidence"][0] for x in self.view()]
        self.assertEqual(before["brief"], "Under the umbrella")
        self.assertEqual(before["provenance"], "independent")
        self.assertEqual(before["exposure"], "unknown")
        self.assertEqual(after["provenance"], "after_offer")

    def test_correction_replaces_support_and_removal_erases_derived_evidence(self):
        self.choice("lane")
        self.choice("steps")
        self.assertTrue(self.hold()["trial_eligible"])
        self.rows[-1]["data"]["title"] = "trim"
        self.assertEqual(self.hold()["status"], "review")
        self.rows[-1].update(kind="removed", data={})
        self.assertEqual([x["value"] for x in self.view()], ["hold"])
        self.assertFalse(self.hold()["trial_eligible"])

    def test_rejection_alone_is_a_fact_and_never_an_inferred_preference(self):
        self.choice("lane", action="rejected")
        row, = self.view()
        self.assertEqual(row["kind"], "fact")
        self.assertFalse(row["applicable"])
        self.assertEqual(row["evidence"][0]["action"], "rejected")

    def test_no_silent_credit_for_edits_or_production(self):
        self.add("rain", "board", plan())
        for kind in ("approve", "outcome", "finish", "failure", "reference"):
            self.add("rain", kind, {})
        self.assertEqual(self.view(), [])
        self.choice("gate", action="reworked", words="Replace the last shot")
        self.choice("bus", None, action="none")
        self.assertFalse(any(x["supporting_briefs"] for x in self.view()))
        self.choice("rain", action="retained")
        self.assertEqual(self.hold()["supporting_briefs"], 1)
        self.choice("school", action="rejected")
        self.assertEqual(self.hold()["conflicting_briefs"], 1)
