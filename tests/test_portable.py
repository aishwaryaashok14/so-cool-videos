"""Model-independent specifications, provider plans and synthetic returned shots."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_studio import SKILL
import adapters
import creative_spec as spec
import director
import execution
import footage
import jobs
import portable_demo
import render
import research
import session


class Portable(unittest.TestCase):
    def setUp(self):
        self.plan=render.demo_plan()

    def test_same_input_different_adapters(self):
        original=spec.compile_plan(self.plan)
        saved=deepcopy(original)
        a,b,c=[adapters.packet(original,k) for k in ("runway","veo","generic")]
        self.assertEqual({a["spec"],b["spec"],c["spec"]},{original["id"]})
        self.assertEqual(original,saved)
        self.assertEqual(len({r["packet"] for r in (a,b,c)}),3)
        self.assertEqual(a["extra_frames"],0)
        self.assertEqual(b["extra_frames"],192)
        self.assertEqual(a["local_edit"],b["local_edit"])
        for x,y,z in zip(a["shots"],b["shots"],c["shots"]):
            self.assertEqual(x["use_frames"],y["use_frames"])
            self.assertEqual(x["request"]["body"]["ratio"],"720:1280")
            self.assertEqual(x["request"]["body"]["duration"],2)
            self.assertEqual(y["request"]["body"]["parameters"],dict(durationSeconds=4,generateAudio=False,
                            aspectRatio="9:16",sampleCount=1))
            self.assertEqual(y["request"]["body"]["instances"][0]["prompt"],z["request"]["prompt"])
        self.assertEqual(adapters.adapt(original,"auto"),a)

    def test_no_private_data_in_model_request(self):
        p=self.plan
        p.update(mode="supplied",script="These words are private.",locks=dict(voice_id="secret",take="recording"))
        route=p["directions"][0]
        route.update(private_note="internal opinions",fit=dict(matches=["perspective"]),references=[{"url":"https://test"}])
        route["beats"][0].update(camera="Pan up",text="private title",movement="Slide left",end_frame="Focus on a seed")
        p["visual_policy"]=dict(must=["Hold the first frame"],avoid=["lettering"])
        doc=spec.compile_plan(p,["private venue"])
        compiled=adapters.packet(doc,"veo")
        for secret in ("secret","internal opinions","https://test","recording","perspective"):
            self.assertNotIn(secret,json.dumps(doc))
        body=json.dumps(compiled["shots"])
        for phrase in ("These words","private venue","private title"):
            self.assertNotIn(phrase,body)
        for phrase in ("Pan up","Slide left","Focus on a seed","Hold the first frame","lettering"):
            self.assertIn(phrase,body)
        self.assertEqual(compiled["local_edit"]["sound"]["script"],p["script"])
        self.assertEqual(compiled["local_edit"]["overlays"][0]["text"],"private title")
        p["locks"]["take"]="another"
        self.assertNotEqual(spec.compile_plan(p,["private venue"])["id"],doc["id"])

    def test_malformed_and_tampered_specs(self):
        doc=spec.compile_plan(self.plan)
        doc["sound"]["script"]="Altered"
        with self.assertRaisesRegex(ValueError,"changed"):
            adapters.adapt(doc,"auto")
        for change in (lambda d:d.update(format="future"),lambda d:d["shots"][1].update(start=1),
                       lambda d:d["timing"].update(fps=60),lambda d:d.update(untrusted="extra"),
                       lambda d:d["visual"].update(generation="maybe"),lambda d:d["shots"][0].update(id="s100")):
            d=spec.compile_plan(self.plan)
            change(d)
            del d["id"]
            d["id"]=spec.digest(d)
            with self.assertRaises(ValueError):
                spec.check(d)

    def test_authored_timings_and_bounds(self):
        self.plan["seconds"]=20
        beats=self.plan["directions"][0]["beats"]
        for b,(start,end) in zip(beats,[(0,1.5),(1.5,5),(5,12),(12,20)]):
            b.update(start=start,end=end)
        doc=spec.compile_plan(self.plan)
        self.assertEqual(doc["timing"]["basis"],"planned")
        self.assertEqual([r["use_frames"] for r in adapters.packet(doc,"veo")["shots"]],[36,84,168,192])
        beats[-1].pop("end")
        with self.assertRaises(ValueError):
            spec.compile_plan(self.plan)
        beats[-1].update(start=13,end=20)
        with self.assertRaises(ValueError):
            spec.compile_plan(self.plan)

    def test_long_shots_and_non_ascii_are_never_truncated(self):
        self.plan["seconds"]=36
        doc=spec.compile_plan(self.plan)
        with self.assertRaisesRegex(ValueError,"8 seconds"):
            adapters.packet(doc,"veo")
        self.assertEqual(adapters.options(doc)["suggested"],"runway")
        self.plan["seconds"]=48
        self.assertEqual(adapters.options(spec.compile_plan(self.plan))["suggested"],"generic")
        self.plan["seconds"]=8
        self.plan["directions"][0]["beats"][0]["action"]="🎨"*500
        doc=spec.compile_plan(self.plan)
        self.assertEqual(adapters.options(doc)["suggested"],"veo")
        with self.assertRaisesRegex(ValueError,"1000"):
            adapters.packet(doc,"runway")
        self.assertIn("🎨"*500,adapters.packet(doc,"generic")["shots"][0]["request"]["prompt"])

    def test_browser_download_preserves_fractional_and_integral_source_times(self):
        p=self.plan
        b=p["directions"][0]["beats"][0]
        b.update(material="test",clip_digest="a"*64,at=2.0)
        doc=spec.compile_plan(p)
        doc["shots"][0]["source"]["at"]=2
        self.assertEqual(spec.check(doc),doc)
        packet=adapters.packet(doc,"veo")
        packet["local_edit"]["sound"]["script"]="Changed"
        self.assertEqual(doc["sound"]["script"],"")
        doc["shots"][0]["source"]["at"]=2.01
        with self.assertRaises(ValueError):
            spec.check(doc)

    def test_invalid_policy_never_reaches_approval(self):
        for rules in (dict(generation=True),dict(must="travel"),dict(unknown="extra")):
            with self.assertRaises(ValueError):
                spec.check_policy(rules)

    def test_sorted_json_keeps_the_same_model_requests(self):
        self.plan["directions"][0]["traits"].update(palette="blue",composition="wide")
        self.plan["directions"][0]["beats"][0].update(movement="left",continuity="blue pot")
        doc=spec.compile_plan(self.plan)
        sorted_doc=json.loads(json.dumps(doc,sort_keys=True))
        for tool in adapters.GENERATORS:
            self.assertEqual(adapters.packet(doc,tool),adapters.packet(sorted_doc,tool))

    def test_generation_forbidden(self):
        self.plan["visual_policy"]=dict(generation="forbidden")
        doc=spec.compile_plan(self.plan)
        for target in adapters.GENERATORS:
            with self.assertRaisesRegex(ValueError,"forbidden"):
                adapters.packet(doc,target)
        self.assertEqual(adapters.adapt(doc,"auto")["target"],"footage")

    def test_private_export_standalone_and_unknown_adapter(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"spec.json"
            doc=spec.compile_plan(self.plan)
            adapters.save(doc,path)
            self.assertEqual(path.stat().st_mode&0o777,0o600)
            with self.assertRaises(FileExistsError):
                adapters.save(doc,path)
            for name in ("creative_spec.py","adapters.py"):
                shutil.copyfile(SKILL/"scripts"/name,Path(tmp)/name)
            out=subprocess.check_output([sys.executable,"-E","-s","adapters.py",str(path),"runway"],cwd=tmp)
            self.assertEqual(json.loads(out),adapters.packet(doc,"runway"))
            self.assertEqual(len(list(Path(tmp).glob("*.json"))),1)
            with self.assertRaises(ValueError):
                adapters.packet(doc,"unknown")


class RoundTrip(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s=session.open_studio(tmp.name,"synthetic","drawing","rehearsal")
        self.addCleanup(shutil.rmtree,self.s.root,True)
        self.addCleanup(self.s.db.close)
        self.r="test"

    def go(self,action,**fields):
        return director.act(self.s,self.r,dict(action=action,**fields),session.version(self.s,self.r),origin="fixture")

    def begin(self,p):
        self.go("start",brief=p["brief"])
        self.go("freeze",plan=p)
        return self.go("draft",plan=p)

    def approve(self,d):
        self.go("approve",revision=d["revision"],instruction="Fixture only")

    def test_approval_cancellation_version_and_policy(self):
        p=render.demo_plan()
        d=self.begin(p)
        with self.assertRaises(ValueError):
            execution.current(self.s,self.r)
        self.approve(d)
        before=session.version(self.s,self.r)
        pack=execution.project(self.s,self.r,"vector")
        self.assertEqual(before,session.version(self.s,self.r))
        p["seconds"]=10
        self.go("draft",plan=p)
        scene=render.demo_scene()
        scene["execution"]=dict(target="vector",packet=pack["packet"])
        with self.assertRaisesRegex(ValueError,"Stale"):
            self.go("render",scene=scene)
        p["visual_policy"]=dict(generation="forbidden")
        d=self.go("draft",plan=p)
        with self.assertRaises(ValueError):
            execution.current(self.s,self.r)
        self.approve(d)
        self.go("cancel")
        with self.assertRaises(ValueError):
            execution.current(self.s,self.r)

    def test_comparison_and_exclusions(self):
        for bad in ({"look":0},{"story":False},{"pacing":6},{"guess":4}):
            with self.assertRaises(ValueError):
                execution.ratings({"fidelity":bad})
        info=dict(target="generic",packet="one",model="Tool 1",origin="declared",frames=48,shots=3,spec="a")
        rows=[dict(kind="finish",id=i,data=dict(execution=dict(info,spec=key),digest=d,seconds=2))
              for i,(key,d) in enumerate([("a","same"),("a","same"),("b","other")])]
        rows.append(dict(kind="finish",data={}))
        a,b=execution.groups(rows)
        self.assertEqual(a["cuts"][0]["duplicates"],[1])
        self.assertEqual(b["cuts"][0]["fidelity"],{})
        self.assertEqual(a["distinct_models"],1)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg")
    def test_real_local_rehearsal_without_network_or_history(self):
        with patch("socket.create_connection",side_effect=AssertionError):
            data=portable_demo.seed(self.s)
        report=research.report(self.s,"little-rain")
        self.assertEqual(data["results"],report["executions"])
        group,=data["results"]
        self.assertEqual(group["distinct_models"],2)
        self.assertEqual([r["origin"] for r in group["cuts"]],["local","local"])
        self.assertEqual([r["seconds"] for r in group["cuts"]],[8,8])
        self.assertEqual(report["counts"]["boards"],1)
        self.assertEqual(report["counts"]["answered"],0)
        self.assertFalse((self.s.base_root/"history.sqlite3").exists())
        with self.assertRaises(ValueError):
            portable_demo.seed(self.s)

    def video(self):
        clip=self.s.root/"clip.mp4"
        footage.run("ffmpeg","-v","error","-f","lavfi","-i","testsrc2=s=108x192:r=24:d=8",
                    "-f","lavfi","-i","sine=d=8","-c:v","libx264","-c:a","aac",clip)
        self.go("material",spec=dict(id="a",kind="clip",path=str(clip),permission="produce"))
        return footage.digest_file(clip)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg")
    def test_declared_returns_and_rejection_of_substitutions(self):
        p=render.demo_plan()
        self.approve(self.begin(p))
        sha=self.video()
        p["directions"][0]["beats"][0].update(material="a",at=.6)
        self.assertEqual(self.go("draft",plan=p)["status"],"approved")
        packet=execution.project(self.s,self.r,"runway")
        self.assertEqual(packet["requests"],3)
        self.assertNotIn("request",packet["shots"][0])
        scene=dict(execution=dict(target="runway",packet=packet["packet"]),
                   clips=[{"shot":q["shot"],"digest":sha,"material":"a","in":2*i}
                          for i,q in enumerate(packet["shots"])])
        for index,fields in [(0,{"in":2}),(0,{"material":"other"}),(1,{"shot":"s001"}),
                             (2,{"digest":"bad"}),(3,{"in":7})]:
            wrong=deepcopy(scene)
            wrong["clips"][index].update(fields)
            with self.assertRaises(ValueError):
                jobs.bind(self.s,self.r,self.s.approved(self.r),wrong)
        result=self.go("render",scene=scene)["review"]
        self.assertFalse(footage.probe(result["export"])["audio"])
        self.assertEqual(result["execution"]["origin"],"declared")
        self.go("finish",digest=result["digest"],lesson="Rehearsal",review=dict(muted="Synthetic"),
                fidelity=dict(story=4))
        group,=execution.groups(self.s.events(self.r))
        self.assertEqual(group["cuts"][0]["fidelity"],{"story":4})
        self.go("revoke",id="a")
        with self.assertRaises(ValueError):
            execution.current(self.s,self.r)
        with self.assertRaises(ValueError):
            self.go("render",scene=scene)
