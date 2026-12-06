"""Small, local measurements from a permitted selection or verified export."""
from collections import Counter
from statistics import median

import footage

WIDTH, HEIGHT = 48, 48
STRIDE = WIDTH * HEIGHT * 3


def analyse(path, digest, *, interval=None, crop=None):
    """Decode only a selected rectangle and interval. Never retain sampled frames."""
    with footage.staged_input(path, digest) as args:
        window = []
        filters = []
        if interval:
            start, end = interval
            window = ["-ss", str(start), "-t", str(end-start)]
            # At most twelve frames, equally spaced across this selection.
            filters.append(f"fps={12/(end-start):.9f}:round=up")
        if crop:
            x,y,w,h = crop
            filters.insert(0, f"crop={w}:{h}:{x}:{y}:exact=1")
        filters.extend([f"scale={WIDTH}:{HEIGHT}:flags=area", "format=rgb24"])
        raw = footage.run("ffmpeg","-nostdin","-v","error",*window,*args,
                          "-map","0:V:0","-an","-sn","-vf",",".join(filters),
                          "-frames:v","12" if interval else "1","-f","rawvideo","-")
    if not raw or len(raw) % STRIDE:
        raise ValueError("No complete frame in this selection")
    colours, edges, motion, brightness = Counter(), [0,0,0], [], []
    last = None
    for offset in range(0,len(raw),STRIDE):
        frame = raw[offset:offset+STRIDE]
        rgb = list(zip(frame[::3],frame[1::3],frame[2::3]))
        colours.update((r//32,g//32,b//32) for r,g,b in rgb)
        gray = [(54*r+183*g+19*b)//256 for r,g,b in rgb]
        brightness.append(sum(gray)/len(gray))
        if last is not None:
            motion.append(sum(abs(a-b) for a,b in zip(gray,last))/len(gray))
        last = gray
        for i,pixel in enumerate(gray):
            x=i%WIDTH
            dx=abs(pixel-gray[i-1]) if x else 0
            dy=abs(pixel-gray[i-WIDTH]) if i>=WIDTH else 0
            edges[3*x//WIDTH] += dx+dy
    n=sum(colours.values())
    palette=[dict(hex="#"+"".join(f"{c*32+16:02x}" for c in key),share=round(count/n,3))
             for key,count in colours.most_common(5)]
    return dict(frames=len(brightness), palette=palette,
                light=round(100*sum(brightness)/len(brightness)/255,1),
                change=round(100*sum(motion)/len(motion)/255,1) if motion else None,
                detail=[round(100*v/sum(edges),1) for v in edges] if sum(edges) else None)


def selection(record):
    anchor=record["anchor"]
    return analyse(record["path"],record["digest"],interval=anchor.get("interval"),crop=anchor["crop"])


def cut(job):
    """Use only the checked output and the timeline that produced that exact file."""
    timeline=job["timeline"]
    spans=[b["end"]-b["start"] for b in timeline.get("beats",[])]
    shots=[b["out"]-b["in"] for b in timeline.get("shots",[])]
    stats=analyse(job["export"],job["digest"],interval=[0,job["seconds"]])
    return dict(stats, median_seconds=round(median(shots or spans),2) if shots or spans else None,
                timing="shot" if shots else "beat", captions=len(timeline.get("captions",[])))
