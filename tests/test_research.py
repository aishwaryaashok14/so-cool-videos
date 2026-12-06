"""No production data, outside services or real participant responses."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_studio import idea
import director
import materials
import research
import research_demo as demo
import session


class Research(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.s=self.open()
        self.r="street"

    def open(self,creator="fixture",series="city",mode="rehearsal"):
        s=session.open_studio(self.root,creator,series,mode)
        if mode!="production":
            self.addCleanup(shutil.rmtree,s.root,True)
        self.addCleanup(s.db.close)
        return s

    def act(self,action,**fields):
        return director.act(self.s,self.r,dict(action=action,**fields),session.version(self.s,self.r))

    def start(self):
        p=demo.plan(0)
        self.act("start",brief=p["brief"])
        return p

    def board(self):
        p=self.start()
        self.act("freeze",plan=p)
        return self.act("draft",plan=p)

    def report(self):
        return research.report(self.s,self.r)

    def test_reading_without_recall_and_empty_report(self):
        self.s.feedback("prior","pace","slow","private history","series")
        self.s.feedback(self.r,"palette","sepia","older imported correction","reel")
        p=self.start()
        self.act("independent",words="Follow a wheel.")
        with patch("creative_memory.recall",side_effect=AssertionError):
            packet=research.reading(self.s,self.r)
        self.assertEqual(packet["own"],["Follow a wheel."])
        self.assertEqual(packet["instructions"],[])
        self.assertNotIn("slow",json.dumps(packet))
        with self.assertRaisesRegex(ValueError,"Freeze"):
            self.report()
        self.act("freeze",plan=p)
        self.assertEqual(self.report()["cases"],[])
        self.assertEqual(self.report()["recognition"],dict(n=0,mean=None))

    def test_cohort_replay_and_new_brief_advice(self):
        self.r=demo.seed(self.s,film=False)
        version=session.version(self.s,self.r)
        data=self.report()
        self.assertEqual(version,session.version(self.s,self.r))
        self.assertEqual(data["counts"]["sequences"],{"retained":1,"moved":4,"changed":1})
        self.assertEqual(data["counts"]["matched"],4)
        self.assertEqual(data["counts"]["labelled"],5)
        self.assertEqual(data["counts"]["reranked"],5)
        self.assertEqual(data["counts"]["before_offer"],1)
        self.assertFalse(data["patterns"])  # several traits changed together
        w,=data["windows"]
        self.assertEqual(w["signal"],"narrower choices")
        self.assertEqual(w["earlier"]["offered"],w["recent"]["offered"])
        self.assertEqual(w["recent"]["chosen"],0)
        self.assertAlmostEqual(w["earlier"]["chosen"],2/3,places=4)
        self.assertEqual(data["current_reading"]["original_position"],2)
        self.assertEqual(data["current_reading"]["rules"],["pace"])
        self.assertEqual(data["current_reading"]["before"]["script"],"")
        self.assertNotIn("script",data["cases"][0]["comparison"]["before"])
        self.r="next"
        p=self.start()
        self.act("freeze",plan=p)
        ctx=director.context(self.s,self.r)
        self.assertEqual(ctx["research"]["trend"]["signal"],"narrower choices")
        self.assertEqual(ctx["preferences"]["pace"]["value"],"hold")
        self.assertIn("departure",ctx["research"]["task"])
        with self.assertRaises(ValueError):
            demo.seed(self.s,film=False)

    def test_repeated_briefs_and_different_audiences_cannot_fill_window(self):
        self.r=demo.seed(self.s,film=False)
        events=list(self.s.events())
        def window():
            return research.project(events,"city",self.r,"rehearsal")["windows"][0]
        boards=[e["data"] for e in events if e["kind"]=="board"]
        last=deepcopy(boards[-1])
        boards[-1]["brief"]="  "+boards[0]["brief"].upper()
        self.assertEqual(window()["n"],5)
        self.assertEqual(window()["signal"],"waiting")
        boards[-1].update(last,audience="Book buyers")
        self.assertEqual(window()["n"],5)
        boards[-1].update(last)
        boards[-1]["directions"][0]["traits"].pop("payoff")
        self.assertEqual(window()["n"],5)

    def test_narrow_offers_and_wider_choices_are_distinct(self):
        self.r=demo.seed(self.s,film=False)
        events=list(self.s.events())
        for row in events:
            if row["kind"]=="board" and row["reel"] in [r[0] for r in demo.SCENES[-3:]]:
                a,b=row["data"]["directions"]
                b["traits"]["structure"]=a["traits"]["structure"]
        w,=research.project(events,"city",self.r,"rehearsal")["windows"]
        self.assertEqual(w["signal"],"narrower offers")
        rows=[research._case(name,[e for e in self.s.events(name)]) for name,*_ in demo.SCENES]
        for i,row in enumerate(rows):
            row["decision"]=100-i
        self.assertEqual(research.evolution(rows)[0]["signal"],"wider choices")

    def test_only_actual_offers_and_surviving_responses(self):
        d=self.board()
        a,b=[r["title"] for r in d["plan"]["directions"]]
        self.assertEqual(self.report()["counts"]["shown"],0)
        self.act("present",offered=[b],label=None)
        self.act("decide",choice="picked",title=b)
        self.assertFalse(self.report()["styles"])
        self.act("present",offered=[b,a],label=b)
        self.assertEqual(self.report()["counts"]["labelled"],0)
        self.act("decide",choice="picked",title=a)
        self.assertEqual(self.report()["counts"]["matched"],0)
        self.assertEqual(self.report()["counts"]["answered"],1)
        self.assertTrue(self.report()["styles"])
        self.act("decide",choice="own",words="Write a third ending.")
        self.assertEqual(self.report()["counts"]["actions"],{"own":1})
        self.assertFalse(self.report()["styles"])
        self.act("forget",event=self.s.latest(self.r,"decision")["id"])
        self.assertEqual(self.report()["cases"][0]["pick"],a)
        self.act("decide",choice="none")
        self.assertFalse(self.report()["windows"])

    def test_ratings_optional_scoped_removable_and_never_approval(self):
        d=self.board()
        for rating in (False,0,2.5,6,"3"):
            with self.assertRaises(ValueError):
                self.act("reflect",board=d["board"],recognition=rating)
        with self.assertRaises(ValueError):
            self.act("reflect",board=d["board"]+1,surprise=4)
        with self.assertRaises(ValueError):
            self.act("reflect",board=d["board"])
        after=self.act("reflect",board=d["board"],recognition=3,freedom=2)
        self.assertEqual(after["revision"],d["revision"])
        self.assertEqual(after["status"],"draft")
        self.assertEqual(self.report()["recognition"],dict(n=1,mean=3))
        self.assertEqual(self.report()["surprise"]["n"],0)
        self.act("reflect",board=d["board"],surprise=5)
        self.assertEqual(self.report()["recognition"]["n"],0)
        self.act("forget",event=self.s.latest(self.r,"reflection")["id"])
        self.assertEqual(self.report()["freedom"]["mean"],2)

    def test_exact_narration_and_runtime_change_without_reranking(self):
        p=idea()
        self.act("start",brief=p["brief"])
        self.act("feedback",key="music",value="none",reason="Leave room for the voice.")
        self.assertEqual(research.reading(self.s,self.r)["instructions"][0]["value"],"none")
        original=p["script"]
        p["runtime"]=dict(intent="explain a reaction",intent_source="inferred",situation="Dinner")
        self.act("freeze",plan=p)
        p["script"]="Watch the edge of the bowl. "+original
        p["runtime"]["situation"]="Breakfast"
        self.act("draft",plan=p)
        cmp=self.report()["first_proposal"]
        self.assertEqual(cmp["before"]["script"],original)
        self.assertEqual(cmp["after"]["script"],p["script"])
        self.assertEqual(cmp["changed"],["script"])
        self.assertEqual(cmp["context_change"],["situation"])
        self.assertEqual(cmp["original_position"],1)
        self.assertFalse(cmp["reranked"])

    def test_direct_edit_keeps_original_proposal_and_only_changed_beats(self):
        d=self.board()
        beats=[b["action"] for b in d["plan"]["directions"][0]["beats"]]
        with self.assertRaises(ValueError):
            self.act("edit",script="",beats=beats)
        beats[1]="Watch the last cyclist miss the boat."
        after=self.act("edit",script="",beats=beats)
        self.assertEqual(after["memory"][-1]["data"]["beats"],[2])
        report=self.report()
        self.assertEqual(report["counts"]["edited"],1)
        self.assertEqual(report["current_reading"]["changed"],["beats"])
        self.assertEqual(report["first_proposal"]["changed"],[])
        self.assertIsNone(report["current_reading"]["original_position"])
        self.assertEqual(report["counts"]["answered"],0)

    def test_material_changes_and_excerpts_without_paths(self):
        p=self.start()
        note=self.root/"source.txt"
        note.write_text("Not selected\nRead this one line.\n")
        self.act("material",spec=dict(id="note",kind="note",path=str(note),permission="reference",
                                      anchor=dict(lines=[2,2])))
        packet=research.reading(self.s,self.r)
        self.assertIn("Read this one line.",json.dumps(packet))
        self.assertNotIn("Not selected",json.dumps(packet))
        self.assertNotIn(str(note),json.dumps(packet))
        self.act("freeze",plan=p)
        self.act("revoke",id="note")
        self.assertFalse(research.reading(self.s,self.r)["materials"])
        self.act("draft",plan=p)
        self.assertFalse(self.report()["current_reading"]["same_sources"])
        self.assertNotIn("Read this one line.",json.dumps(self.report()))

    def test_private_snapshot_and_storage_boundaries(self):
        self.s=self.open(mode="production")
        with self.assertRaises(ValueError):
            demo.seed(self.s,film=False)
        for who,series in (("other","city"),("fixture","elsewhere")):
            other=self.open(who,series,"production")
            other.add("hidden","board",demo.plan(1))
        self.board()
        self.assertEqual(len(self.report()["cases"]),1)
        temp=self.open(mode="temporary")
        with self.assertRaises(ValueError):
            research.report(temp,self.r)
        data=self.report()
        data["series"]="</script><img src=x onerror=alert(1)>"
        target=self.root/"private.html"
        research.export(data,target)
        self.assertEqual(target.stat().st_mode&0o777,0o600)
        self.assertNotIn(data["series"],target.read_text())
        self.assertEqual(target.read_text().count("</script>"),1)
        with self.assertRaises(FileExistsError):
            research.export(data,target)
        with self.assertRaises(ValueError):
            research.export(data,self.root/"unsafe.js")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg")
    def test_clip_measurement_only_on_selected_area_and_interval(self):
        clip=self.root/"split.mp4"
        subprocess.run(["ffmpeg","-v","error","-f","lavfi","-i",
            "color=white:s=96x96:r=24:d=2,drawbox=x=0:y=0:w=48:h=96:c=red:t=fill:enable='lt(t,1)',"
            "drawbox=x=0:y=0:w=48:h=96:c=blue:t=fill:enable='gte(t,1)'",
            "-c:v","libx264",str(clip)],check=True)
        spec=dict(id="split",kind="clip",path=str(clip),permission="reference",measure=True)
        for start,end,colour in ((0,1,"#f01010"),(1,2,"#1010f0")):
            row=materials.capture(dict(spec,anchor=dict(interval=[start,end],crop=[0,0,48,96])))
            self.assertEqual(row["visual"]["palette"],[dict(hex=colour,share=1.0)])
            self.assertEqual(row["visual"]["frames"],12)
            self.assertFalse(materials.evidence([row,materials.revoke(row)])["available"])
        with patch("visual.selection",side_effect=AssertionError):
            self.assertNotIn("visual",materials.capture(dict(spec,permission="unknown")))
            self.assertNotIn("visual",materials.capture(dict(spec,measure=False)))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg")
    def test_movie_measurement_and_real_history_isolation(self):
        self.r=demo.seed(self.s)
        data=self.report()
        self.assertEqual(data["counts"]["finished"],1)
        cut=data["cases"][-1]["visual"]
        self.assertEqual(cut["frames"],12)
        self.assertEqual(cut["median_seconds"],2)
        self.assertGreater(len(cut["palette"]),1)
        self.assertEqual(cut["captions"],0)
        self.assertFalse(list(self.open(mode="production").events()))
