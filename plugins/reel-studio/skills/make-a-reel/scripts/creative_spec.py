"""Versioned editorial contract. No provider, project database or file access required."""
from copy import deepcopy
from hashlib import sha256
import json
import math
import re

FORMAT = "creative-spec/1"
FPS = 24
TRAITS = ("structure", "viewpoint", "payoff", "composition", "palette", "typography",
          "pace", "rhythm", "transition", "primary")
CUES = ("camera", "composition", "movement", "continuity", "lighting", "end_frame", "text")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    # Browser downloads serialize 2.0 as 2. Keep identity stable across this round trip.
    if type(value) is float and value.is_integer():
        return int(value)
    if isinstance(value,dict):
        return {k:canonical(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [canonical(v) for v in value]
    return value


def digest(value):
    return sha256(json.dumps(canonical(value), sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode()).hexdigest()


def text(value):
    return isinstance(value, str) and bool(value.strip())


def number(value):
    return type(value) in (float, int) and math.isfinite(value)


def keys(obj, required, optional=""):
    want = set(required.split())
    require(isinstance(obj, dict) and want <= obj.keys() <= want | set(optional.split()),
            "Check fields for " + required)


def strings(values):
    return isinstance(values, list) and all(map(text, values))


def check_policy(policy):
    keys(policy,"","must avoid generation")
    require(strings(policy.get("must",[])) and strings(policy.get("avoid",[])) and
            policy.get("generation","allowed") in ("allowed","forbidden"),"Check visual requirements")


def check(spec):
    keys(spec, "format id story visual sound timing shots constraints")
    require(spec["format"] == FORMAT, "Unsupported creative specification version")
    require(spec["id"] == digest({k:v for k,v in spec.items() if k!="id"}), "Creative specification changed")
    story, visual, sound, timing = (spec[k] for k in ("story", "visual", "sound", "timing"))
    keys(story, "title audience takeaway opening arc ending emotion intent intent_source")
    require(all(text(v) for k,v in story.items() if k not in ("intent", "intent_source")),
            "Complete the narrative and audience")
    require((story["intent"] is None and story["intent_source"]=="unknown") or
            (text(story["intent"]) and story["intent_source"] in ("creator","inferred")), "Check intent source")
    require(strings(spec["constraints"]), "Use a list of constraints")
    keys(visual, "treatment edit traits must avoid generation")
    keys(visual["traits"], "", " ".join(TRAITS))
    require(text(visual["treatment"]) and text(visual["edit"]) and
            all(map(text,visual["traits"].values())) and strings(visual["must"]) and
            strings(visual["avoid"]) and visual["generation"] in ("allowed","forbidden"), "Check visual requirements")
    keys(sound, "mode script omit_captions screen_copy lock")
    require(sound["mode"] in ("narrated","supplied","voice-free","silent") and
            isinstance(sound["script"],str) and type(sound["omit_captions"]) is bool and
            (sound["screen_copy"] is None or isinstance(sound["screen_copy"],str) or strings(sound["screen_copy"])) and
            isinstance(sound["lock"],str) and re.fullmatch("[0-9a-f]{64}",sound["lock"]), "Check sound and copy requirements")
    if sound["mode"] in ("supplied","narrated"):
        require(text(sound["script"]), "Missing exact approved narration")
    keys(timing, "aspect fps frames basis")
    require(timing["aspect"]=="9:16" and type(timing["fps"]) is int and timing["fps"]==FPS and
            type(timing["frames"]) is int and 0 < timing["frames"] <= 300*FPS and
            timing["basis"] in ("planned","even estimate"), "Check vertical timeline")
    shots = spec["shots"]
    require(isinstance(shots,list) and 1<=len(shots)<=100, "Specify 1 to 100 shots")
    cursor = 0
    for i,shot in enumerate(shots,1):
        keys(shot, "id start end action cues source")
        require(shot["id"]==f"s{i:03}" and text(shot["action"]), "Missing or reordered shot")
        keys(shot["cues"], "", " ".join(CUES))
        require(all(map(text,shot["cues"].values())), "Supply text for each visual cue")
        require(type(shot["start"]) is int and type(shot["end"]) is int and
                shot["start"]==cursor and shot["end"]-cursor>=3, "Use contiguous shots of at least three frames")
        cursor = shot["end"]
        src = shot["source"]
        if src is not None:
            keys(src, "digest at")
            require(isinstance(src["digest"],str) and re.fullmatch("[0-9a-f]{64}",src["digest"])
                    and number(src["at"]) and src["at"]>=0, "Check pinned source")
    require(cursor==timing["frames"], "Shots must cover the full runtime")
    return spec


def compile_plan(plan, constraints=()):
    """Project only the selected story. Never copy private paths, notes, ranking or voice IDs."""
    route = plan["directions"][0]
    require(plan.get("draft_for")==route["title"] and isinstance(plan.get("script"),str),
            "Attach the exact draft before creating a specification")
    runtime = plan.get("runtime",{})
    story = {k:route[k] for k in ("title","opening","arc","ending","emotion")}
    story.update(audience=plan["audience"],takeaway=plan["takeaway"],intent=runtime.get("intent"),
                 intent_source=runtime.get("intent_source","unknown"))
    policy = plan.get("visual_policy",{})
    check_policy(policy)
    traits = {k:v for k,v in route.get("traits",{}).items() if k in TRAITS and text(v)}
    visual = dict(treatment=route["treatment"],edit=route["edit"],traits=traits,
                  must=policy.get("must",[]),avoid=policy.get("avoid",[]),
                  generation=policy.get("generation","allowed"))
    sound = dict(mode=plan["mode"],script=plan["script"],omit_captions=plan.get("omit_captions",False),
                 screen_copy=plan.get("screen_copy"),lock=digest(plan.get("locks",{})))
    beats, seconds = route["beats"], plan["seconds"]
    require(number(seconds) and 0<seconds<=300 and beats, "Set a runtime up to five minutes")
    total = round(seconds*FPS)
    timed = any("start" in b or "end" in b for b in beats)
    shots = []
    for i,b in enumerate(beats):
        if timed:
            require(number(b.get("start")) and number(b.get("end")), "Time every shot or leave all untimed")
            start,end = round(b["start"]*FPS),round(b["end"]*FPS)
        else:
            start,end = round(total*i/len(beats)),round(total*(i+1)/len(beats))
        source = None
        if b.get("material") or b.get("clip"):
            source = dict(digest=b.get("clip_digest"), at=b.get("at",0))
        cues = {k:b[k] for k in CUES if b.get(k) is not None and b[k]!=""}
        shots.append(dict(id=f"s{i+1:03}",start=start,end=end,action=b["action"],cues=cues,source=source))
    require(isinstance(constraints,(list,tuple)), "Use a list of current instructions")
    rules = list(constraints)
    if runtime.get("constraints") and runtime["constraints"] not in rules:
        rules.append(runtime["constraints"])
    timing = dict(aspect="9:16",fps=FPS,frames=total,basis="planned" if timed else "even estimate")
    result = dict(format=FORMAT,story=story,visual=visual,sound=sound,timing=timing,
                  shots=shots,constraints=rules)
    return deepcopy(check(dict(result,id=digest(result))))
