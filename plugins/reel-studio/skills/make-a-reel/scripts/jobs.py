"""Locally reserved builds, atomic video/receipt publication and digest-bound review."""
from contextlib import contextmanager
from copy import deepcopy
import json
from pathlib import Path
import tempfile

import execution
import footage
import materials
import production
import render
import session
import takes
import visual
from studio import editorial, fields, fingerprint, require


def records(s,reel):
    return materials.current(e["data"] for e in s.events(reel) if e["kind"]=="material")


def bind(s,reel,plan,source):
    """Resolve material IDs to the latest permitted bytes before each use."""
    extra=[]
    if "execution" in source:
        scene,provenance=execution.conform(s,reel,plan,source)
        extra=[provenance]
    else:
        scene=deepcopy(source)
    if "shots" not in scene:
        render.validate(scene,plan)
        return scene,["vector",render.VERSION,*extra]
    index={r["id"]:r for r in records(s,reel)}
    def selected(item):
        key=item.get("material")
        require(key in index,"Choose a material registered on this reel")
        record=materials.validate(index[key],"produce")
        require(item.get("source",record["path"])==record["path"],"Source differs from selection")
        require(item.get("digest",record["digest"])==record["digest"],"Selected bytes changed")
        item.update(source=record["path"],digest=record["digest"])
        return record
    for shot in scene["shots"]:
        materials.validate_shot(selected(shot),shot)
    for key in ("bed","take"):
        if not scene.get(key):
            continue
        item=scene[key]
        r=selected(item)
        props=r["properties"]
        require(r["kind"] in materials.SOUND and
                r["anchor"]["interval"]==[0,props["audio_seconds"] or props["seconds"]],
                "Select the entire permitted audio or trim it to a new source first")
        takes.check_rejected(s,reel,r["digest"])
        if key=="take":
            locks=plan.get("locks",{})
            require(plan["mode"]=="supplied" and r["digest"]==locks.get("take"),
                    "Approve the supplied recording digest in locks.take")
            item["alignment_digest"]=footage.digest_file(item["alignment"])
            require(locks.get("alignment")==item["alignment_digest"],"Approve the timing file digest")
    if plan["mode"]=="narrated":
        scene["take"]=takes.resolve(s,reel,plan)
        scene["take"]["remove"]=scene.get("remove",[])
    return scene,["footage",production.VERSION,*extra]


@contextmanager
def exclusive(path):
    """Process death releases the advisory lock. The durable claim remains."""
    import fcntl
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with path.open("a") as f:
        try:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("This build is running. Refresh to see its receipt.") from None
        yield


def verified(plan,receipt):
    require(footage.digest_file(receipt["export"])==receipt["digest"],"Reviewed movie changed")
    report=footage.check(plan,receipt["timeline"])
    require(not report["errors"]," ".join(report["errors"]))
    if len(receipt.get("engine",[]))==3:
        expected=receipt["engine"][2]["frames"]/24
        require(abs(report["media"]["seconds"]-expected)<=1/24,"Movie differs from the portable timeline")
    return report


def perform(s,reel,data,expected,op):
    plan=s.approved(reel)
    scene,engine=bind(s,reel,plan,data["scene"])
    approval=s.latest(reel,"approve")["id"]
    build=session.digest([approval,editorial(plan),engine,plan["seconds"],scene])
    folder=s.root/"jobs"/session.digest([s.workspace,s.creator,s.series,reel])
    dest=folder/build
    def reserve():
        require(s.approved(reel)==plan and s.latest(reel,"approve")["id"]==approval,"Draft changed")
        last=s.latest(reel,"job")
        board=s.latest(reel,"board")["id"]
        if last and last["data"]["build"]==build and last["data"]["board"]==board and (
                last["data"]["status"] in ("rendering","review")):
            return last["id"]
        return s.add(reel,"job",dict(build=build,board=board,approval=approval,status="rendering"))
    def current():
        require(s.approved(reel)==plan and s.latest(reel,"approve")["id"]==approval and
                s.latest(reel,"job")["id"]==claim and s.latest(reel,"board")["id"]==job["board"],
                "Build superseded or cancelled")
    with exclusive(folder/(build+".lock")):
        claim=session.transact(s,reel,expected,op,data,reserve)
        latest=s.latest(reel,"job")
        job=latest["data"]
        if job["build"]==build and job["status"]=="review" and job["board"]==s.latest(reel,"board")["id"]:
            verified(plan,job)
            return
        current()
        try:
            if not dest.exists():
                with tempfile.TemporaryDirectory(dir=folder) as tmp:
                    stage=Path(tmp)/"bundle"
                    stage.mkdir()
                    movie=stage/"film.mp4"
                    if "shots" in scene:
                        timeline=production.render(scene,movie,plan)
                    else:
                        render.render(scene,movie)
                        timeline=dict(export=str(movie),beats=scene["beats"])
                    timeline["export"]=str(movie)
                    report=footage.check(plan,timeline)
                    require(not report["errors"]," ".join(report["errors"]))
                    timeline["export"]=str(dest/"film.mp4")
                    receipt=dict(build=build,export=timeline["export"],digest=footage.digest_file(movie),
                        seconds=report["media"]["seconds"],warnings=report["warnings"],timeline=timeline,
                        engine=engine,source=data["scene"])
                    (stage/"receipt.json").write_text(json.dumps(receipt,allow_nan=False))
                    current()
                    stage.rename(dest)
            receipt=json.loads((dest/"receipt.json").read_text())
            require(receipt["build"]==build and receipt["engine"]==engine and receipt["export"]==str(dest/"film.mp4")==
                    receipt["timeline"]["export"] and receipt["source"]==data["scene"],"Invalid receipt")
            verified(plan,receipt)
            with session.transaction(s.db):
                current()
                require(bind(s,reel,plan,data["scene"])==(scene,engine),"Source changed during rendering")
                s.add(reel,"job",{**job,**receipt,"status":"review"})
        except Exception:
            with session.transaction(s.db):
                if s.latest(reel,"job")["id"]==claim:
                    s.add(reel,"job",dict(job,status="failed"))
            raise


def finish(s,reel,data):
    plan=s.approved(reel)
    latest=s.latest(reel,"job")
    require(latest,"Render the approved film first")
    job=latest["data"]
    require(job["status"]=="review" and job["approval"]==s.latest(reel,"approve")["id"]
            and job["board"]==s.latest(reel,"board")["id"] and job["digest"]==data["digest"],
            "Review the current movie before finishing")
    require(not any(e["kind"]=="finish" and e["data"].get("build")==job["build"] for e in s.events(reel)),
            "Already finished")
    scores=execution.ratings(data)
    require(not scores or len(job["engine"])==3,"Use a portable rendering for a fidelity review")
    fields(data,"lesson")
    fields(data["review"],"muted")
    if plan["mode"]!="silent":
        fields(data["review"],"audio")
    scene,engine=bind(s,reel,plan,job["source"])
    require(job["build"]==session.digest([job["approval"],editorial(plan),engine,plan["seconds"],scene]),
            "Source or renderer changed. Render again.")
    verified(plan,job)
    try:
        measured=visual.cut(job)
    except (OSError,ValueError):
        # Optional diagnostics cannot convert a failed file check into a valid finish.
        require(footage.digest_file(job["export"])==job["digest"],"Reviewed movie changed")
        measured=None
    comparison=dict(execution=engine[2],fidelity=scores) if len(engine)==3 else {}
    return s.add(reel,"finish",dict(job,**comparison,visual=measured,revision=fingerprint(plan),status="finished",subject=editorial(plan),
                 review=data["review"],lesson=data["lesson"],job=latest["id"]))
