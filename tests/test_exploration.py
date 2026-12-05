import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_studio import Studio, idea
import exploration as exp
from individuality import VERSION, attribution, benchmark, study


def plan():
    p = idea()
    p.pop("draft_for")
    for i, d in enumerate(p["directions"]):
        d.update(lens=exp.ROLES[i], departure="A different opening")
        d["traits"].update(structure=["reveal","question","walk"][i],
                           viewpoint=["child","maker","shopper"][i],payoff=["answer","choice","reward"][i])
    return p


def trial(person="one", task="a"*24, session=1):
    return dict(format=VERSION, participant=person, task=task, session=session,
                order=list(exp.ROLES), recommended="contextual", revealed=True, blind="familiar",
                final="contextual", quality=4, identity=3,
                axes={r["lens"]:{k:r["traits"][k] for k in exp.AXES} for r in plan()["directions"]})


class ExplorationTests(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.s = self.connect("source")
        self.html = self.tmp/"example.html"

    def connect(self, path, taste=None):
        studio = Studio(self.tmp/path,"owner","travel", taste)
        self.addCleanup(studio.db.close)
        return studio

    def test_portability_scopes_and_expiry(self):
        self.s.feedback("r","music","none","private words","series")
        self.s.feedback("r","music","live","live takes","series",when=["tag=concert"])
        self.s.feedback("r","primary","art","another reason","creator",avoid=True)
        self.s.feedback("r","pace","slow","one reel only")
        self.s.feedback("r","hidden","original","remove this","series")
        self.s.feedback("r","hidden","clear","remove this","series")
        self.s.add("r","board",idea())
        self.s.add("r","approve",dict(revision="abc"))
        profile=exp.profile(self.s.events(),"owner","travel")
        self.assertEqual(len(profile["rules"]),3)
        for value in ("private words","live takes","hidden","pace","directions","approve","script"):
            self.assertNotIn(value,json.dumps(profile))
        other=self.connect("destination",profile)
        self.assertFalse(list(other.events()))
        self.assertEqual(other.context("x",["concert"])["preferences"]["music"]["value"],"live")
        self.assertEqual(other.context("x",[])["preferences"]["music"]["value"],"none")
        self.assertTrue(other.context("x",[])["preferences"]["primary"]["avoid"])
        other.feedback("x","music","room","override","series")
        self.assertEqual(other.context("x",[])["preferences"]["music"]["value"],"room")
        self.assertFalse(self.connect("destination").context("x",[])["preferences"].get("primary"))
        self.assertIn("portable",other.board("x",plan(),self.html)["trace"])
        other.feedback("x","music","clear","retire","series")
        self.assertNotIn("music",other.context("x",["concert"])["preferences"])

    def test_profile_validation(self):
        p=exp.profile([],"owner","travel")
        for bad in (dict(p,creator="other"),dict(p,series="studio"),dict(p,format="old"),
                    dict(p,notes="extra"),dict(p,rules=[{}])):
            with self.assertRaises(ValueError):
                self.connect("invalid",bad)
        out=self.tmp/"p.json"
        exp.write_new(out,p)
        with self.assertRaises(FileExistsError):
            exp.write_new(out,p)

    def test_context_and_challenge_packets_exclude_memory(self):
        self.s.feedback("r","primary","origami","personal","series")
        b=plan()
        b["runtime"]=dict(intent="delight",intent_source="creator",constraints="No faces",
                          hypothesis="history inference",instinct="private impulse")
        packets=exp.assignments(self.s,"other",b)
        self.assertIn("origami",json.dumps(packets["familiar"]))
        for name in ("contextual","unexpected"):
            encoded=json.dumps(packets[name])
            self.assertIn("No faces",encoded)
            for term in ("origami","history inference","private impulse","personal","directions"):
                self.assertNotIn(term,encoded)

    def test_shallow_variants_do_not_pass(self):
        p=plan()
        a,b,c=p["directions"]
        before=copy.deepcopy(b)
        b["traits"].update(structure=a["traits"]["structure"].upper(),payoff=a["traits"]["payoff"]+"!")
        with self.assertRaisesRegex(ValueError,"narrative"):
            self.s.board("loaf",p,self.html)
        p["directions"][1]=before
        self.assertEqual(len(self.s.board("loaf",p,self.html)["trace"]["contrasts"]),3)
        before["beats"]=copy.deepcopy(a["beats"])
        with self.assertRaisesRegex(ValueError,"same actions"):
            exp.contrast(p["directions"])
        c["lens"]="contextual"
        with self.assertRaises(ValueError):
            exp.contrast(p["directions"])

    def test_blind_output_omits_history_and_escapes_data(self):
        p=plan()
        p["brief"]="</script><script>unsafe()</script>"
        p["runtime"]={"hypothesis":"private context"}
        p["directions"][0]["references"]=[dict(label="private reference",url="https://example.org")]
        info=study(p,self.html)
        page=self.html.read_text()
        self.assertIn(info["task"],page)
        self.assertEqual(page.count("</script>"),1)
        for item in ("private context","private reference","__STUDY_DATA__",p["script"]):
            self.assertNotIn(item,page)
        with self.assertRaisesRegex(ValueError,"before"):
            study(dict(p,chosen=p["directions"][0]["title"]),self.html)

    def test_measurements_keep_control_and_missing_data_separate(self):
        a=trial()
        b=dict(trial("two"),blind="unexpected",final="own",quality=None,identity=None)
        c=dict(trial("three"),revealed=False,final="familiar")
        d=dict(trial(task="b"*24,session=2),final="unexpected")
        report=benchmark([d,c,a,b])
        group=report["tasks"][a["task"]]
        self.assertEqual(group["self_ratings"]["quality"],dict(mean=4,n=2))
        self.assertEqual(group["labelled"]["switched_to_top"],1)
        self.assertEqual(group["labelled"]["blind"]["pair_disagreement"],1)
        self.assertIsNone(group["labelled"]["final"]["pair_disagreement"])
        self.assertEqual(group["control"]["n"],1)
        self.assertEqual(report["trajectories"]["one"]["changed_dimensions"]["structure"],1)
        self.assertIsNone(report["trajectories"]["two"]["changed_dimensions"])

    def test_duplicate_and_malformed_exports(self):
        a=trial()
        for bad in (a,dict(a,session=2),dict(a,participant="two",quality=12),
                    dict(a,task="b"*24),dict(a,participant="three",recommended="unexpected")):
            with self.assertRaises(ValueError):
                benchmark([a,bad])

    def test_blind_reviews(self):
        r=dict(judge="J1",author="C1",piece="film1",choices=["C1","C2"],guess="C1",quality=4)
        result=attribution([r,dict(r,judge="J2",guess="C2",quality=2)])
        self.assertEqual(result["accuracy"],.5)
        self.assertEqual(result["mean_quality"],3)
        self.assertEqual(result["uniform_guess"],.5)
        for bad in (r,dict(r,judge="C1"),dict(r,judge="J2",author="C2"),dict(r,judge="J2",choices=["C1"])):
            with self.assertRaises(ValueError):
                attribution([r,bad])
