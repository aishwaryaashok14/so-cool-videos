"""Exercise the research views with authored synthetic examples, outside production."""
import argparse
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

import director
import render
import research
import session


# Two wordless interpretations per brief. Every action below is a planned illustration.
SCENES = [
    ("last-ferry", "Show the last ferry leaving.",
     ("One last crossing", "A bell swings above the pier.", "The deck fills with bicycles.", "The ferry slips out of the harbour."),
     ("The empty hook", "A wet rope hangs on a hook.", "The rope uncoils towards a boat.", "The boat leaves. Hold on the empty hook.")),
    ("first-rain", "Catch the beginning of the monsoon.",
     ("The first umbrellas", "A cyclist looks up.", "Vendors spread blue tarps.", "Umbrellas open along the street."),
     ("A dry circle", "A coin lands on dry pavement.", "Rain darkens the stone around it.", "A hand lifts the coin. A dry circle remains.")),
    ("bookshop", "Show a bookshop opening for the day.",
     ("Nine o’clock", "A shopkeeper pedals down the lane.", "She lifts the shutter.", "The first customer ducks under it."),
     ("The doorstop", "A brick holds down a stack of papers.", "A hand slides it under the door.", "The breeze through the open door scatters the papers.")),
    ("clay-cup", "Follow a clay cup at a tea stall.",
     ("The queue", "A commuter joins the line.", "Tea pours into clay cups.", "She drinks as her bus arrives."),
     ("The last ring", "A wet ring marks the counter.", "A cup slides over it.", "The cup lifts to leave two overlapping rings.")),
    ("first-light", "Show sunrise on a city street.",
     ("Wake up", "Street lamps go dark.", "Dogs stretch on the pavement.", "A row of balconies catches the sun."),
     ("A sliver of sun", "A keyhole glows.", "A key blocks the light.", "The door opens and the pinprick fills the room.")),
    ("after-the-market", "A city looks different on my walk home after the market closes.",
     ("The walk home", "A woman threads between vegetable stalls.", "Shutters fall one by one.", "She walks back down an empty street."),
     ("A place to play", "A chalk price sits beneath a basket of limes.", "The basket lifts. A child draws boxes around the number.", "A stone lands on the price. The child hops into frame.")),
]


def plan(i):
    _,brief,a,b=SCENES[i]
    def route(lines,close):
        title,start,turn,end=lines
        traits=(dict(structure="callback",viewpoint="object",payoff="reveal",pace="hold",
                     composition="close",palette="warm") if close else
                dict(structure="chronological",viewpoint="observer",payoff="arrival",pace="quick",
                     composition="wide",palette="cool"))
        return dict(title=title,opening=start,ending=end,arc=turn,why=turn,
                    emotion="Curiosity" if close else "Anticipation",traits=traits,
                    treatment="Ink study in close-up" if close else "Wide street illustrations",
                    edit="Stay on the detail." if close else "Cut on each action.",
                    beats=[dict(action=x,label="Planned drawing") for x in (start,turn,end)],
                    scores=dict(story=4,visual=4,feasibility=4,emotion=3,freshness=3))
    return dict(brief=brief,tags=["street"],mode="silent",seconds=9,script="",audience="City walkers",
                takeaway="A small change gives the street a second use.",draft_for=a[0],
                runtime=dict(intent="notice a change",intent_source="inferred"),
                directions=[route(a,False),route(b,True)])


def seed(s,film=True):
    if s.mode!="rehearsal" or list(s.events()):
        raise ValueError("Use an empty rehearsal branch")
    def act(name,action,**data):
        return director.act(s,name,dict(action=action,**data),session.version(s,name),origin="fixture")
    for i,(name,brief,a,b) in enumerate(SCENES):
        act(name,"start",brief=brief)
        if i==1:
            act(name,"independent",words="Begin at street level.")
        p=plan(i)
        act(name,"freeze",plan=p)
        if i:
            p["draft_for"]=b[0]
        if i==2:
            # Unlike the market example, this board no longer contains the initial sequence.
            original=p["directions"][0]
            original["opening"]="A row of closed shops fills the street."
            original["beats"][0]["action"]=original["opening"]
            original["ending"]="Every shop is still dark except the bookshop."
            original["beats"][-1]["action"]=original["ending"]
            original["beats"][1]["action"]="One shutter rattles up, spilling light onto the pavement."
            original["arc"]=original["why"]=original["beats"][1]["action"]
        draft=act(name,"draft",plan=p)
        titles=[r["title"] for r in draft["plan"]["directions"]]
        act(name,"present",offered=titles,label=None if i==3 else titles[0])
        act(name,"decide",choice="picked",title=(a if i in (0,2) else b)[0])
        act(name,"reflect",board=draft["board"],recognition=(4,3,5,4,4,5)[i],
            surprise=(2,5,4,2,3,4)[i],freedom=4)
        if i==0:
            act(name,"feedback",key="pace",value="hold",reason="Let the last image register.",scope="series")
    if film:
        p=render.demo_plan()
        act("garden","start",brief=p["brief"])
        act("garden","freeze",plan=p)
        draft=act("garden","draft",plan=p)
        act("garden","present",offered=[p["draft_for"]],label=None)
        act("garden","approve",revision=draft["revision"],instruction="Synthetic fixture only")
        job=act("garden","render",scene=render.demo_scene())["review"]
        act("garden","finish",digest=job["digest"],lesson="Synthetic measurement fixture.",
            review=dict(muted="Simulated review. No viewer assessment."))
    return SCENES[-1][0]


def run(target):
    with TemporaryDirectory() as tmp:
        s=session.open_studio(tmp,"synthetic","field-notes","rehearsal")
        try:
            reel=seed(s)
            return research.export(research.report(s,reel),target)
        finally:
            s.db.close()
            shutil.rmtree(s.root)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,help="A new HTML file")
    print(json.dumps(run(parser.parse_args().output),indent=2))
