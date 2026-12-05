"""Report local Reel Studio prerequisites without opening a project or contacting a provider."""
import argparse
import json
import os
import subprocess
import sys


# Keys match the installed treatment guides. These are input formats, not style generators.
RENDERERS = {
    "footage-led": "footage",
    "paper-desk": "bespoke",
    "plot-twist": "bespoke",
    "vox-paper-collage": "bespoke",
    "hand-drawn-explainer": "wordless-shapes",
    "object-demonstration": "footage",
    "green-screen-commentary": "bespoke",
    "map-explainer": "bespoke",
    "two-character-skit": "footage",
    "screen-recorded-walkthrough": "footage",
    "animated-diagram": "wordless-shapes",
    "3d-cutaway": "bespoke",
}


def probe(command, option):
    # Discard diagnostics, paths and environment values. FFREPORT could otherwise create a log.
    env = {k: os.environ[k] for k in ("PATH", "SystemRoot") if k in os.environ}
    try:
        result = subprocess.run([command, "-hide_banner", option], env=env, timeout=5,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, errors="replace", check=True)
    except FileNotFoundError:
        return "missing", ""
    except (OSError, subprocess.SubprocessError):
        return "unavailable", ""
    return "ok", result.stdout


def check(treatment=None):
    python_ok = sys.version_info >= (3, 10)
    python = dict(status="ok" if python_ok else "unsupported",
                  version=".".join(map(str, sys.version_info[:3])))
    if not python_ok:
        python["recovery"] = "Run the studio with Python 3.10 or newer."

    try:
        from fcntl import flock
    except ImportError:
        job_lock = dict(status="unavailable", recovery="Run jobs on a POSIX host with fcntl.flock.")
    else:
        job_lock = dict(status="ok")

    status, listing = probe("ffmpeg", "-encoders")
    encoders = {fields[1] for fields in map(str.split, listing.splitlines()) if len(fields) >= 2}
    ffmpeg = dict(status=status, libx264="libx264" in encoders, aac="aac" in encoders)
    if not ffmpeg["libx264"] or not ffmpeg["aac"]:
        if status == "ok":
            ffmpeg["status"] = "limited"
        ffmpeg["recovery"] = "Put FFmpeg with libx264 for video and AAC for sound on PATH."

    status, version = probe("ffprobe", "-version")
    if status == "ok" and not version.startswith("ffprobe version "):
        status = "unavailable"
    ffprobe = dict(status=status)
    if status != "ok":
        ffprobe["recovery"] = "Install ffprobe alongside FFmpeg on PATH before inspecting or verifying media."

    # Jobs use the approved voice, even when the standalone helper has an environment default.
    narration = dict(status="configured_unverified",
                     default_voice_configured=bool(os.environ.get("ELEVENLABS_VOICE_ID", "").strip()),
                     next_step="Check the approved locks.voice_id and locks.model before requesting a take.")
    if not os.environ.get("ELEVENLABS_API_KEY", "").strip():
        narration.update(status="missing", recovery="Keep the approved copy. Configure ELEVENLABS_API_KEY "
                         "privately before requesting a new take.")

    treatments = {}
    for name, renderer in RENDERERS.items():
        if treatment is not None and name != treatment:
            continue
        row = dict(render=renderer, status="prerequisites_found")
        if renderer == "bespoke":
            row.update(status="unsupported", recovery="Keep the shot plan. Produce the specialty shots "
                       "separately and edit permitted finished clips with the footage workflow.")
        elif not (python_ok and job_lock["status"] == "ok" and ffmpeg["libx264"]
                  and ffprobe["status"] == "ok"):
            row.update(status="blocked", recovery="Resolve the Python, job lock, video encoder or ffprobe issue above.")
        treatments[name] = row
    return dict(python=python, job_lock=job_lock, ffmpeg=ffmpeg, ffprobe=ffprobe,
                narration=narration, treatments=treatments)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--treatment", choices=RENDERERS, help="Limit the report to one treatment guide")
    args = parser.parse_args()
    print(json.dumps(check(args.treatment), indent=2))


if __name__ == "__main__":
    main()
