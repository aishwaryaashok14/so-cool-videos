"""Exercise only installed scripts, in a subprocess isolated from the checkout."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT=Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"requires FFmpeg")
class Installed(unittest.TestCase):
    def test_clean_and_upgraded(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            target=root/".agents/skills/make-a-reel"
            args=[sys.executable,"-I",str(ROOT/"install_skill.py"),"--project",tmp]
            for label in ("clean","upgraded"):
                if label=="upgraded":
                    (target/"SKILL.md").write_text("---\nname: make-a-reel\n---\nOlder")
                    args.append("--upgrade")
                subprocess.run(args,cwd=tmp,check=True,capture_output=True)
                scripts=target/"scripts"
                def run(*args):
                    return json.loads(subprocess.check_output([sys.executable,"-E","-s",*map(str,args)],cwd=tmp))
                self.assertEqual(len(run(scripts/"doctor.py")["treatments"]),12)
                self.assertTrue((scripts/"workspace.html").is_file())
                self.assertTrue((scripts/"study.html").is_file())
                self.assertTrue((scripts/"research.html").is_file())
                self.assertTrue((target/"references/creative-research.md").is_file())
                snapshot=run(scripts/"research_demo.py",root/(label+".html"))
                self.assertEqual(snapshot["mode"],"rehearsal")
                self.assertIn("narrower choices",Path(snapshot["snapshot"]).read_text())
                self.assertTrue((scripts/"handoff.html").is_file())
                self.assertTrue((target/"references/portable-production.md").is_file())
                fixture=root/("portable-"+label)
                receipt=run(scripts/"portable_demo.py",fixture)
                for model in ("runway","veo","generic"):
                    handoff=run(scripts/"adapters.py",fixture/"creative-spec.json",model)
                    self.assertEqual(handoff["spec"],receipt["spec"])
                self.assertEqual(receipt["results"][0]["distinct_models"],2)
                sample=run(scripts/"rehearse.py",root/label)
                self.assertEqual(2,len(sample["cuts"]))
                self.assertEqual(2,len(set(c["digest"] for c in sample["cuts"])))
                self.assertNotEqual(sample["before"],sample["after"])
                self.assertFalse((root/".reel-studio").exists())
                cmd=[scripts/"director.py","--root",root/"fixture","persist"]
                if label=="clean":
                    prior=run(*cmd,"start","Preserve this fixture.")
                else:
                    self.assertEqual(prior,run(*cmd,"status"))
                    self.assertTrue(list((root/".agents/reel-backups").glob("*/make-a-reel/SKILL.md")))


class Package(unittest.TestCase):
    def test_install_does_not_copy_private_files_or_follow_links(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            bundle=folder/"plugins/reel-studio/skills/make-a-reel"
            shutil.copytree(ROOT/"plugins/reel-studio/skills/make-a-reel",bundle)
            installer=folder/"install_skill.py"
            shutil.copyfile(ROOT/"install_skill.py",installer)
            secret=folder/"personal.md"
            secret.write_text("not packaged")
            (bundle/"references/personal.md").symlink_to(secret)
            (bundle/"scripts/.env").write_text("placeholder")
            (bundle/"history.sqlite3").touch()
            subprocess.run([sys.executable,str(installer),"--project",tmp],check=True,capture_output=True)
            target=folder/".agents/skills/make-a-reel"
            self.assertTrue((target/"scripts/director.py").is_file())
            self.assertFalse((target/"references/personal.md").exists())
            self.assertFalse((target/"scripts/.env").exists())
            self.assertFalse((target/"history.sqlite3").exists())
