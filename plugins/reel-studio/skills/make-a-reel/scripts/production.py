"""Bounded footage compositor. Authority, rights and provider calls belong to the job."""
from contextlib import ExitStack
from hashlib import sha256
from itertools import accumulate, pairwise
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import footage

VERSION = 1
FPS = 24
WIDTH, HEIGHT = 540, 960
# Five columns per character, top pixel in the low bit. The built-in face keeps
# captions available on FFmpeg builds without freetype, drawtext or libass.
_FONT = dict(zip(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
    """7e1111117e 7f49494936 3e41414122 7f4141221c 7f49494941 7f09090901
       3e41495172 7f0808087f 00417f4100 2040413f01 7f08142241 7f40404040
       7f020c027f 7f0408107f 3e4141413e 7f09090906 3e4151215e 7f09192946
       2649494932 01017f0101 3f4040403f 1f2040201f 3f4038403f 6314081463
       0708700807 6151494543
       2054545478 7f44444438 3844444420 384444447f 3854545418 087e090102
       1824a4a47c 7f04040478 00447d4000 004080847d 7f10284400 00417f4000
       7c04180478 7c08040478 3844444438 fc24242418 18242424fc 7c08040408
       4854545420 043f444420 3c4040207c 1c2040201c 3c4030403c 4428102844
       1ca0a0a07c 4464544c44
       3e5149453e 00427f4000 4261514946 2141454b31 1814127f10 2745454539
       3c4a494930 0171090503 3649494936 064949291e""".split(), strict=True))
_FONT.update({" ": "00", ".": "6060", ",": "8060", "!": "5f", "?": "0201510906",
              "'": "03", '"': "030003", ":": "3636", ";": "8066", "-": "080808",
              "(": "1c2241", ")": "41221c", "/": "2010080402", "+": "08083e0808",
              "%": "2313086462", "&": "3649552250", "$": "244a7f4a12", "#": "147f147f14",
              "“": "06030603", "”": "03060306", "‘": "0603", "’": "0306",
              "–": "08080808", "—": "0808080808", "…": "6000600060"})
CW, CH = 112, 14
X, Y = (WIDTH - CW * 4) // 2, 704


def _number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Use finite numeric seconds or gain")
    return value


def _card(text):
    """Rasterise a single high-contrast cue without passing text to an interpreter."""
    if not isinstance(text, str) or not 1 <= len(text) <= CW:
        raise ValueError("Choose a short readable caption")
    try:
        cols = b"\0".join(bytes.fromhex(_FONT[c]) for c in text)
    except KeyError as error:
        raise ValueError(f"Unsupported caption glyph {error.args[0]!r}. Use a compatible renderer.") from error
    if not text.strip() or len(cols) > CW - 8:
        raise ValueError("Split the caption into shorter readable phrases")
    image = bytearray([18]) * (CW * CH)
    for x, bits in enumerate(cols, (CW - len(cols)) // 2):
        for y in range(8):
            if bits & (1 << y):
                image[(y + 3) * CW + x] = 248
    return bytes(image)


def verify_captions(path, cues):
    """Compare every midpoint in the decoded export with the expected glyph mask."""
    if not cues or len(cues) > 500:
        raise ValueError("Missing or excessive caption cues")
    samples = [int((_number(c["start"]) + _number(c["end"])) * FPS / 2) for c in cues]
    select = "+".join(f"eq(n,{frame})" for frame in samples)
    try:
        with footage.staged_input(path) as args:
            pixels = footage.run("ffmpeg", "-v", "error", "-nostdin", *args,
                                 "-vf", f"select='{select}',crop={CW*4}:{CH*4}:{X}:{Y},"
                                 f"scale={CW}:{CH}:flags=area,format=gray",
                                 "-fps_mode", "passthrough", "-f", "rawvideo", "-")
    except ValueError as error:
        raise ValueError("Unable to inspect caption pixels in this export") from error
    size = CW * CH
    for i, cue in enumerate(cues):
        actual = pixels[i*size:(i+1)*size]
        expected = _card(cue["text"])
        if len(actual) != size or any((a > 128) != (b > 128) for a, b in zip(actual, expected)):
            raise ValueError(f"Missing or changed caption pixels at cue {i+1}")


def _words(take, script):
    with footage.open_local(take["alignment"]) as source:
        raw = source.read(4_000_001)
    digest = sha256(raw).hexdigest()
    if len(raw) > 4_000_000 or take.get("alignment_digest", digest) != digest:
        raise ValueError("Check the alignment file size and digest")
    doc = json.loads(raw)
    if not isinstance(doc, dict):
        raise ValueError("Supply a word or character alignment object")
    if "words" in doc:
        words = [(w["word"], w["start"], w["end"]) for w in doc["words"]]
    else:
        clock = doc.get("alignment")
        if not clock:
            raise ValueError("Supply the original character alignment or checked word times")
        chars, starts, ends = (clock[key] for key in (
            "characters", "character_start_times_seconds", "character_end_times_seconds"))
        if len(chars) != len(starts) or len(starts) != len(ends) or any(len(c) != 1 for c in chars):
            raise ValueError("Malformed character alignment")
        previous = 0
        for start, end in zip(starts, ends):
            if not previous <= _number(start) <= _number(end):
                raise ValueError("Invalid character alignment")
            previous = start
        words = [(m.group(), starts[m.start()], ends[m.end()-1]) for m in re.finditer(r"\S+", "".join(chars))]
    if not words or [w[0] for w in words] != script.split():
        raise ValueError("Recording transcript differs from approved words")
    return words


def _performance(take, script, duration):
    info = footage.probe(take["source"], take.get("digest"))
    length = info["audio_seconds"] or info["seconds"]
    if not info["audio"] or not 0 < length <= 3600:
        raise ValueError("Supply a timed audio recording")
    gaps = take.get("remove", [])
    if len(gaps) > 100:
        raise ValueError("Too many cuts in the recording")
    keeps, cursor = [], 0
    for start, end in gaps:
        if not cursor <= _number(start) < _number(end) <= length:
            raise ValueError("Mark ordered, disjoint gaps within the recording")
        if start > cursor:
            keeps.append((cursor, start))
        cursor = end
    if cursor < length:
        keeps.append((cursor, length))
    times, previous = [], 0
    for _, start, end in _words(take, script):
        if not previous <= _number(start) < _number(end) <= length:
            raise ValueError("Invalid word timing in the selected take")
        if any(a < end and b > start for a, b in gaps):
            raise ValueError("Removing this gap would clip a word")
        shift = sum(b-a for a, b in gaps if b <= start)
        times.append([round(start-shift, 6), round(end-shift, 6)])
        previous = end
    if times[-1][1] > duration or sum(b-a for a, b in keeps) > duration + .04:
        raise ValueError("Extend the picture or mark a gap to preserve the recording")
    return times, keeps


def _phrases(script, times, duration):
    cues = []
    for word, (start, end) in zip(script.split(), times):
        if cues and start - cues[-1]["end"] < .4 and len(cues[-1]["text"]) + len(word) < 17:
            cues[-1].update(text=cues[-1]["text"] + " " + word, end=end)
        else:
            cues.append(dict(text=word, start=start, end=end))
    for i, cue in enumerate(cues):
        limit = cues[i+1]["start"] if i+1 < len(cues) else duration
        cue["end"] = min(limit, cue["end"] + .18)
    return cues


def _cards(path, cues, frames, spoken):
    if len(cues) > 500:
        raise ValueError("Too many caption cues")
    enabled, cursor = [], 0
    with path.open("wb") as output:
        blank = bytes(CW * CH)
        for cue in cues:
            start, end = _number(cue["start"]), _number(cue["end"])
            first, stop = math.ceil(start*FPS), math.ceil(end*FPS)
            if first < cursor or stop > frames or end-start < max(.16 if spoken else .5, len(cue["text"])/24):
                raise ValueError("Give each caption a readable, non-overlapping hold inside the cut")
            output.write(blank * (first-cursor))
            output.write(_card(cue["text"]) * (stop-first))
            enabled.append(f"between(n,{first},{stop-1})")
            cursor = stop
    return "+".join(enabled)


def render(scene, target, plan):
    """Render to a fresh job staging path. Return a JSON timeline for footage.check."""
    shots = scene["shots"]
    mode, script = plan["mode"], plan.get("script", "")
    take, bed = scene.get("take"), scene.get("bed")
    spoken = mode in ("supplied", "narrated")
    if mode not in ("supplied", "narrated", "silent", "voice-free"):
        raise ValueError("Unknown sound mode")
    if spoken != (take is not None):
        raise ValueError("Provide the chosen take only for supplied or narrated sound")
    if mode == "silent" and bed is not None:
        raise ValueError("Remove the bed from a silent cut")
    if bed is not None and bed.get("speech_free") is not True:
        raise ValueError("Confirm the ambience is speech-free or remove it")
    if not 1 <= len(shots) <= 100:
        raise ValueError("Choose one to 100 shots")
    for shot in shots:
        if _number(shot["out"]) - _number(shot["in"]) < .125:
            raise ValueError("Choose at least three frames per source range")
        if "callback" in shot and (not isinstance(shot["callback"], str) or not shot["callback"].strip()):
            raise ValueError("Explain the repeated interval")
    seconds, warnings = footage.ranges(shots)
    if warnings:
        raise ValueError(" ".join(warnings))
    if seconds > 300:
        raise ValueError("Keep footage edits within five minutes")
    # Round edit points on one clock. Rounding every shot independently drifts.
    cuts = accumulate((s["out"] - s["in"] for s in shots), initial=0)
    counts = [b-a for a, b in pairwise(round(t * FPS) for t in cuts)]
    frames = sum(counts)
    duration = frames / FPS
    times, keeps = [], []
    if spoken:
        times, keeps = _performance(take, script, duration)
        cues = [] if plan.get("omit_captions") else _phrases(script, times, duration)
    else:
        cues = scene.get("captions", [dict(text=script, start=0, end=duration)] if script else [])
        if " ".join(c["text"] for c in cues).split() != script.split():
            raise ValueError("Screen copy differs from the approved script")

    args = ["ffmpeg", "-nostdin", "-v", "error", "-n"]
    graph = []
    target = Path(target).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        staged = {}

        def add(track):
            key = (track["source"], track.get("digest"))
            if key not in staged:
                staged[key] = stack.enter_context(footage.staged_input(*key))
            args.extend(staged[key])

        for i, (shot, count) in enumerate(zip(shots, counts)):
            crop = shot.get("crop", "cover")
            transition = shot.get("transition", "cut")
            if crop not in ("cover", "fit") or transition not in ("cut", "fade"):
                raise ValueError("Use cover or fit and a cut or fade")
            args.extend(["-ss", str(shot["in"]), "-t", str(shot["out"] - shot["in"])])
            add(shot)
            size = f"{WIDTH}:{HEIGHT}"
            framing = (f"increase,crop={size}" if crop == "cover" else
                       f"decrease,pad={size}:(ow-iw)/2:(oh-ih)/2")
            fade = ",fade=in:n=5" if transition == "fade" else ""
            graph.append(f"[{i}:V:0]scale={size}:force_original_aspect_ratio={framing},"
                         f"setsar=1,fps={FPS},format=yuv420p,tpad=stop_mode=clone:stop=2,"
                         f"trim=end_frame={count},setpts=PTS-STARTPTS{fade}[v{i}]")
        graph.append("".join(f"[v{i}]" for i in range(len(shots))) + f"concat=n={len(shots)}:v=1:a=0[pic]")
        index = len(shots)
        video = "[pic]"
        if cues:
            path = Path(stack.enter_context(TemporaryDirectory())) / "cards.gray"
            enabled = _cards(path, cues, frames, spoken)
            args.extend(["-f", "rawvideo", "-pixel_format", "gray", "-video_size", f"{CW}x{CH}",
                         "-framerate", str(FPS), "-i", str(path)])
            graph.append(f"[{index}:v]scale=iw*4:ih*4:flags=neighbor[words]")
            graph.append(f"[pic][words]overlay={X}:{Y}:enable='{enabled}'[captioned]")
            video = "[captioned]"
            index += 1
        audio = []
        if spoken:
            add(take)
            for j, (start, end) in enumerate(keeps):
                graph.append(f"[{index}:a:0]atrim=start={start}:end={end},asetpts=PTS-STARTPTS[k{j}]")
            graph.append("".join(f"[k{i}]" for i in range(len(keeps))) + f"concat=n={len(keeps)}:v=0:a=1[voice]")
            audio.append("[voice]")
            index += 1
        if bed is not None:
            gain = _number(bed.get("gain", .2))
            if not 0 < gain <= 1:
                raise ValueError("Use bed gain above zero and at most one")
            add(bed)
            graph.append(f"[{index}:a:0]volume={gain}[bed]")
            audio.append("[bed]")
        if audio:
            graph.append("".join(audio) + f"amix=inputs={len(audio)}:normalize=0,"
                         f"alimiter=limit=0.97:level=0:latency=1,apad,atrim=duration={duration}[mix]")
        args.extend(["-filter_complex", ";".join(graph), "-map", video])
        args.extend(["-map", "[mix]", "-c:a", "aac", "-b:a", "160k"] if audio else ["-an"])
        footage.run(*args, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", "-f", "mp4", target)
    return dict(export=str(target), shots=shots, seconds=duration, take=take, bed=bed,
                captions=cues, alignment=times, caption_style="studio-v1")
