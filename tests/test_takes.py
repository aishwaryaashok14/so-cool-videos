"""Paid effects use an offline provider and a real local reservation ledger."""
import base64
from io import BytesIO
import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from test_studio import idea
import director
import footage
import narrate
import session
import takes


class Takes(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.reel = "bread"
        self.plan = dict(idea(), script="Here now.", locks=dict(voice_id="chosen", model="model"))
        self.s = self.open()
        self.approve()
        self.real_narrate = narrate.narrate
        self.real_probe = footage.probe
        for context in (patch.dict(os.environ, ELEVENLABS_API_KEY="fake"),
                        patch("narrate.urlopen", side_effect=AssertionError("No network")),
                        patch("shutil.which", return_value="/mock/ffprobe"),
                        patch("footage.probe", return_value=dict(audio="mp3", audio_seconds=1))):
            context.start()
            self.addCleanup(context.stop)
        provider = patch("narrate.narrate", side_effect=self.record)
        self.provider = provider.start()
        self.addCleanup(provider.stop)

    def open(self, mode="production"):
        s = session.open_studio(self.base, "creator", "series", mode)
        self.addCleanup(s.db.close)
        if mode == "temporary":
            self.addCleanup(shutil.rmtree, s.root, True)
        return s

    def approve(self):
        result = self.s.board(self.reel, self.plan, self.s.root / "board.html")
        self.s.approve(self.reel, result["revision"])

    def record(self, script, voice, output, model, key):
        self.assertFalse(self.s.db.in_transaction)
        self.assertEqual(("Here now.", "chosen", "model", "fake"), (script.read_text(), voice, model, key))
        output.mkdir()
        (output / "voiceover.mp3").write_bytes(b"recording")
        (output / "alignment.json").write_text(json.dumps({"words": [
            dict(word="Here", start=0, end=.3), dict(word="now.", start=.5, end=.8)]}))

    def act(self, op, expected=None, action="synthesize", **data):
        return takes.perform(self.s, self.reel, dict(data, action=action),
                             expected or session.version(self.s, self.reel), op)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
    def test_offline_response_through_helper_and_real_probe(self):
        audio = footage.run("ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i",
                            "sine=frequency=440:duration=1", "-f", "mp3", "-")
        text = self.plan["script"]
        times = [i / 10 for i in range(len(text) + 1)]
        response = dict(audio_base64=base64.b64encode(audio).decode(), alignment=dict(
            characters=list(text), character_start_times_seconds=times[:-1], character_end_times_seconds=times[1:]))
        with patch("narrate.narrate", self.real_narrate), patch("footage.probe", self.real_probe), \
                patch("narrate.urlopen", return_value=BytesIO(json.dumps(response).encode())) as post:
            result = director.act(self.s, self.reel, dict(action="synthesize"),
                                  session.version(self.s, self.reel), "offline")
        self.assertEqual(Path(result["take"]["source"]).read_bytes(), audio)
        self.assertEqual(json.loads(post.call_args.args[0].data), dict(text=text, model_id="model"))
        post.assert_called_once()

    def test_one_request_across_operation_replay_new_ids_and_visual_changes(self):
        initial = session.version(self.s, self.reel)
        result = self.act("first", initial)
        self.s = self.open()
        self.assertEqual(result, self.act("first", initial))
        self.plan["seconds"] += 1
        self.approve()
        os.environ.pop("ELEVENLABS_API_KEY")
        self.assertEqual(result, self.act("reframe"))
        self.assertEqual(result["take"], takes.resolve(self.s, self.reel, self.plan))
        self.assertIsNone(takes.pending(self.s, self.reel))
        with self.assertRaisesRegex(ValueError, "reused"):
            self.act("first")
        Path(result["take"]["alignment"]).write_text("{}")
        with self.assertRaises(ValueError):
            takes.resolve(self.s, self.reel, self.plan)
        with self.assertRaises(ValueError):
            self.act("tampered")
        self.provider.assert_called_once()

    def test_no_connection_or_inspection_tool_never_creates_a_reservation(self):
        with patch.dict(os.environ, ELEVENLABS_API_KEY=""):
            with self.assertRaisesRegex(ValueError, "ELEVENLABS_API_KEY"):
                self.act("missing")
        with patch("shutil.which", return_value=None):
            with self.assertRaisesRegex(ValueError, "ffprobe"):
                self.act("no-probe")
        self.assertIsNone(takes.pending(self.s, self.reel))
        self.provider.assert_not_called()

    def test_only_approved_supported_locks_can_purchase(self):
        with self.assertRaises(ValueError):
            self.act("override", voice_id="other")
        for change in [dict(mode="supplied"), dict(locks={}), dict(locks={"voice_id": "v"}),
                       dict(locks=dict(self.plan["locks"], take_number=0)),
                       dict(locks=dict(self.plan["locks"], provider="other")),
                       dict(locks=dict(self.plan["locks"], voice_settings={"speed": 1.2}))]:
            self.plan = dict(idea(), **change)
            self.approve()
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.act("blocked")
        self.plan.update(script="New words")
        self.s.board(self.reel, self.plan, self.base / "board.html")
        with self.assertRaises(ValueError):
            self.act("stale")
        self.provider.assert_not_called()
        self.assertIsNone(takes.pending(self.s, self.reel))

    def test_new_take_requires_current_approval(self):
        first = self.act("first")
        self.plan["locks"]["take_number"] = 2
        self.s.board(self.reel, self.plan, self.base / "board.html")
        with self.assertRaises(ValueError):
            self.act("stale")
        self.approve()
        with self.assertRaises(ValueError):
            takes.resolve(self.s, self.reel, self.plan)
        self.assertNotEqual(first["reservation"], self.act("new")["reservation"])
        self.assertEqual(2, self.provider.call_count)

    def test_concurrent_worker_sees_committed_reservation(self):
        def overlap(*args):
            other = self.open()
            with self.assertRaisesRegex(ValueError, "econcile"):
                takes.perform(other, self.reel, {"action": "synthesize"},
                              session.version(other, self.reel), "parallel")
            self.record(*args)
        self.provider.side_effect = overlap
        self.act("first")
        self.provider.assert_called_once()

    def test_cannot_release_a_running_request(self):
        def overlap(*args):
            other = self.open()
            token = takes.pending(other, self.reel)
            with self.assertRaisesRegex(ValueError, "running"):
                takes.perform(other, self.reel, dict(action="reconcile", outcome="not_charged",
                              evidence="too early", reservation=token), session.version(other, self.reel), "clear")
            self.record(*args)
        self.provider.side_effect = overlap
        self.act("first")
        self.provider.assert_called_once()

    def test_malformed_alignment_never_becomes_a_receipt(self):
        def mismatch(*args):
            self.record(*args)
            (args[2] / "alignment.json").write_text('{"words":[]}')
        self.provider.side_effect = mismatch
        with self.assertRaisesRegex(ValueError, "transcript"):
            self.act("mismatch")
        self.assertTrue(takes.pending(self.s, self.reel))
        with self.assertRaisesRegex(ValueError, "econcile"):
            self.act("retry")
        self.assertIsNone(self.s.latest(self.reel, "take_receipt"))
        self.provider.assert_called_once()

    def test_lost_response_needs_evidence_and_explicit_reconciliation(self):
        self.provider.side_effect = TimeoutError("fake secret")
        with self.assertRaisesRegex(ValueError, "econcile") as err:
            self.act("first")
        self.assertNotIn("fake secret", str(err.exception))
        self.s = self.open()
        reservation = takes.pending(self.s, self.reel)
        self.assertTrue(reservation)
        with self.assertRaisesRegex(ValueError, "econcile"):
            self.act("retry")
        for token, evidence in [(reservation, ""), ("bad", "ref")]:
            with self.assertRaises(ValueError):
                self.act("wrong", action="reconcile", reservation=token, outcome="not_charged", evidence=evidence)
        self.provider.assert_called_once()
        self.act("clear", action="reconcile", reservation=reservation, outcome="not_charged", evidence="ref")
        self.assertIsNone(takes.pending(self.s, self.reel))
        self.provider.side_effect = self.record
        self.assertNotEqual(reservation, self.act("new")["reservation"])

    def test_recover_original_recording_after_timeout(self):
        self.provider.side_effect = TimeoutError
        with self.assertRaises(ValueError):
            self.act("first")
        token = takes.pending(self.s, self.reel)
        script = self.base / "text"
        script.write_text(self.plan["script"])
        original = self.base / "original"
        self.record(script, "chosen", original, "model", "fake")
        data = dict(action="reconcile", reservation=token, outcome="recovered", evidence="ref",
                    source=str(original / "voiceover.mp3"), alignment=str(original / "alignment.json"))
        saved = self.act("recover", **data)
        self.assertEqual(saved["take"], self.act("again")["take"])
        self.assertNotEqual(saved["take"]["source"], data["source"])
        self.provider.assert_called_once()

    def test_repair_after_atomic_move_before_receipt(self):
        original = self.s.add
        def interrupt(reel, kind, data):
            if kind == "take_receipt":
                raise KeyboardInterrupt
            return original(reel, kind, data)
        with patch.object(self.s, "add", side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
            self.act("first")
        self.s = self.open()
        self.assertTrue(self.act("resume")["take"])
        self.assertIsNone(takes.pending(self.s, self.reel))
        self.provider.assert_called_once()

    def test_rejected_audio_is_blocked_even_under_a_different_number_or_mode(self):
        first = self.act("first")
        digest = first["take"]["digest"]
        self.assertEqual(takes.reject(self.s, self.reel, "Wrong voice"), {"rejected": digest})
        with self.assertRaises(ValueError):
            takes.resolve(self.s, self.reel, self.plan)
        with self.assertRaisesRegex(ValueError, "take_number"):
            self.act("repeat")
        self.provider.assert_called_once()
        self.plan["locks"]["take_number"] = 2
        self.approve()
        with self.assertRaisesRegex(ValueError, "rejected"):
            self.act("same-audio")
        self.plan.update(mode="supplied", locks=dict(take=digest))
        self.approve()
        with self.assertRaisesRegex(ValueError, "rejected"):
            takes.check_rejected(self.s, self.reel, digest)
        self.plan["locks"]["take"] = "1" * 64
        self.approve()
        self.assertEqual(takes.reject(self.s, self.reel, "Wrong performance"), {"rejected": "1" * 64})
        with self.assertRaisesRegex(ValueError, "rejected"):
            takes.check_rejected(self.s, self.reel, "1" * 64)

    def test_cancelled_worker_cannot_publish_even_after_reapproval(self):
        def cancel(*args):
            self.record(*args)
            self.s.add(self.reel, "cancel", {})
            self.plan["seconds"] += 1
            self.approve()
        self.provider.side_effect = cancel
        with self.assertRaises(ValueError):
            self.act("first")
        self.assertIsNone(self.s.latest(self.reel, "take_receipt"))
        with self.assertRaises(ValueError):
            self.act("retry")
        self.provider.assert_called_once()

    def test_cancel_in_flight_and_reconcile_an_empty_temporary_branch(self):
        self.s = self.open("temporary")
        self.approve()
        marker = takes._guard(self.s, self.reel)
        def cancel(*args):
            other = session.open_studio(self.base, "creator", "series", "temporary", self.s.branch)
            purged = director.act(other, self.reel, dict(action="cancel"), session.version(other, self.reel))
            self.assertFalse(self.s.root.exists())
            self.assertEqual([(purged["pending"], b"")], [(f.name, f.read_bytes()) for f in marker.iterdir()])
            raise TimeoutError
        self.provider.side_effect = cancel
        with self.assertRaisesRegex(ValueError, "econcile"):
            self.act("first")
        self.s = self.open("temporary")
        status = director.state(self.s, self.reel)
        data = dict(action="reconcile", reservation=status["job"]["pending"], outcome="discarded", evidence="ref")
        result = director.act(self.s, self.reel, data, status["version"], "clear")
        self.assertEqual("removed", result["status"])
        self.assertFalse(self.s.root.exists())
        self.assertFalse(marker.exists())
        self.provider.assert_called_once()

    def test_temporary_purge_retains_only_opaque_guard_across_branches(self):
        self.s = self.open("temporary")
        self.approve()
        self.provider.side_effect = TimeoutError
        with self.assertRaises(ValueError):
            self.act("first")
        token = takes.pending(self.s, self.reel)
        self.assertRegex(token, r"^[0-9a-f]{32}$")
        purged = director.act(self.s, self.reel, dict(action="purge"), session.version(self.s, self.reel))
        self.assertEqual(purged["pending"], token)
        self.assertFalse(self.s.root.exists())
        self.s = self.open("temporary")
        self.assertEqual(token, takes.pending(self.s, self.reel))
        self.approve()
        with self.assertRaisesRegex(ValueError, "econcile"):
            self.act("retry")
        self.act("clear", action="reconcile", reservation=token, outcome="discarded", evidence="ref")
        self.assertIsNone(takes.pending(self.s, self.reel))
        self.provider.assert_called_once()
