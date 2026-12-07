"""Rehearse a single approved storyboard through two local paths. No provider calls."""
import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import adapters
import director
import execution
import footage
import render
import session


def seed(s):
    if s.mode!="rehearsal" or list(s.events()):
        raise ValueError("Use an empty rehearsal")
    reel="little-rain"
    def act(action,**kw):
        return director.act(s,reel,dict(action=action,**kw),session.version(s,reel),origin="fixture")
    plan=render.demo_plan()
    plan["brief"]="Draw a seed growing into a sunflower, without sound."
    plan["visual_policy"]=dict(must=["Keep the pot in the lower centre and the cloud above it."],
                               avoid=["photographic textures","lettering"])
    route=plan["directions"][0]
    route["traits"].update(palette="blue, clay and golden yellow",composition="fixed overhead view")
    for i,b in enumerate(route["beats"]):
        b.update(start=i*2,end=i*2+2,camera="Locked overhead view",
                 continuity="Same smiling terracotta pot, blue cloud, pale paper and black ink outlines.")
    act("start",brief=plan["brief"],constraints=["No audio stream."])
    act("freeze",plan=plan)
    draft=act("draft",plan=plan)
    act("approve",revision=draft["revision"],instruction="Synthetic test only")
    for target in ("vector","footage"):
        packet=execution.project(s,reel,target)
        if target=="vector":
            scene=render.demo_scene()
        else:
            act("material",spec=dict(id="drawing",kind="clip",permission="produce",path=job["export"]))
            scene=dict(clips=[dict(shot=q["shot"],material="drawing",digest=job["digest"],
                                   **{"in":q["start"]/24}) for q in packet["shots"]])
        scene["execution"]=dict(target=target,packet=packet["packet"])
        job=act("render",scene=scene)["review"]
        act("finish",digest=job["digest"],lesson="Synthetic assembly test.",
            review=dict(muted="Simulated review. No human judgment."))
        if target=="vector":
            frames=[footage.frame(job["export"],n,job["digest"]) for n in (1.25,3.45,5.75,7.75)]
    return dict(execution.bundle(s,reel),frames=frames)


def demo(dest):
    dest=Path(dest)
    dest.mkdir(parents=True,exist_ok=False)
    with TemporaryDirectory() as root:
        s=session.open_studio(root,"synthetic","handoff","rehearsal")
        try:
            data=seed(s)
            template=Path(__file__).with_name("handoff.html").read_text(encoding="utf-8")
            payload=json.dumps(data,ensure_ascii=False,allow_nan=False).replace("<","\\u003c")
            html=template.replace("@NONCE@","offline").replace("@DATA@",payload)
            (dest/"One-Story.html").write_text(html,encoding="utf-8")
            adapters.save(data["spec"],dest/"creative-spec.json")
            for target,packet in data["packets"].items():
                adapters.save(packet,dest/(target+".json"))
            for event in s.events("little-rain"):
                if event["kind"]=="finish":
                    cut=event["data"]
                    file=dest/(cut["execution"]["target"]+".mp4")
                    shutil.copyfile(cut["export"],file)
                    if footage.digest_file(file)!=cut["digest"]:
                        raise ValueError("Copy differs from reviewed version")
            return dict(example=str(dest/"One-Story.html"),spec=data["spec"]["id"],results=data["results"])
        finally:
            s.db.close()
            shutil.rmtree(s.root)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(demo(parser.parse_args().directory),indent=2))
