"""Render the recorded Paper Desk example to a new MP4 from its source assets."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE = Path(__file__).resolve().parent
ASSETS = ("approved.txt", "craft.py", "sleeve.py", "film.py", "sound.py", "desk.png",
          "hand.png", "pointing.png", "toast.png", "pieces.png")


def run(command, cwd):
    subprocess.run(command, cwd=cwd, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true", help="render the pre-narration visual cut")
    parser.add_argument("--output", type=Path, help="destination for the new MP4")
    args = parser.parse_args()
    name = "bread-preview.mp4" if args.preview else "bread-final.mp4"
    output = (args.output or SOURCE / "build" / name).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        parser.exit(1, f"Choose a new output path. {output} already exists.\n")
    for program in ("ffmpeg", "ffprobe"):
        if not shutil.which(program):
            parser.error(f"{program} must be on PATH")
    ff = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        for asset in ASSETS:
            shutil.copyfile(SOURCE / asset, work / asset)
        if not args.preview:
            shutil.copyfile(SOURCE / "aligned.json", work / "aligned.json")
        run([sys.executable, "film.py"], work)
        run([sys.executable, "sound.py"], work)
        audio = "foley.wav"
        if not args.preview:
            run(ff + ["-i", str(SOURCE / "elevenlabs-roger.mp3"), "-af",
                      "atempo=0.88,aresample=48000", "-c:a", "pcm_s16le", "narration.wav"], work)
            filters = ("[0:a]volume=1.03[voice];[1:a]volume=0.62[paper];"
                       "[voice][paper]amix=inputs=2:normalize=0:duration=longest,"
                       "alimiter=limit=0.94:level=false:latency=true,apad=pad_dur=0.12[mix]")
            run(ff + ["-i", "narration.wav", "-i", audio, "-filter_complex", filters,
                      "-map", "[mix]", "-ar", "48000", "-c:a", "pcm_s16le", "mix.wav"], work)
            audio = "mix.wav"
        probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                         "format=duration", "-of", "json", "picture.mp4"], cwd=work)
        duration = json.loads(probe)["format"]["duration"]
        cmd = ff + ["-i", "picture.mp4", "-i", audio, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy"]
        if args.preview:
            cmd += ["-shortest", "-b:a", "128k"]
        else:
            loudnorm = ("loudnorm=I=-16:TP=-1.5:LRA=8:measured_I=-23.7:measured_TP=-2.59:"
                        "measured_LRA=3.7:measured_thresh=-34.02:offset=0.68:linear=false,aresample=48000")
            cmd += ["-af", loudnorm, "-t", duration, "-b:a", "160k"]
        run(cmd + ["-c:a", "aac", "-movflags", "+faststart", "result.mp4"], work)
        (work / "result.mp4").rename(output)
    print(output)


if __name__ == "__main__":
    main()
