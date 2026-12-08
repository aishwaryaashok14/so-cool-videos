"""Make an offline, recommendation-blind comparison of two silent MP4 cuts."""
import argparse
import base64
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import tempfile

CHOICES = ("1", "2", "both", "neither", "unsure")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def commitment(key):
    return digest(json.dumps(key, sort_keys=True, separators=(",", ":")).encode())


def inspect(path):
    """Check the actual presentation clock, then hash every decoded frame."""
    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_frames",
        "-show_entries", "frame=pts,duration", "-of", "json", str(path.resolve())]))
    streams = probe["streams"]
    if len(streams) != 1 or streams[0]["codec_name"] != "h264" or streams[0]["pix_fmt"] != "yuv420p":
        raise ValueError("Supply a silent H.264 MP4 with one yuv420p video track.")
    s = streams[0]
    rate = Fraction(s["avg_frame_rate"])
    tick = Fraction(s["time_base"])
    frames = probe["frames"]
    if rate <= 0 or any(int(f["pts"]) * tick * rate != i or
                        int(f["duration"]) * tick * rate != 1 for i, f in enumerate(frames)):
        raise ValueError("Use constant frame rate cuts starting at zero.")
    hashes = subprocess.check_output([
        "ffmpeg", "-v", "error", "-xerror", "-i", str(path.resolve()), "-fps_mode", "passthrough",
        "-f", "framehash", "-hash", "sha256", "-"], text=True)
    checks = [line.split(",")[-1].strip() for line in hashes.splitlines() if not line.startswith("#")]
    if not checks or len(checks) != len(frames):
        raise ValueError("Incomplete decode.")
    spec = {k: s.get(k) for k in ("width", "height", "sample_aspect_ratio", "color_range",
                                  "color_space", "color_transfer", "color_primaries", "side_data_list")}
    return dict(spec, fps=str(rate), frames=len(checks)), checks


def check_pair(paths, start, stop):
    (spec, left), (other, right) = map(inspect, paths)
    if spec != other:
        raise ValueError("Cuts must have the same picture format, frame count and clock.")
    if not 0 <= start < stop <= len(left) or stop - start == len(left):
        raise ValueError("Specify a shorter change window within the film.")
    changes = [i for i, (a, b) in enumerate(zip(left, right)) if a != b]
    if not changes or changes[0] < start or changes[-1] >= stop:
        raise ValueError("Require visible changes inside the window and identical frames outside it.")
    return dict(spec, first=changes[0], last=changes[-1], changed=len(changes))


def prepare(root, sources, start, stop, factor, pick, reason):
    if not factor.strip() or not reason.strip() or pick not in ("1", "2"):
        raise ValueError("Record the factor, pick and rationale privately before viewing.")
    # Freeze the same bytes that will be inspected and presented. Strip container labels.
    with tempfile.TemporaryDirectory() as tmp:
        paths = [Path(tmp) / f"{i}.mp4" for i in (1, 2)]
        for src, dest in zip(sources, paths):
            if src.suffix.lower() != ".mp4" or not src.is_file():
                raise ValueError("Select local MP4 files.")
            subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", str(src.resolve()),
                            "-map", "0", "-map_metadata", "-1", "-map_metadata:s", "-1",
                            "-map_chapters", "-1", "-c", "copy", "-movflags", "+faststart", str(dest)], check=True)
        audit = check_pair(paths, start, stop)
        movies = [p.read_bytes() for p in paths]
    order = [0, 1]
    secrets.SystemRandom().shuffle(order)
    clips = [movies[i] for i in order]
    key = dict(nonce=secrets.token_hex(32), factor=factor, reason=reason, window=[start, stop],
               order=[i+1 for i in order], pick=str(order.index(int(pick)-1)+1),
               videos=[digest(v) for v in clips], audit=audit)
    code = commitment(key)
    page = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    fps = Fraction(audit["fps"])
    page = page.replace("@@LOCK@@", code).replace("@@START@@", str(max(0, float(start/fps)-1.5)))
    page = page.replace("@@END@@", str(float(min(stop/fps+1.5, audit["frames"]/fps))))
    root.mkdir(parents=True, mode=0o700, exist_ok=False)
    for label, clip in enumerate(clips, 1):
        (root / f"Cut-{label}.mp4").write_bytes(clip)
        page = page.replace(f"@@VIDEO{label}@@", base64.b64encode(clip).decode())
    (root / "private.json").write_text(json.dumps(key, indent=2), encoding="utf-8")
    (root / "Taste-Lab.html").write_text(page, encoding="utf-8")
    return {"page": str(root/"Taste-Lab.html"), "lock": code, "verification": audit}


def respond(root, response, followup=False):
    key = json.loads((root/"private.json").read_text(encoding="utf-8"))
    code = commitment(key)
    if not isinstance(response, dict) or response.get("lock") != code:
        raise ValueError("Response does not match the original comparison.")
    if any(digest((root/f"Cut-{i}.mp4").read_bytes()) != expected
           for i, expected in enumerate(key["videos"], 1)):
        raise ValueError("The films have changed since the lock.")
    if response.get("choice") not in CHOICES or not isinstance(response.get("note", ""), str):
        raise ValueError("Invalid choice or note.")
    first = root/"blind.json"
    if followup and not first.is_file():
        raise ValueError("Record a blind answer before a follow-up.")
    path = root/"after.json" if followup else first
    result = dict(lock=code, choice=response["choice"], note=response.get("note", ""))
    with path.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    return {"saved": path.name, "response": result, "reveal": key}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    create = actions.add_parser("prepare")
    create.add_argument("root", type=Path)
    create.add_argument("sources", type=Path, nargs=2)
    create.add_argument("--window", type=int, nargs=2, required=True, metavar=("FIRST", "STOP"))
    create.add_argument("--factor", required=True)
    create.add_argument("--pick", choices=("1", "2"), required=True, help="Input number before shuffling")
    create.add_argument("--reason", required=True)
    for name in ("respond", "followup"):
        record = actions.add_parser(name)
        record.add_argument("root", type=Path)
        entry = record.add_mutually_exclusive_group(required=True)
        entry.add_argument("--file", type=Path)
        entry.add_argument("--choice", choices=CHOICES)
        record.add_argument("--note", default="")
        record.add_argument("--lock")
    a = parser.parse_args()
    try:
        if a.action == "prepare":
            result = prepare(a.root, a.sources, *a.window, a.factor, a.pick, a.reason)
        else:
            if a.file:
                answer = json.loads(a.file.read_text(encoding="utf-8"))
            else:
                answer = dict(lock=a.lock, choice=a.choice, note=a.note)
            result = respond(a.root, answer, a.action == "followup")
    except (OSError, ValueError, KeyError, ZeroDivisionError, subprocess.CalledProcessError) as e:
        parser.error(str(e))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
