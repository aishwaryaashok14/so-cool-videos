"""Inspect existing material, build silent selects and check an approved edit."""
import base64
from html import escape
import json
import math
from pathlib import Path
import subprocess


def run(*args):
    result = subprocess.run(args, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace")[-600:])
    return result.stdout


def probe(path):
    path = Path(path).resolve(strict=True)
    data = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path))
    streams = data["streams"]
    video = next((s for s in streams if s["codec_type"] == "video" and not s.get("disposition",{}).get("attached_pic")), {})
    audio = next((s for s in streams if s["codec_type"] == "audio"), {})
    w,h = video.get("width",0), video.get("height",0)
    if any(abs(m.get("rotation",0)) % 180 == 90 for m in video.get("side_data_list",[])):
        w,h = h,w
    return dict(path=str(path),width=w,height=h,video=video.get("codec_name"),audio=audio.get("codec_name"),
                seconds=float(video.get("duration") or data["format"].get("duration") or 0),
                audio_seconds=float(audio.get("duration") or 0))


def frame(path, at):
    if not isinstance(at,(int,float)) or at < 0 or not math.isfinite(at):
        raise ValueError("Invalid frame time")
    jpg = run("ffmpeg","-nostdin","-v","error","-ss",str(at),"-i",Path(path).resolve(strict=True),
              "-frames:v","1","-vf","scale=360:512:force_original_aspect_ratio=decrease",
              "-c:v","mjpeg","-q:v","4","-f","image2pipe","-")
    if not jpg:
        raise ValueError(f"No picture at {at}s in {path}")
    return "data:image/jpeg;base64,"+base64.b64encode(jpg).decode("ascii")


def inspect_media(paths, out, samples):
    if not 1 <= samples <= 24:
        raise ValueError("Choose 1 to 24 samples per clip")
    out.mkdir(parents=True,exist_ok=True)
    media, issues = [], []
    page = ['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Footage selects</title><style>body{background:#191b20;color:white;font:15px system-ui;margin:4%}section{display:flex;overflow:auto;gap:10px}figure{margin:0}img{height:245px}figcaption{margin:8px 0}</style><h1>Footage selects</h1>']
    for path in paths:
        try:
            info = probe(path)
            if not info["video"]:
                media.append(info)
                continue
            seconds = info["seconds"]
            times = [round(seconds*(i+.5)/samples,3) for i in range(samples)] if seconds > .5 else [0]
            group = []
            for t in times:
                src = frame(path,t)
                group.append(f'<figure><img src="{src}" alt=""><figcaption>{t:.2f}s</figcaption></figure>')
            page += [f'<h2>{escape(path.name)}</h2><section>',*group,'</section>']
            media.append(dict(info,sample_times=times))
        except (OSError,ValueError) as e:
            issues.append(dict(path=str(path),error=str(e)))
    report = dict(media=media,issues=issues)
    (out/"media.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    (out/"selects.html").write_text("".join(page),encoding="utf-8")
    if not media:
        raise ValueError("No readable media. See "+str(out/"media.json"))
    return report


def ranges(shots):
    """Use source seconds for every extracted shot, including deliberate callbacks."""
    if not shots:
        raise ValueError("Empty timeline")
    previous, warnings, cache = [], [], {}
    duration = 0
    for index, shot in enumerate(shots,1):
        path = str(Path(shot["source"]).resolve(strict=True))
        start, end = shot["in"],shot["out"]
        if path not in cache:
            cache[path] = probe(path)
        info = cache[path]
        if not info["video"] or not 0 <= start < end <= info["seconds"]+.04:
            raise ValueError(f"Shot {index} needs a valid source video range")
        if not shot.get("callback") and any(p==path and min(b,end)-max(a,start)>.1 for p,a,b in previous):
            warnings.append(f"Shot {index} repeats footage. Replace or justify a callback.")
        previous.append((path,start,end))
        duration += end-start
    return duration,warnings


def assemble(shots, target):
    duration,warnings = ranges(shots)
    target.parent.mkdir(parents=True,exist_ok=True)
    args = ["ffmpeg","-v","error","-nostdin","-n"]
    graph, inputs = [], []
    for i, shot in enumerate(shots):
        args += ["-ss",str(shot["in"]),"-t",str(shot["out"]-shot["in"]),"-i",Path(shot["source"]).resolve()]
        graph.append(f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=decrease,"
                     f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24,format=yuv420p,setpts=PTS-STARTPTS[v{i}]")
        inputs.append(f"[v{i}]")
    graph.append("".join(inputs)+f"concat=n={len(shots)}:v=1:a=0[cut]")
    run(*args,"-filter_complex",";".join(graph),"-map","[cut]","-an","-c:v","libx264","-preset","veryfast",
        "-movflags","+faststart",target.resolve())
    return dict(silent_selects=str(target),seconds=duration,warnings=warnings)


def tokens(text):
    return " ".join(text.split())


def check(plan, data):
    info = probe(data["export"])
    duration = info["seconds"]
    errors,warnings = [],[]
    if not info["video"] or duration <= 0 or abs(info["width"]/info["height"]-9/16)>.003:
        errors.append("Expected a playable vertical 9:16 video")
    if plan["mode"] == "silent" and info["audio"]:
        errors.append("A silent deliverable must have no audio stream")
    spoken = plan["mode"] in ("narrated","supplied")
    if spoken and not info["audio"]:
        errors.append("Missing narration audio stream")
    if info["audio_seconds"] and abs(duration-info["audio_seconds"])>.2:
        warnings.append("Check the sound tail and the last frame")
    if abs(duration-plan["seconds"])>max(2,plan["seconds"]*.1):
        warnings.append("Runtime has moved materially from the draft")
    if data.get("shots"):
        total, repeats = ranges(data["shots"])
        warnings.extend(repeats)
        if abs(duration-total)>.25:
            warnings.append("Source durations differ from export. Verify holds, transitions and speed changes.")
    if spoken and not plan.get("omit_captions"):
        words = plan["script"].split()
        alignment, cues = data.get("alignment",[]),data.get("captions",[])
        if not cues or len(alignment)!=len(words):
            errors.append("Supply one time pair per approved word and the actual caption cues")
        else:
            prev = -1
            for start,end in alignment:
                if not (0 <= start <= end <= duration+.08 and start >= prev):
                    errors.append("Invalid word timing")
                    break
                prev = start
            text = tokens(" ".join(c["text"] for c in cues))
            if text != tokens(plan["script"]):
                errors.append("Captions differ from approved copy")
            offset,prev = 0,0
            for i,cue in enumerate(cues,1):
                start,end = cue["start"],cue["end"]
                count = len(cue["text"].split())
                if not count or not (prev-.01 <= start < end <= duration+.08 and start>=0):
                    errors.append(f"Caption {i} overlaps or falls outside the cut")
                elif offset+count <= len(words):
                    first, last = alignment[offset][0], alignment[offset+count-1][1]
                    if abs(start-first)>.25 or end < last-.2 or end > last+.65:
                        errors.append(f"Caption {i} is out of sync with the recording")
                    if len(cue["text"])/(end-start)>24 and count>1:
                        warnings.append(f"Recheck reading speed at caption {i}")
                offset += count
                prev = end
    if data.get("review") is None:
        warnings.append("Review the opening, decisive change, caption visibility, breathing and ending by eye and ear")
    return dict(media=info,errors=errors,warnings=warnings)
