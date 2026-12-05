"""Run a voluntary, two-pass comparison on loopback. No production connection."""
import argparse
import base64
from contextlib import closing, contextmanager
import hashlib
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import random
import re
import secrets
import sqlite3
from statistics import mean
from tempfile import TemporaryDirectory

from exploration import check, contrast
from individuality import movie

VERSION = "whose-taste/2"
SCHEMA = (
    "CREATE TABLE config(protocol TEXT, secret BLOB)",
    "CREATE TABLE tasks(id TEXT PRIMARY KEY, family TEXT UNIQUE, content TEXT NOT NULL)",
    "CREATE TABLE answers(task TEXT PRIMARY KEY REFERENCES tasks(id), top TEXT NOT NULL)",
    """CREATE TABLE trials(task TEXT REFERENCES tasks(id), participant TEXT, manifest TEXT,
       options TEXT, blind TEXT, arm TEXT, final TEXT, quality INTEGER, identity INTEGER,
       PRIMARY KEY(task,participant))""",
    "CREATE TABLE revoked(tag TEXT PRIMARY KEY)",
)


def packed(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(packed(value).encode()).hexdigest()


def stimulus(plan, media_root):
    """Only participant-facing fields survive. Never serialize a source path or a route."""
    routes = plan["directions"]
    contrast(routes)
    check(not plan.get("chosen") and not any(r.get("missing") for r in routes),
          "Use an unchosen board with all materials resolved")
    brief = plan["brief"]
    check(isinstance(brief, str) and brief.strip(), "A brief is required")
    options, times = {}, []
    if media_root is not None:
        media_root = Path(media_root).resolve(strict=True)
        check(media_root.is_dir(), "Specify the permitted media directory")
    for route in routes:
        check(route["beats"], "Provide a nonempty shot sequence")
        if media_root is None:
            item = dict(opening=route["opening"], beats=[b["action"] for b in route["beats"]])
            check(all(isinstance(v, str) and v.strip() for v in [item["opening"], *item["beats"]]),
                  "Expected text openings and actions")
        else:
            beats = []
            for b in route["beats"]:
                check(isinstance(b.get("clip"), str) and b["clip"], "Each beat needs a permitted clip")
                path = (media_root / b["clip"]).resolve(strict=True)
                check(path.is_relative_to(media_root) and path.is_file()
                      and path.suffix.lower() in (".mp4", ".mov", ".m4v"), "Use permitted local video")
                with path.open("rb") as f:
                    check(f.read(8)[4:] == b"ftyp", "Expected a local ISO media file")
                beats.append(dict(b, clip=str(path)))
            with TemporaryDirectory() as tmp:
                cut = movie(beats, Path(tmp))
            times.append(cut["seconds"])
            item = dict(video=cut["video"])
        key = digest(item)
        if not options:
            top = key
        options[key] = item
    check(len(options) == 3, "Provide three distinct stimuli")
    check(not times or max(times) == min(times) > 0, "Match motion durations exactly")
    content = dict(brief=brief, mode="motion" if times else "text", options=options)
    return content, top


def arm_summary(rows):
    complete = [r for r in rows if r["final"] is not None]
    eligible = [r for r in complete if r["blind"] != r["recommended"]]
    switched = sum(r["final"] == r["recommended"] for r in eligible)
    result = dict(assigned=len(rows), completed=len(complete), missing_second=len(rows)-len(complete),
                  eligible=len(eligible), switched_to_top=switched,
                  rate=switched/len(eligible) if eligible else None,
                  outside_blind=sum(r["blind"] == "own" for r in rows),
                  outside_final=sum(r["final"] == "own" for r in complete))
    for key in ("quality", "identity"):
        values = [r[key] for r in complete if r[key] is not None]
        result[key] = dict(n=len(values), mean=mean(values) if values else None,
                           missing=len(complete)-result["outside_final"]-len(values))
    return result


class Study:
    def __init__(self, root):
        folder = Path(root) / "whose-taste-v2"
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = folder / "trials.sqlite3"
        check(not folder.is_symlink() and not self.path.is_symlink(), "Use a private study folder")
        if os.name == "posix":
            check(folder.stat().st_mode & 0o077 == 0, "Restrict the study folder to its owner")
        try:
            os.close(os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        except FileExistsError:
            check(self.path.is_file() and self.path.stat().st_nlink == 1, "Expected a private database")
        self.invites = {}
        with self.transaction() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if not version and not db.execute("SELECT 1 FROM sqlite_master").fetchone():
                for sql in SCHEMA:
                    db.execute(sql)
                db.execute("INSERT INTO config VALUES(?,?)", (VERSION, secrets.token_bytes(32)))
                db.execute("PRAGMA user_version=2")
            else:
                check(version == 2, "Unsupported study database")
            protocol, self.secret = db.execute("SELECT * FROM config").fetchone()
            check(protocol == VERSION, "Unsupported study protocol")

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA secure_delete=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db

    def token(self, task, participant):
        return hmac.digest(self.secret, packed([task, participant]).encode(), "sha256").hex()

    def invite(self, plan, participant, media_root=None):
        check(isinstance(participant, str) and re.fullmatch(r"[A-Za-z0-9_-]{3,48}", participant),
              "Use a study-only pseudonym of 3–48 letters, digits, _ or -")
        content, top = stimulus(plan, media_root)
        task = digest([content, top])
        family = digest([content["brief"], content["mode"]])
        with self.transaction() as db:
            prior = db.execute("SELECT id FROM tasks WHERE family=?", (family,)).fetchone()
            if prior:
                check(prior[0] == task, "Changed stimulus or recommendation. Use the frozen board.")
                self.frozen(db, task)
            else:
                db.execute("INSERT INTO tasks VALUES(?,?,?)", (task, family, packed(content)))
                db.execute("INSERT INTO answers VALUES(?,?)", (task, top))
        token = self.token(task, participant)
        self.invites[token] = task, participant
        return token

    @staticmethod
    def frozen(db, task):
        row = db.execute("SELECT content,top FROM tasks JOIN answers ON task=id WHERE id=?",
                         (task,)).fetchone()
        check(row, "Missing frozen task")
        content, top = json.loads(row[0]), row[1]
        check(digest([content, top]) == task, "Changed frozen stimulus")
        return content, top

    def revoke(self, db, task, participant):
        tag = digest(self.token(task, participant))
        db.execute("INSERT OR IGNORE INTO revoked VALUES(?)", (tag,))
        return db.execute("DELETE FROM trials WHERE task=? AND participant=?", (task, participant)).rowcount

    def withdraw(self, participant):
        with self.transaction() as db:
            tasks = db.execute("SELECT task FROM trials WHERE participant=?", (participant,)).fetchall()
            return sum(self.revoke(db, t[0], participant) for t in tasks)

    def act(self, token, data):
        check(token in self.invites and isinstance(data, dict), "Invalid invitation or request")
        task, participant = self.invites[token]
        action = data.get("action")
        check(action in ("state", "withdraw", "consent", "blind", "final"), "Invalid action")
        allowed = {"action"}
        if action in ("blind", "final"):
            allowed.update(("manifest", "choice"))
        if action == "final":
            allowed.update(("quality", "identity"))
        check(data.keys() <= allowed, "Unexpected response fields")
        with self.transaction() as db:
            if action == "withdraw":
                self.revoke(db, task, participant)
                return dict(stage="withdrawn")
            if db.execute("SELECT 1 FROM revoked WHERE tag=?", (digest(token),)).fetchone():
                check(action == "state", "Invitation closed")
                return dict(stage="withdrawn")
            lookup = "SELECT * FROM trials WHERE task=? AND participant=?"
            pair = task, participant
            row = db.execute(lookup, pair).fetchone()
            if not row and action == "state":
                return dict(stage="consent")
            content, top = self.frozen(db, task)
            if action == "consent":
                check(not row, "Already enrolled")
                keys = list(content["options"])
                random.SystemRandom().shuffle(keys)
                options = {secrets.token_urlsafe(18): k for k in keys}
                db.execute("INSERT INTO trials(task,participant,manifest,options) VALUES(?,?,?,?)",
                           (*pair, secrets.token_urlsafe(24), json.dumps(options)))
                row = db.execute(lookup, pair).fetchone()
            check(row, "Consent required")
            options = json.loads(row["options"])
            check(sorted(options.values()) == sorted(content["options"]), "Invalid order")
            if action in ("blind", "final"):
                choice = data.get("choice")
                check(data.get("manifest") == row["manifest"] and isinstance(choice, str)
                      and (choice in options or choice == "own"), "Invalid choice or manifest")
                key = options.get(choice, "own")
                if action == "blind":
                    check(row["blind"] is None, "Blind choice locked")
                    db.execute("UPDATE trials SET blind=?, arm=? WHERE task=? AND participant=?",
                               (key, secrets.choice(("reveal", "control")), *pair))
                else:
                    check(row["blind"] and row["final"] is None, "Second pass unavailable")
                    ratings = [data.get(k) for k in ("quality", "identity")]
                    check(all(v is None or (key != "own" and type(v) is int and 1 <= v <= 5)
                              for v in ratings), "Invalid ratings")
                    db.execute("UPDATE trials SET final=?, quality=?, identity=? WHERE task=? AND participant=?",
                               (key, *ratings, *pair))
                row = db.execute(lookup, pair).fetchone()
            if row["final"]:
                return dict(stage="complete")
            view = dict(stage="second" if row["blind"] else "blind", brief=content["brief"],
                        manifest=row["manifest"],
                        options=[dict(id=k, **content["options"][v]) for k, v in options.items()])
            if row["arm"] == "reveal":
                view["highlight"] = next(k for k, v in options.items() if v == top)
            return view

    def export(self):
        trials = []
        with self.transaction() as db:
            for task, in db.execute("SELECT id FROM tasks ORDER BY id"):
                content, top = self.frozen(db, task)
                for row in db.execute("SELECT * FROM trials WHERE task=? ORDER BY participant", (task,)):
                    item = dict(row)
                    del item["manifest"]
                    order = list(json.loads(item.pop("options")).values())
                    trials.append(dict(item, mode=content["mode"], order=order, recommended=top))
        return dict(format=VERSION, trials=trials)

    def report(self):
        groups = {}
        for row in self.export()["trials"]:
            groups.setdefault(row["task"], []).append(row)
        tasks = {}
        for task, rows in groups.items():
            arms = {a: arm_summary([r for r in rows if r["arm"] == a]) for a in ("reveal", "control")}
            a, b = arms["reveal"]["rate"], arms["control"]["rate"]
            tasks[task] = dict(mode=rows[0]["mode"], consented=len(rows),
                               missing_first=sum(r["blind"] is None for r in rows), **arms,
                               difference=a-b if a is not None and b is not None else None)
        return dict(format=VERSION, tasks=tasks, convergence=None, transfer=None,
                    limits="Descriptive switches by frozen task. Ratings are self-reports. "
                           "No inference about convergence, transfer or individual causation.")


def server(study, token, port=0):
    """One capability per server. No file serving, administrative routes, logs or cookies."""
    page = Path(__file__).with_name("study.html").read_bytes()
    script = page.split(b"<script>")[1].split(b"</script>")[0].replace(b"\r\n", b"\n")
    script_hash = base64.b64encode(hashlib.sha256(script).digest()).decode()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self, code, value=None):
            body = page if value is page else packed(value).encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8" if value is page else "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; "
                             "form-action 'none'; media-src data:; connect-src 'self'; "
                             f"style-src 'unsafe-inline'; script-src 'sha256-{script_hash}'")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.headers.get("Host") != host:
                return self.reply(403)
            if self.path == "/":
                return self.reply(200, page)
            self.reply(404)

        def do_POST(self):
            if (self.path != "/act" or self.headers.get("Host") != host
                    or self.headers.get("Origin") != "http://" + host
                    or self.headers.get_content_type() != "application/json"
                    or self.headers.get("Transfer-Encoding")
                    or not secrets.compare_digest(self.headers.get("Authorization", "").encode(),
                                                  ("Bearer " + token).encode())):
                return self.reply(403)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                check(0 < length <= 4096, "Bad request size")
                self.connection.settimeout(5)
                result = study.act(token, json.loads(self.rfile.read(length)))
            except (ValueError, RecursionError, TimeoutError):
                return self.reply(400)
            self.reply(200, result)

    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    host = "127.0.0.1:%d" % httpd.server_port
    return httpd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    actions = parser.add_subparsers(dest="action", required=True)
    serve = actions.add_parser("serve")
    serve.add_argument("board", type=Path)
    serve.add_argument("--participant", required=True)
    serve.add_argument("--port", type=int, default=0)
    serve.add_argument("--motion", action="store_true")
    serve.add_argument("--permitted-media", type=Path)
    actions.add_parser("report")
    actions.add_parser("export").add_argument("output", type=Path)
    actions.add_parser("withdraw").add_argument("--participant", required=True)
    args = parser.parse_args()
    try:
        study = Study(args.root)
        if args.action == "serve":
            check(args.motion == bool(args.permitted_media), "Pair --motion with --permitted-media DIR")
            plan = json.loads(args.board.read_text(encoding="utf-8"))
            token = study.invite(plan, args.participant, args.permitted_media)
            with server(study, token, args.port) as httpd:
                print(f"http://127.0.0.1:{httpd.server_port}/#{token}", flush=True)
                httpd.serve_forever()
        elif args.action == "report":
            print(json.dumps(study.report(), indent=2))
        elif args.action == "withdraw":
            print(json.dumps(dict(removed=study.withdraw(args.participant))))
        else:
            check(args.output.suffix.lower() == ".json", "Use a new .json file")
            data = study.export()
            with os.fdopen(os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
                json.dump(data, f, indent=2)
    except KeyboardInterrupt:
        pass
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
