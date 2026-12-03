import copy
import json
from datetime import date
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT/"plugins/reel-studio/skills/make-a-reel"
sys.path.insert(0,str(SKILL/"scripts"))
from studio import Studio, compare
from footage import check, inspect_media, ranges, assemble, probe

BREAD = ROOT/"productions/why-bread-rises"
FILM = BREAD/"Why-Bread-Rises-Paper-Desk.mp4"


def idea():
    p = json.loads((ROOT/"examples/bread-board.json").read_text())
    for d in p["directions"]:
        for b in d["beats"]:
            b.pop("clip")
    return p


class DirectionTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)
        self.html = self.base/"index.html"
        self.s = self.connect()

    def connect(self, creator="a",series="food"):
        s = Studio(self.base,creator,series)
        self.addCleanup(s.db.close)
        return s

    def feedback(self, scope, value, avoid=False):
        self.s.add("old", "feedback", dict(scope=scope,key="primary", value=value, avoid=avoid, reason="trial"))

    def test_scoped_learning_across_new_session(self):
        plan = idea()
        del plan["draft_for"]
        first,second = plan["directions"][:2]
        second["scores"] = first["scores"].copy()
        self.assertEqual(self.s.board("before",plan,self.html)["recommended"],first["title"])
        self.feedback("series","drawing")
        remembered = self.connect().board("after",plan,self.html)
        self.assertEqual(remembered["recommended"],second["title"])
        self.assertFalse(self.connect("b").context("after",[])["preferences"])
        self.assertFalse(self.connect(series="travel").context("after",[])["preferences"])
        self.feedback("reel","animation")
        self.assertEqual(self.s.context("old",[])["preferences"]["primary"]["value"],"animation")
        self.assertEqual(self.s.context("other",[])["preferences"]["primary"]["value"],"drawing")
        plan["chosen"] = first["title"]
        self.assertEqual(self.s.board("other",plan,self.html)["recommended"],first["title"])

    def test_specificity_and_clear(self):
        self.feedback("creator","drawing")
        self.feedback("series","paper",True)
        self.feedback("reel","animation")
        self.feedback("reel","clear")
        self.assertTrue(self.s.context("old",[])["preferences"]["primary"]["avoid"])
        self.feedback("series","clear")
        self.assertEqual(self.s.context("old",[])["preferences"]["primary"]["value"],"drawing")

    def test_feasible_before_missing_and_correct_script(self):
        p = idea()
        p["directions"][0]["missing"]="Permissions pending"
        with self.assertRaisesRegex(ValueError,"Top route changed"):
            self.s.board("a",p,self.html)
        del p["draft_for"]
        result = self.s.board("a",p,self.html)
        self.assertNotEqual(result["recommended"],"The hole in the toast")
        with self.assertRaisesRegex(ValueError,"direction alone"):
            self.s.approve("a",result["revision"])

    def test_approved_revision_and_recall(self):
        plan = idea()
        rev = self.s.board("one",plan,self.html)["revision"]
        self.s.approve("one",rev)
        self.assertEqual(self.s.approved("one")["script"],plan["script"])
        self.s.board("one",plan,self.html)
        self.assertEqual(len(list(self.s.events("one"))),2)
        plan["script"] += " Changed."
        self.s.board("one",plan,self.html)
        with self.assertRaises(ValueError):
            self.s.approved("one")
        with self.assertRaises(ValueError):
            self.s.approve("one",rev)
        self.assertEqual(self.s.context("new",["food"])["cases"][0]["revisions"],1)
        self.assertFalse(self.s.context("new",["software"])["cases"])

    def test_reference_needs_evidence(self):
        ref = dict(url="https://example.org/example", observed=str(date.today()), technique="match cut",
                   use_when="same anchor",limitation="position",tags=["food"],status="candidate")
        self.s.reference("one",ref)
        self.assertFalse(self.s.context("later",[])["techniques"])
        ref["status"]="tested"
        with self.assertRaises(ValueError):
            self.s.reference("one",ref)
        ref.update(test="compare two opening shots",result="anchor remains legible")
        self.s.reference("one",ref)
        self.assertEqual(len(self.s.context("later",["food"])["techniques"]),1)
        ref["status"]="retired"
        self.s.reference("one",ref)
        self.assertFalse(self.s.context("later",[])["techniques"])

    def test_board_is_portable_and_safe(self):
        p = idea()
        p["brief"] = "<script>oops</script>"
        self.s.board("one",p,self.html)
        content = self.html.read_text()
        self.assertIn("&lt;script&gt;",content)
        self.assertEqual(content.count("<article "),3)
        p["directions"][0]["references"][0]["url"]="javascript:bad"
        with self.assertRaises(ValueError):
            self.s.board("one",p,self.html)

    def test_no_footage_silent_and_supplied_skip_synthesis(self):
        for mode in ("silent","supplied","voice-free"):
            p=json.loads((ROOT/"examples/three-scraps.json").read_text())
            p["mode"]=mode
            if mode=="supplied":
                p["script"]="Three scraps."
            revision=self.s.board(mode,p,self.html)["revision"]
            self.s.approve(mode,revision)
            with self.assertRaises(ValueError):
                self.s.copy(mode,self.base/"approved.txt")
        self.assertFalse((self.base/"approved.txt").exists())

    def test_exact_words_and_current_override(self):
        p = idea()
        self.feedback("series","paper",True)
        p["overrides"]=["primary"]
        result=self.s.board("one",p,self.html)
        self.assertEqual(result["order"][0][1]["conflicts"],[])
        target=self.base/"approved.txt"
        with self.assertRaises(ValueError):
            self.s.copy("one",target)
        self.s.approve("one",result["revision"])
        self.s.copy("one",target)
        self.assertEqual(target.read_text(),p["script"])

    def test_duplicate_storyboards(self):
        p = idea()
        repeated=copy.deepcopy(p["directions"][0])
        repeated["title"]="Same story renamed"
        p["directions"][1]=repeated
        with self.assertRaisesRegex(ValueError,"repeat"):
            self.s.board("one",p,self.html)

    def test_analytics_separate_and_comparable(self):
        data=dict(platform="ig",window="7d",observed=str(date.today()),metrics={"reach":100,"saves":5})
        with self.assertRaises(ValueError):
            self.s.outcome("absent",data)
        for i in range(2):
            name=str(i)
            rev=self.s.board(name,idea(),self.html)["revision"]
            self.s.approve(name,rev)
            self.s.add(name,"finish",dict(seconds=48,revision=rev))
            self.s.outcome(name,copy.deepcopy(data))
            self.s.outcome(name,dict(data,metrics={"reach":100,"saves":4+i}))
        self.s.outcome("1",dict(data,window="1d"))
        ctx=self.s.context("later",["food"])
        self.assertEqual(len(ctx["comparisons"]),1)
        self.assertEqual(ctx["comparisons"][0]["metrics"]["saves_per_100_reached"],dict(n=2,median=4.5))
        self.assertFalse(ctx["preferences"])
        with self.assertRaises(ValueError):
            self.s.outcome("0",dict(data,metrics={"completion_pct":104}))


@unittest.skipUnless(shutil.which("ffprobe") and shutil.which("ffmpeg"),"requires FFmpeg")
class MediaTests(unittest.TestCase):
    def test_real_caption_clock(self):
        p = idea()
        alignment = json.loads((BREAD/"aligned.json").read_text())
        words = p["script"].split()
        self.assertEqual(words,(BREAD/"approved.txt").read_text().split())
        cues = [dict(text=word,start=start,end=min(end+.12,alignment[i+1][0] if i+1<len(words) else 48.375))
                for i,(word,(start,end)) in enumerate(zip(words,alignment))]
        data = dict(export=str(FILM),alignment=alignment,captions=cues)
        self.assertFalse(check(p,data)["errors"])
        cues[1]["text"] = "wrong"
        cues[2]["start"] += .5
        self.assertGreaterEqual(len(check(p,data)["errors"]),2)
        self.assertTrue(check(dict(p,mode="silent"),data)["errors"])

    def test_real_selects_and_reuse(self):
        with TemporaryDirectory() as tmp:
            out=Path(tmp)
            info=inspect_media([FILM,out/"unavailable.mov"],out,2)
            self.assertEqual(len(info["issues"]),1)
            self.assertEqual((out/"selects.html").read_text().count("<img "),2)
            shot={"source":str(FILM),"in":1,"out":1.5}
            self.assertTrue(ranges([shot,shot])[1])
            self.assertFalse(ranges([shot,dict(shot,callback="return")])[1])
            with self.assertRaises(ValueError):
                ranges([dict(shot,out=9999)])
            assemble([shot,dict(shot,**{"in":3,"out":3.5})],out/"cut.mp4")
            self.assertIsNone(probe(out/"cut.mp4")["audio"])
            self.assertFalse(check(dict(mode="silent",seconds=1),dict(export=out/"cut.mp4"))["errors"])


if __name__ == "__main__":
    unittest.main()
