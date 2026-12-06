"""Private storage, snapshot migration, scope-bound actions and removal replay."""
from contextlib import contextmanager, closing
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import tempfile


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False,
                                     separators=(",", ":")).encode()).hexdigest()


@contextmanager
def transaction(db):
    if db.in_transaction:
        yield
        return
    with db:
        db.execute("BEGIN IMMEDIATE")
        yield


def migrate(root, db):
    with transaction(db):
        schema = db.execute("PRAGMA user_version").fetchone()[0]
        if schema > 1:
            raise ValueError("Upgrade Reel Studio to read this workspace.")
        if not schema:
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='events'").fetchone():
                backup = root / ("before-" + secrets.token_hex(8) + ".bak")
                with closing(sqlite3.connect(root/"history.sqlite3")) as src, closing(sqlite3.connect(backup)) as dst:
                    src.backup(dst)
                    if dst.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or (
                        dst.execute("SELECT count(*) FROM events").fetchone() !=
                        db.execute("SELECT count(*) FROM events").fetchone()):
                        raise ValueError("Backup verification failed")
            db.execute("""CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY, creator TEXT, series TEXT, reel TEXT,
                kind TEXT, recorded TEXT, data TEXT)""")
            db.execute("CREATE INDEX IF NOT EXISTS scope ON events(creator,series,reel,kind)")
            db.execute("CREATE TABLE workspace(id TEXT, epoch INTEGER)")
            name=secrets.token_hex(16)
            db.execute("INSERT INTO workspace VALUES(?,0)",(name,))
            db.execute("CREATE TABLE actions(scope TEXT, op TEXT, request TEXT, result TEXT, PRIMARY KEY(scope,op))")
            db.execute("CREATE TABLE formats(event INTEGER PRIMARY KEY, version INTEGER)")
            (root/(name+".removed")).touch(mode=0o600,exist_ok=False)
            db.execute("PRAGMA user_version=1")
        name, epoch = db.execute("SELECT id,epoch FROM workspace").fetchone()
        log = root / (name+".removed")
        if not log.is_file():
            raise ValueError("Restore the original removal register before opening this history.")
        for row in log.read_text().splitlines():
            _remove(db, int(row))
        return db.execute("SELECT id,epoch FROM workspace").fetchone()


def _remove(db, event):
    # Keep the numeric slot so a delayed reply cannot bind to a reused identifier.
    changed=db.execute("UPDATE events SET kind='removed',data='{}' WHERE id=? AND kind!='removed'",(event,))
    reserved=db.execute("INSERT OR IGNORE INTO events(id,kind,data) VALUES(?,'removed','{}')",(event,))
    if changed.rowcount or reserved.rowcount:
        for key,raw in db.execute("SELECT id,data FROM events WHERE kind='board'").fetchall():
            board=json.loads(raw)
            trace=board.get("_trace",{})
            trial=trace.get("trial",{})
            if event in trial.get("evidence_ids",[]):
                trace["trial"]={"used":None,"reason":"Supporting evidence removed"}
            trace["rules"]={k:v for k,v in trace.get("rules",{}).items() if v!=event}
            trace["observations"]=[v for v in trace.get("observations",[]) if v!=event]
            trace["exceptions"]=[v for v in trace.get("exceptions",[]) if v.get("event")!=event]
            if "_trace" in board:
                db.execute("UPDATE events SET data=? WHERE id=?",(json.dumps(board,ensure_ascii=False),key))
        db.execute("DELETE FROM actions")
        db.execute("UPDATE workspace SET epoch=epoch+1")


def forget(s, reel, event):
    with transaction(s.db):
        if type(event) is not int:
            raise ValueError("Choose an integer event ID")
        row=next((e for e in s.events(reel) if e["id"]==event),None)
        if not row or row["kind"] not in ("feedback","decision","independent","retained","reflection","edit"):
            raise ValueError("Choose a decision or feedback event on this reel")
        with (s.root/(s.workspace+".removed")).open("a") as log:
            import os
            log.write(str(event)+"\n")
            log.flush()
            os.fsync(log.fileno())
        _remove(s.db,event)
        s.epoch += 1
        return {"removed":event}


def invalidate(s):
    with transaction(s.db):
        check_access(s)
        s.db.execute("UPDATE workspace SET epoch=epoch+1")


def check_access(s):
    if s.db.execute("SELECT id,epoch FROM workspace").fetchone() != (s.workspace,s.epoch):
        raise ValueError("Access changed. Reopen this session.")


def scope(s,reel):
    if not all(isinstance(x,str) and x.strip() for x in (s.creator,s.series,reel)):
        raise ValueError("Missing scope")
    return digest([s.workspace,s.epoch,s.creator,s.series,reel])


def version(s,reel):
    check_access(s)
    last=s.db.execute("SELECT max(id) FROM events WHERE creator=? AND series=? AND reel=?",
                      (s.creator,s.series,reel)).fetchone()[0]
    return digest([scope(s,reel),last])


def transact(s,reel,expected,op,payload,action):
    """Atomically apply a short action. Never hold the lock across provider requests."""
    if not isinstance(op,str) or not 1 <= len(op) <= 128:
        raise ValueError("Supply a unique action ID")
    with transaction(s.db):
        check_access(s)
        key=scope(s,reel)
        request=digest([expected,payload])
        old=s.db.execute("SELECT request,result FROM actions WHERE scope=? AND op=?",(key,op)).fetchone()
        if old:
            if request != old[0]:
                raise ValueError("Action ID reused with different inputs")
            return json.loads(old[1])
        if expected != version(s,reel):
            raise ValueError("This project changed. Refresh before continuing.")
        result=action()
        s.db.execute("INSERT INTO actions VALUES(?,?,?,?)",(key,op,request,json.dumps(result,allow_nan=False)))
        return result


def open_studio(root,creator="default",series="general",mode="production",branch=None):
    from studio import Studio
    base_root=root=Path(root).resolve()
    if mode not in ("production","rehearsal","temporary","study"):
        raise ValueError("Unknown storage mode")
    if mode != "production":
        if branch is None:
            branch=secrets.token_hex(16)
        if len(branch)!=32 or any(k not in "abcdef0123456789" for k in branch):
            raise ValueError("Invalid private session ID")
        base=Path(tempfile.gettempdir())/("reels-"+digest([str(root),creator,series,mode,branch]))
        root=base
    s=Studio(root,creator,series)
    s.base_root=base_root
    s.mode,s.branch=mode,branch
    return s
