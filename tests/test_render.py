"""The silent scene format is usable without footage or third-party Python packages."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SCRIPTS = Path(__file__).resolve().parents[1]/"plugins/reel-studio/skills/make-a-reel/scripts"
sys.path.insert(0, str(SCRIPTS))
import render


def eclipse():
    actions = ["A moon enters.", "It eclipses the sun.", "The sun reappears."]
    plan = dict(mode="silent", script="", seconds=1.5, draft_for="Eclipse",
                directions=[dict(title="Eclipse", beats=[dict(action=a) for a in actions])])
    scene = dict(seconds=1.5, background="#101030",
                 beats=[dict(start=i/2, end=(i+1)/2, action=a, requires=["sun", "moon"])
                        for i, a in enumerate(actions)],
                 layers=[dict(id=name, start=0, end=1.5, keys=keys,
                              shapes=[dict(oval=[0, 0, 130, 130], fill=color)])
                         for name, color, keys in [
                             ("sun", "#ffbd32", [[0, 360, 640, 1, 0]]),
                             ("moon", "#201e3f", [[0, 80, 640, 1, 0], [.5, 360, 640, 1, 0],
                                                 [1, 360, 640, 1, 0], [1.45, 640, 640, 1, 0]])]])
    return scene, plan


class RenderTests(unittest.TestCase):
    def test_approval_matches_actions_runtime_and_silent_mode(self):
        for revised in [False, True]:
            scene, plan = render.demo_scene(revised), render.demo_plan(revised)
            render.validate(json.loads(json.dumps(scene)), plan)
            with self.assertRaises(ValueError):
                render.validate(scene, render.demo_plan(not revised))
            for change in [dict(mode="voice-free"), dict(seconds=9), dict(script="Title"),
                           dict(draft_for="Another story")]:
                with self.assertRaises(ValueError):
                    render.validate(scene, dict(plan, **change))

    def test_missing_inactive_or_unsafe_geometry(self):
        for change in [lambda s: s["layers"].pop(),
                       lambda s: s["layers"][1].update(id="sun"),
                       lambda s: s["layers"][0].update(end=.5),
                       lambda s: s["layers"][0].update(keys=[[0, 0, 0, float("nan"), 0]]),
                       lambda s: s["layers"][1]["keys"].reverse(),
                       lambda s: s["layers"][0]["shapes"][0].update(file="/tmp/data"),
                       lambda s: s["layers"][0]["shapes"][0].update(fill="red;movie=bad"),
                       lambda s: s["layers"][0]["shapes"][0].update(oval=[1, 1, 1, 999999]),
                       lambda s: s["layers"][0].update(shapes=[dict(
                           polygon=[[0, (-1)**i*2048] for i in range(256)], fill="#ff0000")]*3),
                       lambda s: s["beats"][1].update(start=.6),
                       lambda s: s["beats"][0].update(requires=[]),
                       lambda s: s.update(seconds=10000)]:
            scene, plan = eclipse()
            change(scene)
            with self.assertRaises(ValueError):
                render.validate(scene, plan)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg and ffprobe")
    def test_revision_only_changes_the_ending(self):
        with TemporaryDirectory() as folder:
            samples = []
            for revised in (False, True):
                scene = render.demo_scene(revised)
                target = Path(folder)/f"cut-{revised}.mp4"
                render.render(scene, target)
                pixels = subprocess.check_output([
                    "ffmpeg", "-v", "error", "-i", target, "-vf",
                    "select='eq(n,0)+eq(n,115)+eq(n,182)',scale=72:128",
                    "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
                size = 72*128*3
                self.assertEqual(len(pixels), 3*size)
                samples.append([pixels[i:i+size] for i in range(0, len(pixels), size)])
            for first, revised in zip(samples[0][:2], samples[1][:2]):
                self.assertLess(sum(abs(a-b) for a, b in zip(first, revised))/size, 1)
            self.assertGreater(sum(abs(a-b) for a, b in zip(samples[0][-1], samples[1][-1]))/size, 5)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg and ffprobe")
    def test_render_an_unrelated_brief_and_check_actual_motion_and_hold(self):
        scene, plan = eclipse()
        render.validate(scene, plan)
        with TemporaryDirectory() as folder:
            target = Path(folder)/"film.mp4"
            render.render(scene, target)
            streams = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_streams", "-of", "json", target]))["streams"]
            self.assertEqual([s["codec_type"] for s in streams], ["video"])
            self.assertEqual(streams[0]["codec_name"], "h264")
            self.assertEqual(streams[0]["width"]*16, streams[0]["height"]*9)
            self.assertAlmostEqual(float(streams[0]["duration"]), 1.5, places=2)
            center = subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", target, "-vf", "crop=8:8,scale=1:1",
                "-pix_fmt", "gray", "-f", "rawvideo", "-"])
            self.assertGreater(center[0], 140)
            self.assertLess(max(center[13:23]), 60)
            self.assertGreater(center[-1], 140)
            before = target.read_bytes()
            with self.assertRaises((FileExistsError, ValueError)):
                render.render(scene, target)
            self.assertEqual(target.read_bytes(), before)
