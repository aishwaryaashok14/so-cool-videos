"""Synthetic local comparison, with no creator or production records."""
import base64
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "plugins/reel-studio/skills/make-a-reel/scripts"
sys.path.insert(0, str(SCRIPTS))
import taste_lab as lab


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class TasteLab(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base/"private"
        self.paths = [self.video("plain", 0), self.video("secret-filename", 2)]

    def video(self, name, size, rate=8):
        path = self.base/(name+".mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=white:s=32x48:r={rate}:d=1",
                        "-vf", f"drawbox=0:0:10:10:black:fill:enable='between(n,3,{2+size})'",
                        "-metadata", "title=hidden-film-label", "-g", "1", "-qp", "0",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)
        return path

    def prepare(self):
        return lab.prepare(self.root, self.paths, 3, 5, "hidden-factor", "1", "hidden-reason")

    def test_private_lock_and_response_order(self):
        prepared = self.prepare()
        self.assertEqual(prepared["verification"]["changed"], 2)
        page = Path(prepared["page"]).read_text()
        key = json.loads((self.root/"private.json").read_text())
        self.assertIn(prepared["lock"], page)
        for label in ("hidden-factor", "secret-filename", "hidden-reason", key["nonce"], "@@"):
            self.assertNotIn(label, page)
        for i in [1, 2]:
            movie = (self.root/f"Cut-{i}.mp4").read_bytes()
            self.assertNotIn(b"hidden-film-label", movie)
            self.assertIn(base64.b64encode(movie).decode(), page)
            self.assertEqual(lab.digest(movie), key["videos"][i-1])
        answer = dict(lock=prepared["lock"], choice="both", note="An observation")
        with self.assertRaises(ValueError):
            lab.respond(self.root, answer, True)
        for bad in [dict(answer, lock="wrong"), dict(answer, choice=""), dict(answer, note=[])]:
            with self.assertRaises(ValueError):
                lab.respond(self.root, bad)
        self.assertFalse((self.root/"blind.json").exists())
        reveal = lab.respond(self.root, answer)["reveal"]
        self.assertEqual(reveal["order"][int(reveal["pick"])-1], 1)
        self.assertEqual(lab.commitment(reveal), answer["lock"])
        after = dict(answer, choice="neither")
        with self.assertRaises(FileExistsError):
            lab.respond(self.root, after)
        lab.respond(self.root, after, True)
        self.assertEqual(json.loads((self.root/"blind.json").read_text()), answer)
        self.assertEqual(json.loads((self.root/"after.json").read_text()), after)
        with self.assertRaises(FileExistsError):
            self.prepare()

    def test_tampering(self):
        answer = dict(lock=self.prepare()["lock"], choice="unsure")
        private = self.root/"private.json"
        original = private.read_text()
        private.write_text(original.replace("hidden-reason", "new reason"))
        with self.assertRaises(ValueError):
            lab.respond(self.root, answer)
        private.write_text(original)
        (self.root/"Cut-1.mp4").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            lab.respond(self.root, answer)
        self.assertFalse((self.root/"blind.json").exists())

    def test_invalid_controls(self):
        other = self.video("different", 2, 10)
        for paths, start, stop in [(self.paths, 4, 5), (self.paths, 3, 4), (self.paths, 0, 8),
                                   ([self.paths[0]]*2, 3, 5), ([self.paths[0], other], 3, 5)]:
            with self.assertRaises(ValueError):
                lab.check_pair(paths, start, stop)
