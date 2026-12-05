"""Inspect existing material, build silent selects and check an approved edit."""
import base64
from contextlib import contextmanager, ExitStack
import hashlib
import os
import stat
from tempfile import TemporaryDirectory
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


@contextmanager
def open_local(path):
    """Open a selected regular file. Never block waiting for a pipe or follow an alias."""
    path = Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("Select a regular local file")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as src:
        if not stat.S_ISREG(os.fstat(src.fileno()).st_mode):
            raise ValueError("Select a regular local file")
        yield src


def digest_file(path, output=None):
    digest = hashlib.sha256()
    with open_local(path) as src:
        while block := src.read(1024 * 1024):
            digest.update(block)
            if output is not None:
                output.write(block)
    return digest.hexdigest()


def _mov_boxes(src, start, end, depth=0):
    """Check QuickTime data references without reading the (often large) payload."""
    if depth > 8:
        raise ValueError("Invalid movie structure")
    while start < end:
        src.seek(start)
        header = src.read(8)
        length = int.from_bytes(header[:4], "big")
        body = start + 8
        if length == 1:
            length = int.from_bytes(src.read(8), "big")
            body += 8
        elif length == 0:
            length = end - start
        stop = start + length
        if len(header) != 8 or stop > end or stop < body:
            raise ValueError("Invalid movie box")
        name = header[4:]
        if name in (b"moov", b"trak", b"mdia", b"minf", b"dinf"):
            _mov_boxes(src, body, stop, depth + 1)
        elif name == b"dref":
            # A single empty URL with the self-contained flag is the portable case.
            src.seek(body)
            if stop - body != 20 or src.read(20) != bytes.fromhex("00000000 00000001 0000000c 75726c20 00000001"):
                raise ValueError("External movie references are unsupported")
        elif name in (b"rmra", b"rmda", b"rdrf", b"cmov"):
            raise ValueError("Indirect movie sources are unsupported")
        start = stop


def _demuxer(path):
    """Pin the parser from content. Do not let FFmpeg autodetect lists or sequences."""
    with path.open("rb") as src:
        head = src.read(16)
        if head[4:8] in (b"ftyp", b"moov", b"mdat", b"wide"):
            _mov_boxes(src, 0, path.stat().st_size)
            return "mov"
        if head[:4] == b"RIFF":
            if head[8:12] == b"WAVE":
                return "wav"
            if head[8:12] == b"WEBP":
                return "webp_pipe"
        for magic, fmt in ((b"\x89PNG\r\n\x1a\n", "png_pipe"), (b"\xff\xd8\xff", "jpeg_pipe"),
                           (b"\x1aE\xdf\xa3", "matroska"), (b"fLaC", "flac"), (b"OggS", "ogg"),
                           (b"ID3", "mp3"), (b"\xff\xfb", "mp3"), (b"\xff\xf3", "mp3"),
                           (b"\xff\xfa", "mp3"), (b"\xff\xf2", "mp3")):
            if head.startswith(magic):
                return fmt
    raise ValueError("Unsupported or indirect input. Select a self-contained local media file")


@contextmanager
def _snapshot(path, digest=None):
    with TemporaryDirectory(prefix="reel-source-") as folder:
        copy = Path(folder)/"input"
        with copy.open("xb") as output:
            actual = digest_file(path, output)
        if digest is not None and digest != actual:
            raise ValueError("Source changed. Inspect and approve the replacement before use")
        fmt = _demuxer(copy)
        args = ["-protocol_whitelist", "file", "-f", fmt]
        if fmt == "mov":
            args += ["-enable_drefs", "0", "-use_absolute_path", "0"]
        yield [*args, "-i", copy], actual


@contextmanager
def staged_input(path, digest=None):
    """Keep this context open until the command using its input arguments exits."""
    with _snapshot(path, digest) as (args, _):
        yield args


def probe(path, digest=None, *, decode=False):
    with _snapshot(path, digest) as (args, actual):
        return _probe(path, args, actual, decode)


def _probe(path, args, digest, decode=False):
    data = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", *args))
    streams = data["streams"]
    video = next((s for s in streams if s["codec_type"] == "video" and not s.get("disposition",{}).get("attached_pic")), {})
    audio = next((s for s in streams if s["codec_type"] == "audio"), {})
    w,h = video.get("width",0), video.get("height",0)
    if any(abs(m.get("rotation",0)) % 180 == 90 for m in video.get("side_data_list",[])):
        w,h = h,w
    if not (video or audio):
        raise ValueError("No readable picture or sound")
    if decode:
        # Verify pixels or PCM before labelling a header-only source available.
        sample = ["-map","0:V:0","-frames:v","1","-vf","scale=2:2","-f","rawvideo"] if video else [
            "-map","0:a:0","-frames:a","1","-f","s16le"]
        if not run("ffmpeg","-nostdin","-v","error","-xerror",*args,*sample,"-"):
            raise ValueError("No decodable frames")
    seconds = float(video.get("duration") or data["format"].get("duration") or 0)
    return dict(path=str(Path(path).absolute()),digest=digest,width=w,height=h,video=video.get("codec_name"),
                audio=audio.get("codec_name"), seconds=seconds, format=args[3],
                audio_seconds=float(audio.get("duration") or (seconds if audio and not video else 0)))


def frame(path, at, digest=None, crop=None):
    with staged_input(path, digest) as args:
        return _frame(path, at, args, crop)


def _frame(path, at, args, crop=None):
    if not isinstance(at,(int,float)) or at < 0 or not math.isfinite(at):
        raise ValueError("Invalid frame time")
    filters = "scale=360:512:force_original_aspect_ratio=decrease"
    if crop is not None:
        x, y, w, h = crop
        if not all(type(n) is int for n in crop) or min(x,y) < 0 or min(w,h) <= 0:
            raise ValueError("Invalid crop")
        filters = f"crop={w}:{h}:{x}:{y}:exact=1," + filters
    jpg = run("ffmpeg","-nostdin","-v","error","-ss",str(at),*args,
              "-frames:v","1","-vf",filters,
              "-c:v","mjpeg","-q:v","4","-f","image2pipe","-")
    if not jpg:
        raise ValueError(f"No picture at {at}s in {path}")
    return "data:image/jpeg;base64,"+base64.b64encode(jpg).decode("ascii")


def inspect_media(paths, out, samples, *, scope=None):
    """Accept explicit paths for legacy selects, or a list of current material records."""
    import materials
    if not 1 <= samples <= 24:
        raise ValueError("Choose 1 to 24 samples per clip")
    out.mkdir(parents=True,exist_ok=True)
    media, issues = [], []
    page = ['<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Footage selects</title><style>body{background:#191b20;color:white;font:15px system-ui;margin:4%}section{display:flex;overflow:auto;gap:10px}figure{margin:0}img{height:245px}figcaption{margin:8px 0}</style><h1>Footage selects</h1>']
    used = []
    paths = list(paths)
    if any(isinstance(item, dict) for item in paths):
        if not all(isinstance(item, dict) for item in paths):
            raise ValueError("Use current material records for all scoped selects")
        paths = materials.current(paths, scope)
    elif scope is not None:
        raise ValueError("Scoped selects require material records")
    for source in paths:
        record = source if isinstance(source, dict) else None
        try:
            if record is not None:
                materials.validate(record, scope=scope)
                if record["kind"] == "note" or record["kind"] in materials.SOUND:
                    media.append(record)
                    continue
            path = record["path"] if record is not None else source
            anchor = record["anchor"] if record is not None else {}
            with _snapshot(path, record["digest"] if record is not None else None) as (args, digest):
                info = _probe(path, args, digest)
                if not info["video"]:
                    media.append(info)
                    continue
                start, end = anchor.get("interval", [0, info["seconds"]])
                count = samples if end-start > .5 else 1
                times = [round(start+(end-start)*(i+.5)/count,6) for i in range(count)]
                if not start and end <= .5:
                    times = [0]
                group = []
                for t in times:
                    src = _frame(path, t, args, anchor.get("crop"))
                    group.append(f'<figure><img src="{src}" alt=""><figcaption>{t:.2f}s</figcaption></figure>')
                page += [f'<h2>{escape(Path(path).name)}</h2><section>',*group,'</section>']
                if record is not None:
                    used.append(record)
                media.append(dict(record or info, sample_times=times))
        except (OSError,ValueError) as e:
            issues.append(dict(id=record.get("id"), error=str(e)) if record is not None
                          else dict(path=str(source),error=str(e)))
    report = dict(media=media,issues=issues)
    preview = out/"selects.html"
    preview.write_text("".join(page),encoding="utf-8")
    if used:
        report["receipts"] = [materials.derivative(record, preview) for record in used]
    (out/"media.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    if not media:
        raise ValueError("No readable media. See "+str(out/"media.json"))
    return report


def _ranges(shots):
    """Use source seconds for every extracted shot, including deliberate callbacks."""
    if not shots:
        raise ValueError("Empty timeline")
    previous, warnings, cache = [], [], {}
    duration = 0
    for index, shot in enumerate(shots,1):
        path = str(Path(shot["source"]).absolute())
        start, end = shot["in"],shot["out"]
        if path not in cache:
            cache[path] = probe(path, shot.get("digest"))
        info = cache[path]
        if shot.get("digest",info["digest"]) != info["digest"]:
            raise ValueError(f"Shot {index} source changed")
        if not info["video"] or not 0 <= start < end <= info["seconds"]+.04:
            raise ValueError(f"Shot {index} needs a valid source video range")
        if not shot.get("callback") and any(p==path and min(b,end)-max(a,start)>.1 for p,a,b in previous):
            warnings.append(f"Shot {index} repeats footage. Replace or justify a callback.")
        previous.append((path,start,end))
        duration += end-start
    return duration,warnings,cache


def ranges(shots):
    return _ranges(shots)[:2]


def assemble(shots, target):
    duration,warnings,cache = _ranges(shots)
    target.parent.mkdir(parents=True,exist_ok=True)
    args = ["ffmpeg","-v","error","-nostdin","-n"]
    graph, inputs = [], []
    with ExitStack() as stack:
        staged = {path: stack.enter_context(staged_input(path, info["digest"])) for path, info in cache.items()}
        for i, shot in enumerate(shots):
            src = staged[str(Path(shot["source"]).absolute())]
            args += ["-ss",str(shot["in"]),"-t",str(shot["out"]-shot["in"]),*src]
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
    if data.get("caption_style") == "studio-v1" and data.get("captions") and not errors:
        from production import verify_captions
        try:
            verify_captions(data["export"], data["captions"])
        except ValueError as exc:
            errors.append(str(exc))
    if data.get("review") is None:
        warnings.append("Review the opening, decisive change, caption visibility, breathing and ending by eye and ear")
    return dict(media=info,errors=errors,warnings=warnings)
