"""Offline edit fixtures. Tones exercise the recording clock, never speech recognition."""
from array import array
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/reel-studio/skills/make-a-reel/scripts"))
import footage
import production


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "requires FFmpeg")
class ProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        base = Path(folder.name)
        cls.video, cls.audio, cls.bed = (base / name for name in ("clip.mp4", "two.wav", "bed.wav"))
        # Landscape with embedded audio, a red first half, and a blue second half.
        footage.run("ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                    "color=red:s=320x180:r=24:d=1[a];color=blue:s=320x180:r=24:d=1[b];[a][b]concat=n=2",
                    "-f", "lavfi", "-i", "sine=f=900:d=2", "-c:v", "libx264", cls.video)
        footage.run("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=2:r=48000",
                    "-af", "volume=0:enable='between(t,0.45,1.3)'", cls.audio)
        footage.run("ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=200:d=2", cls.bed)

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.sidecar = self.root / "alignment.json"
        self.words = [{"word": "Here", "start": .1, "end": .4}, {"word": "now.", "start": 1.4, "end": 1.8}]
        self.sidecar.write_text(json.dumps({"words": self.words}))
        self.take = dict(source=str(self.audio), alignment=str(self.sidecar))
        self.shot = {"source": str(self.video), "in": 0, "out": 2}
        self.bed_track = dict(source=str(self.bed), gain=.2, speech_free=True)

    def cut(self, name, mode, script="", **scene):
        scene.setdefault("shots", [self.shot])
        plan = dict(mode=mode, script=script, seconds=2)
        timeline = production.render(scene, self.root / (name + ".mp4"), plan)
        report = footage.check(plan, timeline)
        self.assertEqual([], report["errors"])
        return timeline, report["media"]

    @staticmethod
    def peak(path, at):
        data = footage.run("ffmpeg", "-v", "error", "-ss", str(at), "-i", path,
                           "-t", "0.08", "-ac", "1", "-f", "s16le", "-")
        return max(map(abs, array("h", data)))

    def test_supplied_keeps_pause_and_retimes_only_marked_gap(self):
        kept, media = self.cut("long", "supplied", "Here now.", take=self.take)
        self.assertTrue(media["audio"])
        self.assertEqual(kept["alignment"], [[.1, .4], [1.4, 1.8]])
        self.assertLess(self.peak(kept["export"], .8), 50)
        self.assertGreater(self.peak(kept["export"], 1.45), 2000)
        short, media = self.cut("short", "supplied", "Here now.", take=dict(self.take, remove=[[.5, 1.25]]),
                                shots=[dict(self.shot, out=1.25)])
        self.assertAlmostEqual(1.25, media["seconds"], places=2)
        self.assertAlmostEqual(.65, short["alignment"][1][0])
        self.assertGreater(self.peak(short["export"], .7), 2000)
        self.assertEqual("Here now.", " ".join(c["text"] for c in short["captions"]))
        production.verify_captions(short["export"], short["captions"])
        with self.assertRaisesRegex(ValueError, "caption"):
            production.verify_captions(self.video, short["captions"])

    def test_valid_manifest_over_uncaptioned_vertical_movie_fails_playback_check(self):
        plan = dict(mode="supplied", script="Here now.", seconds=2, omit_captions=True)
        timeline = production.render(dict(shots=[self.shot], take=self.take), self.root / "bare.mp4", plan)
        self.assertEqual(timeline["captions"], [])
        self.assertFalse(footage.check(plan, timeline)["errors"])
        plan["omit_captions"] = False
        timeline["captions"] = [dict(text=w["word"], start=w["start"], end=w["end"]) for w in self.words]
        self.assertIn("caption pixels", " ".join(footage.check(plan, timeline)["errors"]))

    def test_alignment_is_a_bounded_regular_file_and_ranges_cannot_be_injected(self):
        alias = self.root / "alias.json"
        alias.symlink_to(self.sidecar)
        with self.assertRaisesRegex(ValueError, "regular"):
            self.cut("alias", "supplied", "Here now.", take=dict(self.take, alignment=str(alias)))
        for changed in [dict(out="1;movie=unselected.mp4"), dict(crop="fit[x];movie=other"),
                        dict(callback=True), dict(digest="wrong")]:
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                self.cut("unsafe", "silent", shots=[dict(self.shot, **changed)])

    def test_round_the_edit_clock_without_accumulating_per_shot_drift(self):
        shots = [{"source": str(self.video), "in": i*.15, "out": (i+1)*.15} for i in range(10)]
        timeline, media = self.cut("quick", "silent", shots=shots)
        self.assertAlmostEqual(1.5, timeline["seconds"])
        self.assertAlmostEqual(1.5, media["seconds"], places=2)

    def test_recorded_elevenlabs_shape_and_audible_bed(self):
        chars = list("Here now.")
        clock = [.1, .2, .3, .35, .4, 1.4, 1.5, 1.6, 1.7, 1.8]
        self.sidecar.write_text(json.dumps({"alignment": dict(characters=chars,
            character_start_times_seconds=clock[:-1], character_end_times_seconds=clock[1:])}))
        film, _ = self.cut("response", "narrated", "Here now.", take=self.take, bed=self.bed_track)
        self.assertEqual(film["alignment"], [[.1, .4], [1.4, 1.8]])
        self.assertGreater(self.peak(film["export"], .8), 200)
        self.assertEqual([c["text"] for c in film["captions"]], ["Here", "now."])

    def test_voice_free_silent_selection_and_transition(self):
        silent, media = self.cut("muted", "silent", "Here", shots=[
            dict(self.shot, **{"in": 1, "crop": "cover"}),
            dict(self.shot, out=1, crop="fit", transition="fade")])
        self.assertIsNone(media["audio"])
        self.assertEqual(9 * media["height"], 16 * media["width"])
        production.verify_captions(silent["export"], silent["captions"])
        def rgb(at, y):
            return footage.run("ffmpeg", "-v", "error", "-ss", str(at), "-i", silent["export"],
                               "-frames:v", "1", "-vf", f"crop=4:4:20:{y},scale=1:1", "-pix_fmt", "rgb24",
                               "-f", "rawvideo", "-")
        self.assertGreater(rgb(.25, 30)[2], 180)
        self.assertLess(max(rgb(1.5, 30)), 30)
        self.assertGreater(rgb(1.5, media["height"] // 2)[0], 180)
        self.assertLess(max(rgb(1, media["height"] // 2)), 40)
        _, media = self.cut("ambient", "voice-free", bed=self.bed_track)
        self.assertIsNotNone(media["audio"])

    def test_rejects_mismatch_clipped_words_unverified_sound_and_repeats(self):
        for message, mode, script, options in [
            ("approved", "supplied", "Here later.", dict(take=self.take)),
            ("word", "supplied", "Here now.", dict(take=dict(self.take, remove=[[.3, .8]]))),
            ("recording|take", "supplied", "Here now.", dict(take=self.take, shots=[dict(self.shot, out=1)])),
            ("speech", "voice-free", "", dict(bed=dict(self.bed_track, speech_free=False))),
            ("silent", "silent", "", dict(bed=self.bed_track)),
            ("take", "voice-free", "", dict(take=self.take)),
            ("repeat", "silent", "", dict(shots=[self.shot, self.shot])),
            ("range", "silent", "", dict(shots=[dict(self.shot, out=4)])),
            ("alignment", "supplied", "Here now.", dict(take=dict(self.take, alignment_digest=sha256(b"bad").hexdigest()))),
            ("read", "silent", "This end card needs more time", dict(shots=[dict(self.shot, out=.25)])),
        ]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                self.cut("bad", mode, script, **options)
            self.assertFalse((self.root / "bad.mp4").exists())
