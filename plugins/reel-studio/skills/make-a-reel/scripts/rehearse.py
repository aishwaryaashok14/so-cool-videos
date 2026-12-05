"""Render isolated synthetic examples and exercise a correction on a different story."""
import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import director
import footage
import render
import session


def next_reading():
    def route(title,pace,actions):
        return dict(title=title,traits=dict(pace=pace),opening=actions[0],ending=actions[-1],
                    arc=title,emotion="anticipation",treatment="Moving shapes",edit=pace,
                    why=actions[1],beats=[dict(action=x) for x in actions],
                    scores=dict(story=4,visual=4,feasibility=4,emotion=3,freshness=3))
    return dict(brief="How does a shadow tell the time?",audience="Young observers",
                takeaway="The shadow changes while the post stays still.",mode="silent",
                tags=["shadow","time"],directions=[
                    route("Watch the race","quick",["A runner crosses a sundial.",
                          "The runner races the moving shadow.","Only the shadow completes the full arc."]),
                    route("Leave a mark","hold",["A stick casts a shadow on the paving.",
                          "A child outlines the shadow in chalk.","Hold on the gap between chalk and shade."])])


def run(dest):
    dest=Path(dest).resolve()
    dest.mkdir(parents=True,exist_ok=False)
    with TemporaryDirectory() as temporary:
        s=session.open_studio(temporary,"synthetic","drawing","rehearsal")
        try:
            def submit(reel,action,**data):
                return director.act(s,reel,dict(action=action,**data),session.version(s,reel),origin="fixture")
            cuts=[]
            p=render.demo_plan()
            submit("garden","start",brief=p["brief"])
            submit("garden","freeze",plan=p)
            for i in range(2):
                draft=submit("garden","draft",plan=render.demo_plan(bool(i)))
                submit("garden","approve",revision=draft["revision"],instruction="Synthetic fixture only")
                job=submit("garden","render",scene=render.demo_scene(bool(i)))["review"]
                media=footage.probe(job["export"],decode=True)
                if media["audio"] or (media["width"],media["height"])!=(720,1280):
                    raise ValueError("Expected silent 720 × 1280")
                receipt=submit("garden","finish",digest=job["digest"],
                               review=dict(muted="Synthetic review action for the test. No viewer assessment."),
                               lesson="Fixture only. Leave time to see the bloom.")
                path=dest/("Two-Flowers.mp4" if i else "One-Flower.mp4")
                shutil.copyfile(job["export"],path)
                if footage.digest_file(path)!=job["digest"]:
                    raise ValueError("Export copy changed")
                cuts.append(dict(file=path.name,seconds=media["seconds"],digest=job["digest"],
                                 audio=media["audio"],id=receipt["cuts"][-1]["id"]))
            submit("garden","feedback",key="pace",value="hold",reason="Let the last image register",
                   scope="series",cut=cuts[0]["id"])
            fresh=next_reading()
            submit("shade","start",brief=fresh["brief"],limit="board")
            submit("shade","freeze",plan=fresh)
            trace=submit("shade","draft",plan=fresh)["plan"]["_trace"]
            result=dict(synthetic=True,cuts=cuts,brief=fresh["brief"],before=trace["without_rules"],
                        after=trace["with_rules"],applied=trace["rules"])
            (dest/"replay.json").write_text(json.dumps(result,indent=2)+"\n")
            return result
        finally:
            s.db.close()
            shutil.rmtree(s.root)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,help="A new directory for two movies and replay.json")
    print(json.dumps(run(parser.parse_args().output),indent=2))
