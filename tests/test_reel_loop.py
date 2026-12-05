import unittest
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from test_studio import Studio
import director
import render
import footage


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg required")
class Loop(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.s=Studio(Path(d.name),"a","series")
        self.addCleanup(self.s.db.close)
        self.r="seed"
        p=render.demo_plan()
        self.go("start",brief=p["brief"])
        self.go("freeze",plan=p)
        d=self.go("draft",plan=p)
        self.go("approve",revision=d["revision"],instruction="Render this draft.")

    def go(self,action,**data):
        return director.act(self.s,self.r,dict(data,action=action),director.state(self.s,self.r)["version"])

    def finish(self,digest):
        return self.go("finish",digest=digest,review={"muted":"Fixture review"},lesson="Keep the bloom visible.")

    def test_revision_export_and_next_brief(self):
        a=self.go("render",scene=render.demo_scene())["review"]
        self.assertFalse(footage.probe(a["export"])["audio"])
        self.assertEqual("finished",self.finish(a["digest"])["status"])
        b=self.go("draft",plan=render.demo_plan(True))
        with self.assertRaises(ValueError):
            self.go("render",scene=render.demo_scene(True))
        self.go("approve",revision=b["revision"],instruction="Use both flowers.")
        b=self.go("render",scene=render.demo_scene(True))["review"]
        self.assertNotEqual(a["digest"],b["digest"])
        self.assertTrue(Path(a["export"]).is_file())
        with self.assertRaises(ValueError):
            self.finish(a["digest"])
        result=self.finish(b["digest"])
        cut=result["cuts"][0]["id"]
        self.go("feedback",cut=cut,key="ending",value="linger",reason="Let the flowers land",scope="series")
        self.go("outcome",cut=cut,observed="2025-05-01",metrics={"saves":1},platform="fixture",window="24h")
        for kind in ("feedback","outcome"):
            self.assertEqual(a["digest"],self.s.latest(self.r,kind)["data"]["digest"])
        self.assertEqual(b["digest"],self.s.latest(self.r,"finish")["data"]["digest"])
        self.assertEqual("linger",self.s.context("next",[])["preferences"]["ending"]["value"])
        self.go("outcome",cut=result["cuts"][1]["id"],observed="2025-05-01",
                metrics={"completion_pct":90},platform="fixture",window="24h")
        self.go("outcome",cut=cut,observed="2025-05-01",
                metrics={"completion_pct":50},platform="fixture",window="24h")
        self.assertFalse(self.s.context("next",[])["comparisons"])

    def test_replay_and_swapped_file(self):
        scene=render.demo_scene()
        a=self.go("render",scene=scene)["review"]
        with patch.object(render,"render",side_effect=AssertionError):
            self.assertEqual(a,self.go("render",scene=scene)["review"])
        Path(a["export"]).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.finish(a["digest"])

    def test_late_result(self):
        original=render.render
        def late(*args):
            self.go("cancel")
            return original(*args)
        with patch.object(render,"render",side_effect=late),self.assertRaises(ValueError):
            self.go("render",scene=render.demo_scene())
        self.assertEqual("cancelled",director.state(self.s,self.r)["status"])

    def test_real_supplied_cut_and_rejected_bed(self):
        import json
        video,voice,alignment=(self.s.root/x for x in ("clip.mp4","note.wav","times.json"))
        footage.run("ffmpeg","-v","error","-f","lavfi","-i","color=red:s=120x160:r=24:d=2",video)
        footage.run("ffmpeg","-v","error","-f","lavfi","-i","sine=f=440:d=2",voice)
        alignment.write_text(json.dumps({"words":[dict(word="Here",start=.1,end=.4),
                                               dict(word="now.",start=1.4,end=1.8)]}))
        for key,path,kind in (("clip",video,"clip"),("voice",voice,"recording")):
            self.go("material",spec=dict(id=key,path=str(path),kind=kind,permission="produce"))
        plan=dict(render.demo_plan(),mode="supplied",seconds=2,script="Here now.",
                  locks=dict(take=footage.digest_file(voice),alignment=footage.digest_file(alignment)))
        plan["directions"][0]["beats"][0].update(material="clip",at=.5)
        d=self.go("draft",plan=plan)
        self.go("approve",revision=d["revision"],instruction="Use the supplied recording")
        scene=dict(shots=[{"material":"clip","in":0,"out":2}],
                   take=dict(material="voice",alignment=str(alignment)))
        review=self.go("render",scene=scene)["review"]
        self.assertTrue(footage.probe(review["export"])["audio"])
        self.go("reject_voice",reason="Wrong recording")
        d=self.go("draft",plan=dict(plan,mode="voice-free",locks={},script=""))
        self.go("approve",revision=d["revision"],instruction="Without narration")
        scene.pop("take")
        scene["bed"]=dict(material="voice",gain=.2,speech_free=True)
        with self.assertRaisesRegex(ValueError,"rejected"):
            self.go("render",scene=scene)
        scene.pop("bed")
        movie=self.go("render",scene=scene)["review"]
        self.go("revoke",id="clip")
        with self.assertRaisesRegex(ValueError,"revoked"):
            self.go("finish",digest=movie["digest"],review=dict(muted="Picture",audio="No audio"),lesson="Test")

    def test_crash_after_moving_bundle(self):
        add=self.s.add
        def interrupted(reel,kind,data):
            if kind=="job" and data["status"]=="review":
                raise KeyboardInterrupt
            return add(reel,kind,data)
        with patch.object(self.s,"add",side_effect=interrupted),self.assertRaises(KeyboardInterrupt):
            self.go("render",scene=render.demo_scene())
        with patch.object(render,"render",side_effect=AssertionError):
            self.assertEqual("review",self.go("render",scene=render.demo_scene())["status"])
