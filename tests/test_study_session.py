"""Synthetic immediate-influence trials. Never open a production workspace."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import base64
from http.client import HTTPConnection
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "plugins/reel-studio/skills/make-a-reel/scripts"
sys.path.insert(0, str(SCRIPTS))
from study_session import Study, server


class StudyTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(dir="/tmp")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = json.loads((ROOT / "examples/rain-study.json").read_text())
        self.study = Study(self.root)
        self.token = self.study.invite(self.plan, "P01")

    def act(self, action="state", **fields):
        return self.study.act(self.token, dict(action=action, **fields))

    def test_first_pass_is_blind_and_frozen(self):
        self.assertEqual(self.study.path.stat().st_mode & 0o077, 0)
        self.assertEqual(self.act(), {"stage": "consent"})
        self.assertEqual(self.study.export()["trials"], [])
        with self.assertRaises(ValueError):
            self.act("blind", choice="own")
        first = self.act("consent")
        self.assertEqual(first, self.act())
        self.assertEqual(set(first), {"stage", "brief", "options", "manifest"})
        for item in first["options"]:
            self.assertEqual(set(item), {"id", "opening", "beats"})
            self.assertRegex(item["id"], r"^[A-Za-z0-9_-]{20,}$")
        for secret in ("rank", "lens", "recommended", "contextual", "familiar", "unexpected",
                       "Half an umbrella", "scores", "P01", "rain-study", "title", "arm"):
            self.assertNotIn(secret, json.dumps(first))
        for kwargs in ({"choice": "own", "manifest": "other"},
                       {"choice": "contextual", "manifest": first["manifest"]},
                       {"choice": "own", "manifest": first["manifest"], "arm": "reveal"}):
            with self.assertRaises(ValueError):
                self.act("blind", **kwargs)
        self.plan["directions"][0]["opening"] = "New stimulus"
        with self.assertRaises(ValueError):
            self.study.invite(self.plan, "P01")
        self.assertEqual(first, self.act())
        with closing(sqlite3.connect(self.study.path)) as db, db:
            db.execute("UPDATE tasks SET content = replace(content,'blue shirt','green shirt')")
        with self.assertRaises(ValueError):
            self.act("blind", choice="own", manifest=first["manifest"])
        self.assertEqual(self.act("withdraw")["stage"], "withdrawn")

    def test_reveal_control_missingness_and_withdrawal(self):
        for n, arm in enumerate(["reveal", "control", "control"], 1):
            who = f"P0{n}"
            self.token = self.study.invite(self.plan, who)
            first = self.act("consent")
            manifest = first["manifest"]
            top = next(x["id"] for x in first["options"] if "blue" in x["opening"])
            other = next(x["id"] for x in first["options"] if x["id"] != top)
            with patch("study_session.secrets.choice", return_value=arm):
                second = self.act("blind", choice="own" if n == 2 else other, manifest=manifest)
            self.assertEqual(second["options"], first["options"])
            self.assertEqual(second.get("highlight"), top if arm == "reveal" else None)
            self.study = Study(self.root)
            self.assertEqual(self.study.invite(self.plan, who), self.token)
            self.assertEqual(self.act(), second)
            with self.assertRaises(ValueError):
                self.act("blind", choice=top, manifest=manifest)
            if n == 3:
                break
            for choice, rating in [(top, 6), (top, True), ("own", 3)]:
                with self.assertRaises(ValueError):
                    self.act("final", choice=choice, manifest=manifest, identity=rating)
            self.act("final", choice=top if n == 1 else "own", manifest=manifest, quality=None)
            with self.assertRaises(ValueError):
                self.act("final", choice=top, manifest=manifest)
        report, = self.study.report()["tasks"].values()
        self.assertEqual(report["reveal"]["switched_to_top"], 1)
        self.assertEqual(report["control"]["missing_second"], 1)
        self.assertEqual(report["control"]["outside_final"], 1)
        self.assertEqual(report["difference"], 1)
        self.assertEqual(report["reveal"]["quality"]["n"], 0)
        self.assertEqual(self.study.withdraw("P01"), 1)
        report, = self.study.report()["tasks"].values()
        self.assertIsNone(report["difference"])
        self.assertNotIn("P01", json.dumps(self.study.export()))
        self.assertEqual(self.act("withdraw"), {"stage": "withdrawn"})
        self.assertEqual(self.act(), {"stage": "withdrawn"})
        with self.assertRaises(ValueError):
            self.act("consent")
        self.assertFalse((self.root / "studio.sqlite3").exists())

    def test_cli_resume_export_and_removal(self):
        scripts = self.root / "copy" / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        cli = [sys.executable, "-B", str(scripts / "study_session.py"), "--root", str(self.root)]
        def run(*args, success=True):
            proc = subprocess.run([*cli, *args], capture_output=True, cwd=self.root, text=True, timeout=15)
            self.assertEqual(proc.returncode == 0, success, proc.stderr)
            return proc.stdout

        self.assertEqual(json.loads(run("report"))["tasks"], {})
        self.act("consent")
        board = self.root / "board.json"
        board.write_text(json.dumps(self.plan))
        with subprocess.Popen([*cli, "serve", str(board), "--participant", "P01"],
                              stdout=subprocess.PIPE, text=True, cwd=self.root) as proc:
            try:
                url = urlsplit(proc.stdout.readline().strip())
                self.assertEqual(url.hostname, "127.0.0.1")
                self.assertEqual(url.fragment, self.token)
                with closing(HTTPConnection(url.netloc, timeout=5)) as client:
                    client.request("POST", "/act", '{"action":"state"}', {
                        "Origin": "http://" + url.netloc, "Authorization": "Bearer " + url.fragment,
                        "Content-Type": "application/json"})
                    self.assertEqual(json.loads(client.getresponse().read()), self.act())
            finally:
                proc.terminate()
        target = self.root / "private.json"
        run("export", str(target))
        self.assertEqual(target.stat().st_mode & 0o077, 0)
        self.assertEqual(json.loads(target.read_text()), self.study.export())
        self.assertNotIn(self.token, target.read_text())
        run("export", str(target), success=False)
        self.assertEqual(json.loads(run("withdraw", "--participant", "P01")), {"removed": 1})
        self.assertEqual(json.loads(run("report"))["tasks"], {})
        self.assertEqual(self.act(), {"stage": "withdrawn"})

    def test_cannot_race_two_blind_choices(self):
        first = self.act("consent")
        def submit(option):
            try:
                return self.act("blind", choice=option["id"], manifest=first["manifest"])["stage"]
            except ValueError:
                return "rejected"
        with ThreadPoolExecutor(3) as pool:
            self.assertCountEqual(pool.map(submit, first["options"]), ["second", "rejected", "rejected"])

    def test_participant_http_boundary(self):
        service = server(self.study, self.token)
        self.addCleanup(service.server_close)
        thread = threading.Thread(target=service.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(service.shutdown)
        host = "127.0.0.1:%d" % service.server_port
        def request(path="/act", action="state", **headers):
            client = HTTPConnection(host, timeout=5)
            try:
                base = {"Origin": "http://" + host, "Content-Type": "application/json",
                        "Authorization": "Bearer " + self.token}
                client.request("POST" if action else "GET", path,
                               json.dumps({"action": action}) if action else None, {**base, **headers})
                res = client.getresponse()
                self.assertEqual(res.getheader("Cache-Control"), "no-store")
                return res.status, res.read().decode()
            finally:
                client.close()
        status, page = request("/", None)
        self.assertEqual(status, 200)
        for word in ("withdraw", "resume", "consent"):
            self.assertIn(word, page.lower())
        for value in ("contextual", self.token, "innerHTML", "P01", "rain-study"):
            self.assertNotIn(value, page)
        for path in ("/report", "/keys", "/study.sqlite3", "/../study_session.py", "/act"):
            self.assertEqual(request(path, None)[0], 404)
        for headers in ({"Host": "bad.test"}, {"Origin": "null"}, {"Authorization": "Bearer invalid"},
                        {"Content-Type": "text/plain"}):
            self.assertEqual(request(action="consent", **headers)[0], 403)
        self.assertEqual(json.loads(request()[1]), {"stage": "consent"})
        self.assertEqual(json.loads(request(action="consent")[1]), self.act())
        self.assertEqual(json.loads(request(action="withdraw")[1])["stage"], "withdrawn")

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
    def test_motion_is_scoped_silent_and_matched(self):
        media = self.root / "allowed"
        media.mkdir()
        for route, color in zip(self.plan["directions"], ("red", "blue", "green")):
            clip = media / (route["lens"] + ".mp4")
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                            f"color={color}:s=90x160:r=24:d=0.75", "-metadata", "title=private",
                            "-c:v", "libx264", str(clip)], check=True)
            for i, beat in enumerate(route["beats"]):
                beat.update(clip=clip.name, at=i/4, duration=.25)
        with self.assertRaises((ValueError, OSError)):
            self.study.invite(self.plan, "P02", media / "missing")
        self.token = self.study.invite(self.plan, "P02", media)
        data = self.act("consent")
        for item in data["options"]:
            self.assertEqual(set(item), {"id", "video"})
            self.assertTrue(item["video"].startswith("data:video/mp4;base64,"))
            raw = base64.b64decode(item["video"].split(",")[1])
            for tag in (b"private", b"contextual", b"familiar", b"unexpected", b"soun"):
                self.assertNotIn(tag, raw)
        self.plan["directions"][0]["beats"][0]["duration"] = .125
        with self.assertRaisesRegex(ValueError, "duration"):
            self.study.invite(self.plan, "P03", media)
