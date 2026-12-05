"""Wordless 720 × 1280 animation. All times are seconds, intervals are [start, end).

A scene contains a #RRGGBB background, seconds, ordered beats and back-to-front
layers. Each beat has start, end, action and a list of layer IDs it requires.
Each layer has id, start, end, keys and shapes. Keys [time,x,y,scale,degrees]
move the layer's local origin, easing between keys and holding outside them.
A shape is a polygon (points), oval ([cx,cy,rx,ry]) or open path (points).
Use fill for solid shapes, stroke and width for paths. No external resources.
"""
import math
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

VERSION = 1
FPS = 24
W, H = 1440, 2560  # Draw at twice display resolution for smooth edges.


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _fields(item, fields):
    _require(isinstance(item, dict) and item.keys() == set(fields.split()),
             f"Expected exactly these scene fields: {fields}")


def _number(n, low, high):
    return type(n) in (int, float) and low <= n <= high


def _text(s):
    return isinstance(s, str) and 0 < len(s) <= 2048 and s.strip()


def _list(items, low, high):
    return isinstance(items, list) and low <= len(items) <= high


def _color(s):
    _require(isinstance(s, str) and re.fullmatch("#[0-9a-fA-F]{6}", s), "Expected #RRGGBB")
    return s


def validate(scene, plan=None):
    """Reject unsupported input before starting the encoder or opening a file."""
    _fields(scene, "seconds background beats layers")
    seconds, layers, beats = scene["seconds"], scene["layers"], scene["beats"]
    _require(_number(seconds, .125, 90), "Choose a runtime between 0.125 and 90 seconds")
    _require(_list(layers, 1, 128) and _list(beats, 1, 64), "Expected 1–128 layers and 1–64 beats")
    colors = {_color(scene["background"])}
    windows = {}
    vertices = work = spans = 0
    for layer in layers:
        _fields(layer, "id start end keys shapes")
        name, start, end = layer["id"], layer["start"], layer["end"]
        _require(_text(name) and name not in windows, "Each layer needs a unique id")
        _require(_number(start, 0, seconds) and _number(end, 0, seconds)
                 and math.ceil(start*FPS) < math.ceil(end*FPS), f"Invalid visible interval for {name}")
        windows[name] = (start, end)
        keys, shapes = layer["keys"], layer["shapes"]
        _require(_list(keys, 1, 128) and _list(shapes, 1, 128), "Use 1–128 keys and shapes per layer")
        previous = -1
        for key in keys:
            _require(_list(key, 5, 5) and _number(key[0], start, end) and key[0] > previous
                     and all(_number(x, -4096, 4096) for x in key[1:3])
                     and _number(key[3], .001, 8) and _number(key[4], -3600, 3600),
                     f"Invalid or unordered key for {name}")
            previous = key[0]
        frames = math.ceil(end*FPS) - math.ceil(start*FPS)
        max_scale = max(key[3] for key in keys)
        for shape in shapes:
            _require(isinstance(shape, dict), "Each shape must be an object")
            kind = "oval" if "oval" in shape else "polygon" if "polygon" in shape else "path"
            _fields(shape, "path stroke width" if kind == "path" else kind+" fill")
            colors.add(_color(shape["stroke" if kind == "path" else "fill"]))
            points = shape[kind]
            if kind == "oval":
                _require(_list(points, 4, 4) and all(_number(x, -2048, 2048) for x in points)
                         and min(points[2:]) > 0, "Invalid oval")
                cost = 48
                perimeter = math.tau * max(points[2:])
            else:
                _require(_list(points, 2 if kind == "path" else 3, 256) and
                         all(_list(p, 2, 2) and all(_number(x, -2048, 2048) for x in p) for p in points),
                         "Invalid path or polygon")
                if kind == "path":
                    _require(_number(shape["width"], .1, 160), "Invalid stroke width")
                cost = len(points) * (16 if kind == "path" else 1)
                perimeter = sum(math.dist(a, b) for a, b in zip(points, points[1:]+points[:1]))
                if kind == "path":
                    perimeter = 2*perimeter + 6*shape["width"]*len(points)
            # Bound both the compiled geometry and scanline work for long, jagged edges.
            vertices += cost
            work += cost*frames
            spans += 2*max_scale*perimeter*frames
            _require(vertices <= 100_000 and work <= 6_000_000 and spans <= 100_000_000
                     and len(colors) <= 256, "Reduce scene complexity or palette")
    cursor = 0
    for beat in beats:
        _fields(beat, "start end action requires")
        start, end, names = beat["start"], beat["end"], beat["requires"]
        _require(_text(beat["action"]) and _number(start, cursor, cursor)
                 and _number(end, 0, seconds) and math.ceil(start*FPS) < math.ceil(end*FPS),
                 "Give every beat an action and a contiguous visible interval")
        _require(_list(names, 1, len(layers)), "List the required layers for each beat")
        for name in names:
            _require(_text(name) and name in windows, f"Missing required layer {name}")
            a, b = windows[name]
            _require(math.ceil(max(a, start)*FPS) < math.ceil(min(b, end)*FPS),
                     f"Required layer {name} is inactive during its beat")
        cursor = end
    _require(cursor == seconds, "Beats must cover the entire runtime")
    if plan is not None:
        _require(plan.get("mode") == "silent" and plan.get("script") == ""
                 and plan.get("seconds") == seconds, "Expected a matching wordless silent draft and runtime")
        routes = plan.get("directions")
        _require(_list(routes, 1, 3) and isinstance(routes[0], dict), "Missing approved direction")
        route = routes[0]
        approved = route.get("beats")
        _require(_text(route.get("title")) and plan.get("draft_for") == route["title"]
                 and plan.get("chosen", route["title"]) == route["title"]
                 and _list(approved, len(beats), len(beats))
                 and all(isinstance(b, dict) and b.get("action") == beat["action"]
                         for b, beat in zip(approved, beats)),
                 "Scene actions must match the approved direction in order")


def _pose(keys, t):
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = (t-a[0]) / (b[0]-a[0])
            u = u*u*(3-2*u)
            return [x+(y-x)*u for x, y in zip(a[1:], b[1:])]
    return keys[-1][1:]


def _oval(cx, cy, rx, ry, count=48):
    return [(cx+rx*math.cos(math.tau*i/count), cy+ry*math.sin(math.tau*i/count))
            for i in range(count)]


def _polygons(shape):
    if "oval" in shape:
        yield _oval(*shape["oval"])
    elif "polygon" in shape:
        yield shape["polygon"]
    else:
        # A ribbon with round joins and caps.
        points, radius = shape["path"], shape["width"]/2
        for x, y in points:
            yield _oval(x, y, radius, radius, 12)
        for (x, y), (a, b) in zip(points, points[1:]):
            length = math.hypot(a-x, b-y)
            if length:
                u, v = (b-y)*radius/length, (x-a)*radius/length
                yield [(x+u, y+v), (a+u, b+v), (a-u, b-v), (x-u, y-v)]


def _fill(frame, points, ink):
    """Even-odd scan conversion, clipped before allocating or painting spans."""
    top = max(0, min(y for x, y in points))
    bottom = min(H, max(y for x, y in points))
    if bottom <= top:
        return
    rows = [[] for _ in range(bottom-top)]
    x, y = points[-1]
    for a, b in points:
        if y != b:
            step = (a-x)/(b-y)
            for row in range(max(top, min(y, b)), min(bottom, max(y, b))):
                rows[row-top].append(round(x+(row-y+.5)*step))
        x, y = a, b
    for row, cuts in enumerate(rows, top):
        cuts.sort()
        for i in range(0, len(cuts), 2):
            left, right = max(0, cuts[i]), min(W, cuts[i+1])
            if left < right:
                frame[row*W+left:row*W+right] = ink*(right-left)


def _frames(scene):
    palette = {scene["background"]: 0}
    layers = []
    for layer in scene["layers"]:
        polys = []
        for shape in layer["shapes"]:
            color = shape.get("fill") or shape["stroke"]
            ink = bytes([palette.setdefault(color, len(palette))])
            polys.extend((poly, ink) for poly in _polygons(shape))
        layers.append((layer, polys))
    # FFmpeg's pal8 raw frames end in a 256-entry BGRA palette.
    base = bytearray(W*H)
    for color in palette:
        base.extend(bytes.fromhex(color[1:])[::-1]+b"\xff")
    base.extend(bytes(4*(256-len(palette))))
    for index in range(math.ceil(scene["seconds"]*FPS)):
        t = index/FPS
        frame = base.copy()
        for layer, polys in layers:
            if layer["start"] <= t < layer["end"]:
                x, y, scale, deg = _pose(layer["keys"], t)
                c, s = scale*math.cos(math.radians(deg)), scale*math.sin(math.radians(deg))
                for poly, ink in polys:
                    _fill(frame, [(round(2*(x+c*u-s*v)), round(2*(y+s*u+c*v))) for u, v in poly], ink)
        yield frame


def render(scene, target):
    """Encode to a new MP4. Caller owns approval, staged promotion and review."""
    validate(scene)
    target = Path(target).absolute()
    if target.exists():
        raise FileExistsError(target)
    if not shutil.which("ffmpeg"):
        raise ValueError("Install FFmpeg with libx264 to render a silent movie")
    target.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-nostdin", "-n", "-v", "error", "-f", "rawvideo", "-pix_fmt", "pal8",
            "-s", f"{W}x{H}", "-framerate", str(FPS), "-i", "pipe:0", "-an",
            "-vf", "scale=720:1280:flags=area,format=yuv420p", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "16", "-movflags", "+faststart", "-f", "mp4", target]
    with tempfile.TemporaryFile() as log, subprocess.Popen(args, stdin=subprocess.PIPE, stderr=log) as proc:
        interrupted = False
        try:
            with proc.stdin:
                for frame in _frames(scene):
                    proc.stdin.write(frame)
        except BrokenPipeError:
            interrupted = True
        if proc.wait() or interrupted:
            log.seek(0)
            raise ValueError("FFmpeg could not encode the scene: "+log.read(1000).decode(errors="replace"))
    return target


def demo_plan(revised=False):
    """An authored fixture for installation checks, never a brief generator."""
    title = "A little rain"
    actions = [
        "A blue cloud drifts above a golden seed and a smiling clay pot.",
        "The seed tips over and bounces into the soil.",
        "The cloud showers the pot. A green shoot pushes up between the drops.",
        ("Two pink flowers open side by side. Hold on the pair." if revised else
         "One big golden sunflower opens under the cloud. Hold on its smile.")]
    beats = [dict(label=f"{i*2}–{i*2+2} s · Planned shot", action=a) for i, a in enumerate(actions)]
    route = dict(title=title, arc="Three sketches grow a garden", opening=actions[0],
                 treatment="Wordless animated ink doodles", emotion="Anticipation, then delight",
                 edit="Keep the page still. Follow the seed down, then the stem up.",
                 why="The seed needs both the pot and the cloud for the last drawing to appear.",
                 ending=actions[-1], traits=dict(primary="doodles", pace="playful", audio="silent"),
                 scores=dict(story=4, visual=4, feasibility=4, emotion=3, freshness=3), beats=beats)
    return dict(brief="Three doodles become one story. No sound, no footage.",
                takeaway="A cloud, a seed and a pot grow a garden together.",
                audience="People who draw in notebook margins", tags=["doodles", "silent", "garden"],
                mode="silent", seconds=8, draft_for=title, script="", directions=[route])


def demo_scene(revised=False):
    """Construct the fixture entirely in the public scene vocabulary."""
    ink, page, blue, sky = "#212E42", "#FFF6DF", "#79BCED", "#AFDFFA"
    leaf, lime, clay, peach, sun = "#247961", "#79BF6B", "#E76743", "#FF9360", "#FFBA26"
    layers = []

    def oval(color, x, y, rx, ry):
        return dict(oval=[x, y, rx, ry], fill=color)

    def poly(color, *points):
        return dict(polygon=list(map(list, points)), fill=color)

    def line(color, width, *points):
        return dict(path=list(map(list, points)), stroke=color, width=width)

    def add(name, shapes, *keys, start=0, end=8):
        layers.append(dict(id=name, shapes=shapes, keys=list(keys), start=start, end=end))

    def smile(y, gap, cheek):
        return [oval(ink, x, y, 7, 11) for x in (-gap, gap)] + [
            oval(cheek, x, y+13, 13, 7) for x in (-gap-14, gap+14)] + [
            line(ink, 5, (-14, y+6), (-9, y+13), (0, y+16), (9, y+13), (14, y+6))]

    def burst(color, r):
        return poly(color, (0, -r), (r*.22, -r*.22), (r*.78, 0), (r*.22, r*.22),
                    (0, r), (-r*.22, r*.22), (-r*.78, 0), (-r*.22, -r*.22))

    add("paper", [oval("#EBDDBE", 362, 1071, 210, 29),
                  oval("#D6BE99", 366, 1069, 139, 15)], [0, 0, 0, 1, 0])
    for i, (x, y, size) in enumerate([(124, 176, 22), (602, 389, 26), (111, 718, 20),
                                       (575, 985, 20), (510, 137, 10), (154, 449, 10)]):
        add(f"glint{i}", [burst([sun, clay, blue][i%3], size)],
            [0, x, y, 1, -9], [2+i*.3, x, y, .52, 6], [6.8, x, y, 1, -9])

    puffs = [(-125, 23, 71, 65), (-57, -18, 78, 81), (35, -31, 87, 85), (118, 10, 76, 72)]
    cloud = [oval(color, x, y, rx+d, ry+d) for color, d in [(ink, 7), (blue, 0)]
             for x, y, rx, ry in puffs + [(0, 39, 155, 55)]]
    cloud += [line(sky, 12, (-109, -37), (-95, -56), (-77, -67), (-62, -70)),
              oval(sky, -124, -17, 7, 8)] + smile(24, 55, "#F69683")
    add("cloud", cloud, [0, 320, 294, 1, -4], [2.4, 393, 273, 1, 3],
        [3.8, 360, 286, 1, 0], [4.1, 360, 308, .95, 0], [4.5, 360, 278, 1, 0],
        [5.8, 360, 291, 1, 0], [6.85, 367, 234, .87, 3])

    add("soil", [oval(ink, 0, 0, 155, 38), oval("#724437", 0, 0, 148, 31),
                 oval("#A16844", -73, -9, 17, 5), oval("#A16844", 60, -6, 12, 6)],
        [0, 360, 868, 1, 0])
    add("seed", [oval(ink, 0, 0, 57, 79), oval(sun, 0, 0, 50, 72),
                 line("#FFE998", 9, (-32, -17), (-29, -32), (-20, -45), (-10, -51)),
                 line(ink, 6, (19, -64), (12, -29), (17, 19), (12, 48), (1, 70))],
        [0, 353, 607, 1, 32], [1, 353, 568, 1, 21], [2, 353, 607, 1, 32],
        [2.42, 355, 545, 1, -12], [3, 360, 827, .82, 112],
        [3.33, 360, 728, .77, 149], [3.82, 360, 916, .65, 191], end=3.82)
    for i in range(15):
        x = 244 + (i*83 % 235)
        start = 4 + i*.085
        add(f"drop{i}", [oval("#359BD7", 0, 0, 8, 23)],
            [start, x, 397, .22, 0], [start+.13, x, 459, 1, 0],
            [start+.6, x, 865, .75, 0], start=start, end=start+.6)

    stem = [line(leaf, 15, (0, 0), (-7, -60), (4, -150), (0, -240)),
            poly(leaf, (0, -60), (-71, -75), (-109, -105), (-130, -160), (-71, -152), (-26, -122)),
            poly(lime, (0, -94), (35, -159), (84, -181), (125, -180), (95, -119), (61, -98)),
            line(lime, 5, (-88, -125), (-26, -87)), line(leaf, 5, (22, -111), (88, -156))]
    add("shoot", stem, [5.32, 360, 876, .02, 0], [5.76, 360, 876, .53, -6],
        [6, 360, 876, .49, 0], [6.59, 360, 876, 1.14, 0], start=5.32)

    if revised:
        add("fork", [line(leaf, 17, (-133, -60), (-77, -52), (0, 0), (77, -52), (133, -60))],
            [6, 360, 754, .02, 0], [6.59, 360, 622, 1, 0], start=6)
    for i, x in enumerate([227, 493] if revised else [360]):
        petals = []
        for j in range(12):
            a = math.tau*j/12
            points = [(round(100*math.cos(a)+79*math.cos(t)*math.cos(a)-43*math.sin(t)*math.sin(a)),
                       round(100*math.sin(a)+79*math.cos(t)*math.sin(a)+43*math.sin(t)*math.cos(a)))
                      for t in [math.tau*k/32 for k in range(32)]]
            colors = ("#FF7090", "#EC4469") if revised else ("#FFCB35", "#F9A726")
            petals.append(poly(colors[j%2], *points))
        petals += [oval(ink, 0, 0, 86, 86), oval("#FFE18A", 0, 0, 79, 79)] + smile(-5, 37, "#F6905C")
        y, size = (553, .74) if revised else (572, 1.08)
        add(f"flower{i}", petals, [6, 360, 754, .01, -55], [6.6, x, y, size*.78, -15],
            [6.92+i*.18, x, y, size*1.1, 6], [7.26+i*.18, x, y, size, 0], start=6)

    pot = [poly(ink, (-145, 10), (145, 10), (111, 185), (89, 204), (-93, 204), (-111, 186)),
           poly(clay, (-136, 15), (136, 15), (104, 181), (86, 197), (-90, 197), (-104, 183)),
           poly("#C44835", (-137, 30), (137, 30), (122, 84), (-124, 71)),
           poly(ink, (-155, 0), (-92, 19), (0, 24), (92, 19), (155, 0),
                (150, 57), (89, 68), (0, 71), (-90, 68), (-150, 57)),
           poly(peach, (-148, 9), (-92, 25), (0, 31), (92, 25), (148, 9),
                (143, 51), (87, 61), (0, 64), (-89, 61), (-143, 51)),
           line("#FFD39C", 6, (-121, 34), (-88, 40), (-71, 41))] + smile(122, 48, "#FFA478")
    add("pot", pot, [0, 360, 868, 1, 0])
    required = [["paper", "cloud", "seed", "pot"], ["seed", "soil", "pot"],
                ["cloud", "pot", "shoot"] + [f"drop{i}" for i in range(15)],
                ["shoot", "pot", "flower0"] + (["flower1", "fork"] if revised else [])]
    actions = demo_plan(revised)["directions"][0]["beats"]
    beats = [dict(start=i*2, end=i*2+2, action=b["action"], requires=required[i])
             for i, b in enumerate(actions)]
    return dict(seconds=8, background=page, beats=beats, layers=layers)
