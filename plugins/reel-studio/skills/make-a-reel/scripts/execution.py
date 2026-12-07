"""Bind portable shot packets to local assets and compare reviewed cuts from the same spec."""
from collections import defaultdict
from copy import deepcopy
import math

import adapters
import materials
from creative_spec import compile_plan, FPS, keys, number, require, text


def current(s,reel):
    plan = s.approved(reel)
    brief = s.latest(reel,"brief")
    spec = compile_plan(plan,brief["data"].get("constraints",[]) if brief else [])
    if any(shot["source"] for shot in spec["shots"]):
        records = materials.current(e["data"] for e in s.events(reel) if e["kind"]=="material")
        by_id = {r["id"]:r for r in records}
        for shot,beat in zip(spec["shots"],plan["directions"][0]["beats"]):
            if shot["source"]:
                r = by_id.get(beat.get("material"))
                require(r and r.get("digest")==shot["source"]["digest"], "Pinned material is missing or changed")
                materials.validate(r,"produce")
                require(r["kind"] in materials.CLIPS and r["anchor"]["crop"]==beat.get("crop") and
                        r["anchor"]["interval"][0]<=shot["source"]["at"]<r["anchor"]["interval"][1],
                        "Pinned material selection changed")
    return spec


def project(s,reel,target):
    spec = current(s,reel)
    if target=="spec":
        return spec
    if target=="options":
        return adapters.options(spec)
    return adapters.adapt(spec,target)


def conform(s,reel,plan,source):
    """Compile declarative returns into the existing renderer. Permissions are checked again by jobs.bind."""
    declared = source["execution"]
    keys(declared,"target packet","model")
    spec = current(s,reel)
    packet = adapters.packet(spec,declared["target"])
    require(declared["packet"]==packet["packet"],"Stale shot packet. Recompile the current approval.")
    target = packet["target"]
    model = packet["model"]
    if target=="generic":
        model = declared.get("model")
        require(text(model) and len(model)<=100,"Identify the model and version used for the manual return")
    else:
        require("model" not in declared,"The adapter fixes the model version")
    provenance = dict(spec=spec["id"],packet=packet["packet"],target=target,model=model,
                      frames=spec["timing"]["frames"],shots=len(spec["shots"]),
                      origin="declared" if target in adapters.GENERATORS else "local")
    if target=="vector":
        scene = deepcopy(source)
        del scene["execution"]
        require(len(scene["beats"])==len(spec["shots"]) and all(
                (math.ceil(b["start"]*FPS),math.ceil(b["end"]*FPS))==(q["start"],q["end"])
                for b,q in zip(scene["beats"],spec["shots"])), "Drawing differs from the shot clock")
        return scene,provenance
    keys(source,"execution clips","take remove bed captions")
    require(isinstance(source["clips"],list) and len(source["clips"])==len(spec["shots"]),
            "Supply one returned clip per shot")
    scene = {k:deepcopy(source[k]) for k in ("take","bed","remove","captions") if k in source}
    scene["shots"] = []
    overlays = []
    for clip,shot,beat in zip(source["clips"],spec["shots"],plan["directions"][0]["beats"]):
        keys(clip,"shot material digest","in crop transition callback")
        require(clip["shot"]==shot["id"] and text(clip["material"]) and text(clip["digest"]),
                "Match returned shot IDs and material digests in storyboard order")
        start = clip.get("in",0)
        require(number(start) and start>=0,"Invalid clip start")
        end = start+(shot["end"]-shot["start"])/FPS
        if shot["source"]:
            pin = shot["source"]
            require(beat["material"]==clip["material"] and clip["digest"]==pin["digest"] and
                    start<=pin["at"]<end, "Keep the pinned material and selected frame")
        scene["shots"].append({**{k:v for k,v in clip.items() if k!="shot"},"in":start,"out":end})
        if "text" in shot["cues"]:
            overlays.append(dict(text=shot["cues"]["text"],start=shot["start"]/FPS,end=shot["end"]/FPS))
    sound = spec["sound"]
    if sound["screen_copy"] or overlays:
        require(sound["mode"] in ("silent","voice-free"),
                "This compositor cannot add separate overlays to spoken captions")
        copy = sound["screen_copy"]
        if isinstance(copy,list):
            copy = " ".join(copy)
        require(not copy or copy.split()==sound["script"].split(),
                "Separate screen copy needs a dedicated compositor")
        if overlays:
            require("captions" not in scene or scene["captions"]==overlays,"Keep the specified caption timing")
            scene["captions"] = overlays
    return scene,provenance


def ratings(data):
    values = data.get("fidelity",{})
    keys(values,"","story look pacing")
    require(all(type(v) is int and 1<=v<=5 for v in values.values()),"Rate fidelity from 1 to 5 or skip it")
    return values


def groups(events):
    """Historical finish receipts only. Count exact duplicates once, preserve missing judgments."""
    by_spec = defaultdict(list)
    for event in events:
        if event["kind"]!="finish":
            continue
        row = event["data"]
        info = row.get("execution")
        if not info:
            continue
        rows = by_spec[info["spec"]]
        existing = next((r for r in rows if r["digest"]==row["digest"]),None)
        if existing:
            existing["duplicates"].append(event["id"])
            continue
        visual = row.get("visual") or {}
        rows.append(dict(cut=event["id"],digest=row["digest"],model=info["model"],target=info["target"],
                         origin=info["origin"],packet=info["packet"],seconds=row["seconds"],
                         expected=info["frames"]/FPS,shots=info["shots"],duplicates=[],
                         fidelity=row.get("fidelity",{}),change=visual.get("change"),
                         light=visual.get("light"),median_seconds=visual.get("median_seconds")))
    return [dict(spec=key,cuts=rows,distinct_models=len({(c["target"],c["model"]) for c in rows}))
            for key,rows in by_spec.items()]


def bundle(s,reel):
    spec = current(s,reel)
    options = adapters.options(spec)
    packets = {r["target"]:adapters.packet(spec,r["target"]) for r in options["options"] if r["eligible"]}
    return dict(spec=spec,options=options,packets=packets,mode=s.mode,
                results=[g for g in groups(s.events(reel)) if g["spec"]==spec["id"]])
