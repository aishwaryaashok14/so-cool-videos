"""Compile a saved creative specification offline. This module never submits a request."""
import argparse
import json
import math
import os
from pathlib import Path
from copy import deepcopy

from creative_spec import check, digest, CUES, FPS, TRAITS, require

MODELS = {"runway":"gen4.5", "veo":"veo-3.1-generate-001", "generic":"manual",
          "footage":"local compositor", "vector":"local drawing"}
GENERATORS = ("runway","veo","generic")
VERSION = "shot-requests/1"


def prompt(spec, shot):
    visual = spec["visual"]
    duration = (shot["end"]-shot["start"])/FPS
    cues = [k.replace("_"," ")+": "+shot["cues"][k] for k in CUES if k!="text" and k in shot["cues"]]
    look = [k+": "+visual["traits"][k] for k in TRAITS if k in visual["traits"] and
            k in ("palette","composition","pace","rhythm","viewpoint")]
    lines = [visual["treatment"], "Feeling: "+spec["story"]["emotion"], *look,
             f"One continuous vertical shot. Complete this action in {duration:.3f} seconds.",
             shot["action"], *cues, *visual["must"]]
    if visual["avoid"]:
        lines.append("Exclude: "+", ".join(visual["avoid"]))
    lines.append("Picture only. Leave captions, dialogue, music and titles to the editor.")
    return "\n".join(lines)


def request(target, words, frames):
    seconds = frames/FPS
    if target=="runway":
        require(seconds<=10, "Runway needs a shot no longer than 10 seconds")
        require(len(words.encode("utf-16-le"))//2<=1000, "Runway prompt exceeds 1000 characters")
        duration = max(2,math.ceil(seconds))
        body = dict(model=MODELS[target],promptText=words,ratio="720:1280",duration=duration)
        return duration, dict(method="POST",endpoint="https://api.dev.runwayml.com/v1/text_to_video",
                              headers={"X-Runway-Version":"2024-11-06"},body=body)
    if target=="veo":
        require(seconds<=8, "Veo needs a shot no longer than 8 seconds")
        duration = next(n for n in (4,6,8) if seconds<=n)
        params = dict(aspectRatio="9:16",durationSeconds=duration,generateAudio=False,sampleCount=1)
        return duration, dict(method="POST",model=MODELS[target],operation="predictLongRunning",
                              body=dict(instances=[dict(prompt=words)],parameters=params))
    return seconds,dict(prompt=words,seconds=seconds,aspect="9:16")


def packet(spec, target):
    check(spec)
    require(target in MODELS, "Unknown adapter")
    sound = spec["sound"]
    if target=="vector":
        require(sound["mode"]=="silent" and not sound["script"] and not sound["screen_copy"] and
                not any(s["cues"].get("text") or s["source"] for s in spec["shots"]) and
                spec["timing"]["frames"] <= 90*FPS and len(spec["shots"])<=64,
                "Drawing requires a wordless silent storyboard without clips, up to 90 seconds and 64 beats")
    shots = []
    extra = 0
    for s in spec["shots"]:
        frames = s["end"]-s["start"]
        row = dict(shot=s["id"],start=s["start"],end=s["end"],use_frames=frames)
        if s["source"]:
            row.update(operation="retain source",source=s["source"])
        elif target in GENERATORS:
            require(spec["visual"]["generation"]=="allowed","Generation forbidden by the visual policy")
            length,body = request(target,prompt(spec,s),frames)
            trim = round(length*FPS)-frames
            extra += trim
            row.update(operation="generate",request=body,trim_tail_frames=trim)
        else:
            row.update(operation="draw" if target=="vector" else "select clip",action=s["action"],
                       cues={k:v for k,v in s["cues"].items() if k!="text"})
        shots.append(row)
    count = sum(row["operation"]=="generate" for row in shots)
    require(target not in GENERATORS or count, "All shots retain existing footage. Use footage.")
    edit = dict(timing=spec["timing"],sound=sound,constraints=spec["constraints"],
                overlays=[dict(shot=s["id"],text=s["cues"]["text"]) for s in spec["shots"] if "text" in s["cues"]],
                direction=spec["visual"]["edit"],drop_source_audio=True)
    body = dict(format=VERSION,spec=spec["id"],target=target,model=MODELS[target],shots=shots,
                requests=count,extra_frames=extra,local_edit=edit)
    return deepcopy(dict(body,packet=digest(body)))


def options(spec):
    """Compare only compatible routes. Do not trade creator constraints for a shorter render."""
    check(spec)
    rows = []
    for name in MODELS:
        try:
            p = packet(spec,name)
            row = dict(target=name,model=MODELS[name],eligible=True,extra_frames=p["extra_frames"],
                       requests=p["requests"])
        except ValueError as exc:
            row = dict(target=name,model=MODELS[name],eligible=False,reason=str(exc))
        rows.append(row)
    candidates = [r for r in rows if r["eligible"] and r["target"] in ("runway","veo")]
    if candidates:
        choice = min(candidates,key=lambda r:(r["extra_frames"],r["target"]))["target"]
        why = "Least unused generation time among compatible named models. Ties use alphabetical order."
    elif any(r["eligible"] and r["target"]=="generic" for r in rows):
        choice,why = "generic","Use manual shot instructions. Neither named adapter fits every shot."
    else:
        choice,why = "footage","Keep the selected material or supply permitted clips. No generation."
    return dict(spec=spec["id"],suggested=choice,reason=why,options=rows)


def adapt(spec,target):
    if target=="auto":
        target = options(spec)["suggested"]
    return packet(spec,target)


def save(value, path=None):
    if path:
        dest = Path(path)
        require(dest.suffix.lower()==".json","Choose a new JSON file")
        payload = json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n"
        with os.fdopen(os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w",encoding="utf-8") as f:
            f.write(payload)
        return dict(saved=str(dest.resolve()))
    return value


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec",type=Path)
    parser.add_argument("target",choices=[*MODELS,"auto","options"])
    parser.add_argument("--out")
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        value = options(spec) if args.target=="options" else adapt(spec,args.target)
        print(json.dumps(save(value,args.out),indent=2,ensure_ascii=False,allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        parser.error(str(exc))
