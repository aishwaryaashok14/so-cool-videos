"""Offline checks for the installed production prerequisites and claims."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "plugins/reel-studio/skills/make-a-reel"
sys.path.insert(0, str(SKILL / "scripts"))
import doctor


class DoctorTests(unittest.TestCase):
    def test_no_media_tools_leaves_planning_available_without_creating_history(self):
        with TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, "-I", str(SKILL / "scripts/doctor.py")], cwd=folder,
                env={"PATH": folder, "ELEVENLABS_VOICE_ID": "private-voice"},
                capture_output=True, text=True, check=True)
            self.assertEqual(list(Path(folder).iterdir()), [])
        self.assertNotIn("private-voice", result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["python"]["status"], "ok")
        for tool in ("ffmpeg", "ffprobe", "narration"):
            self.assertEqual(report[tool]["status"], "missing")
            self.assertTrue(report[tool]["recovery"])
        self.assertIn("ELEVENLABS_API_KEY", report["narration"]["recovery"])
        self.assertEqual(report["treatments"]["footage-led"]["status"], "blocked")
        self.assertEqual(report["treatments"]["animated-diagram"]["status"], "blocked")

    def test_credential_presence_is_never_a_connection_test(self):
        with patch.dict(os.environ, {"ELEVENLABS_API_KEY": "secret-key",
                                     "ELEVENLABS_VOICE_ID": "secret-voice"}), \
                patch("urllib.request.urlopen", side_effect=AssertionError("network access")), \
                patch("subprocess.run", side_effect=subprocess.TimeoutExpired("secret-cmd", 1)):
            report = doctor.check()
            self.assertEqual(report["narration"]["status"], "configured_unverified")
            self.assertNotIn("secret-", json.dumps(report))
            self.assertEqual(report["ffprobe"]["status"], "unavailable")
            os.environ["ELEVENLABS_VOICE_ID"] = " "
            key_only = doctor.check()["narration"]
            self.assertEqual(key_only["status"], "configured_unverified")
            self.assertFalse(key_only["default_voice_configured"])
            self.assertIn("locks.voice_id", key_only["next_step"])

    def test_python_and_job_locking_are_independent_requirements(self):
        with patch.object(sys, "version_info", (3, 9, 0)), patch.dict(sys.modules, {"fcntl": None}):
            report = doctor.check()
        self.assertEqual(report["python"]["status"], "unsupported")
        self.assertIn("3.10", report["python"]["recovery"])
        self.assertEqual(report["job_lock"]["status"], "unavailable")
        self.assertIn("POSIX", report["job_lock"]["recovery"])
        self.assertEqual(report["treatments"]["footage-led"]["status"], "blocked")

    def test_video_and_audio_encoders_are_checked_by_exact_name(self):
        def output(args, **kwargs):
            self.assertNotIn("ELEVENLABS_API_KEY", kwargs["env"])
            self.assertNotIn("ELEVENLABS_VOICE_ID", kwargs["env"])
            return subprocess.CompletedProcess(args, 0, encoders if args[0] == "ffmpeg" else "ffprobe version 8")
        with patch("subprocess.run", side_effect=output):
            encoders = " V....D libx264rgb H.264\n A..... aac_at Audio"
            report = doctor.check()
            self.assertFalse(report["ffmpeg"]["libx264"])
            self.assertFalse(report["ffmpeg"]["aac"])
            self.assertEqual(report["treatments"]["hand-drawn-explainer"]["status"], "blocked")
            encoders += "\n V....D libx264 H.264"
            report = doctor.check()
            self.assertEqual(report["treatments"]["animated-diagram"]["status"], "prerequisites_found")
            self.assertIn("AAC", report["ffmpeg"]["recovery"])
            encoders += "\n A....D aac Audio"
            self.assertTrue(doctor.check()["ffmpeg"]["aac"])

    def test_bespoke_treatment_never_claims_an_adapter(self):
        result = subprocess.check_output([sys.executable, str(SKILL / "scripts/doctor.py"),
                                          "--treatment", "3d-cutaway"], text=True)
        rows = json.loads(result)["treatments"]
        self.assertEqual(list(rows), ["3d-cutaway"])
        self.assertEqual(rows["3d-cutaway"]["status"], "unsupported")
        self.assertIn("clip", rows["3d-cutaway"]["recovery"])

    def test_each_row_has_a_guide_assets_and_evidence_or_an_explicit_gap(self):
        text = (SKILL / "references/capabilities.md").read_text(encoding="utf-8")
        rows = [line.strip("|").split("|") for line in text.splitlines() if line.startswith("| [")]
        self.assertEqual(len(rows), 12)
        guides = set()
        for row in rows:
            self.assertEqual(len(row), 6)
            self.assertTrue(all(cell.strip() for cell in row))
            name = re.search(r"\(([-a-z0-9]+)\.md\)", row[0])[1]
            self.assertTrue((SKILL / "references" / (name + ".md")).is_file())
            guides.add(name)
        self.assertEqual(guides, set(doctor.check()["treatments"]))
