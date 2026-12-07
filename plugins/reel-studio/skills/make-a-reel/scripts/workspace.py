"""Launch the local, single-creator Reel Studio workspace. No network host required."""
import argparse
from contextlib import contextmanager
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import secrets
import shlex
import sqlite3
import tempfile
import threading
import time

import director
import execution
import footage
import session
import research

# Keep the browser away from host-only plans, provider settings, paths and job payloads.
FIELDS = {
    "handoff": "target", "research": "", "reflect": "board recognition surprise freedom",
    "status": "", "new": "", "private": "", "start": "brief memory limit constraints",
    "independent": "words", "present": "offered label", "decide": "choice words title",
    "edit": "script beats", "approve": "revision", "request": "words", "cancel": "",
    "feedback": "key value reason scope avoid cut", "forget": "event", "control": "id decision",
    "finish": "digest review lesson fidelity",
}


def validate(data):
    if not isinstance(data, dict) or not isinstance(data.get("action"), str):
        raise ValueError("Choose a studio action.")
    action = data["action"]
    if action not in FIELDS or data.keys() - {"action", "version", "op", *FIELDS[action].split()}:
        raise ValueError("Unsupported workspace action or field.")
    for k, v in data.items():
        if k in ("offered", "beats", "constraints"):
            ok = isinstance(v, list) and all(isinstance(x, str) for x in v)
        elif k == "fidelity":
            execution.ratings({"fidelity":v})
            ok = True
        elif k == "review":
            ok = isinstance(v, dict) and not v.keys() - {"muted", "audio"} and all(
                isinstance(x, str) for x in v.values())
        elif k in ("event", "cut", "board", "recognition", "surprise", "freedom"):
            ok = type(v) is int
        elif k in ("memory", "avoid"):
            ok = type(v) is bool
        else:
            ok = isinstance(v, str) or (k == "label" and v is None)
        if not ok:
            raise ValueError("Invalid field type.")
    if action not in ("status","research") and not data.get("version"):
        raise ValueError("Refresh to check the current version.")
    if action == "start" and ("memory" not in data or not data.get("brief", "").strip()):
        raise ValueError("Add a brief and choose whether to use memory.")
    if action == "control" and data.get("decision") not in ("trial", "retire", "decline"):
        raise ValueError("Choose trial, retire or decline.")


def pick(data, keys):
    return {key: data[key] for key in keys.split() if key in data}


def public_plan(plan):
    if not plan:
        return None
    result = pick(plan, "audience takeaway seconds mode script draft_for chosen")
    result["locks"] = pick(plan.get("locks",{}), "voice_id provider model take_number take alignment")
    result.update(pick(plan,"omit_captions screen_copy"))
    if "visual_policy" in plan:
        result["visual_policy"] = pick(plan["visual_policy"],"must avoid generation")
    result["_trace"] = pick(plan.get("_trace", {}), "without_rules with_rules rules")
    result["_trace"]["trial"] = pick(plan.get("_trace", {}).get("trial", {}), "reason changed order used")
    result["directions"] = []
    for route in plan["directions"]:
        row = pick(route, "title opening ending treatment why arc missing")
        row["beats"] = [pick(b, "action label text") for b in route["beats"]]
        row["fit"] = pick(route.get("fit", {}), "matches conflicts")
        result["directions"].append(row)
    return result


def media_rows(snapshot):
    for cut in snapshot.get("cuts", []):
        yield str(cut["id"]), cut
    if snapshot.get("review"):
        yield "review", snapshot["review"]


class Workspace(ThreadingHTTPServer):
    def __init__(self, root, creator, series, reel, mode, branch, port):
        if mode not in ("production", "temporary", "rehearsal"):
            raise ValueError("Open participant tasks separately.")
        if reel and mode != "production" and not branch:
            raise ValueError("Supply the branch for this private reel.")
        self.root, self.creator, self.series = Path(root).resolve(), creator, series
        self.mode, self.branch, self.reel = mode, branch, reel
        self.token = secrets.token_urlsafe(32)
        self.expires = time.monotonic() + 8 * 3600
        self.lock = threading.Lock()
        self.scope = None
        self.empty_version = secrets.token_hex(32)
        self.removal = None
        super().__init__(("127.0.0.1", port), Handler)
        self.origin = "http://127.0.0.1:" + str(self.server_port)

    @contextmanager
    def studio(self):
        s = session.open_studio(self.root, self.creator, self.series, self.mode, self.branch)
        try:
            if self.scope and self.scope != (s.workspace, s.epoch):
                raise PermissionError
            self.scope = (s.workspace, s.epoch)
            self.branch = s.branch
            yield s
        finally:
            s.db.close()

    def empty(self):
        return dict(status="empty", mode=self.mode, version=self.empty_version, reel=None, removal=self.removal)

    def media_url(self, key, cut):
        binding = session.digest([self.scope, self.reel, key, cut["digest"]])
        return "/media/" + hmac.digest(self.token.encode(), binding.encode(), "sha256").hex()

    def project(self, snapshot):
        out = pick(snapshot, "reel version status mode branch board revision presentation task")
        out["can_research"] = bool(snapshot.get("frozen"))
        out["offer"] = pick(snapshot.get("offer") or {}, "offered label")
        out["brief"] = pick(snapshot.get("brief") or {}, "brief limit constraints")
        out["plan"] = public_plan(snapshot.get("plan"))
        out["decision"] = pick(snapshot.get("decision") or {}, "action title words")
        out["request"] = pick(snapshot.get("request") or {}, "words")
        out["job"] = pick(snapshot.get("job") or {}, "status build outstanding pending")
        out["memory"] = [
            dict(id=row["id"], kind=row["kind"], data=pick(row["data"], "action title key value scope avoid recognition surprise freedom board"))
            for row in snapshot.get("memory", []) if row["kind"] in ("feedback", "decision", "independent", "edit", "reflection")
        ]
        out["hypotheses"] = []
        for row in snapshot.get("hypotheses", []):
            h = pick(row, "id kind key value reason status trial_eligible applicable supporting_briefs conflicting_briefs")
            h["trial"] = pick(row.get("trial", {}), "state briefs changed")
            h["shadow"] = pick(row.get("shadow", {}), "changed reason without with")
            out["hypotheses"].append(h)
        out["cuts"], out["review"] = [], None
        for key, record in media_rows(snapshot):
            cut = pick(record, "id digest seconds revision")
            if record.get("execution"):
                cut["execution"]=pick(record["execution"],"target model origin")
            if record.get("digest") and record.get("export"):
                cut["media"] = self.media_url(key, record)
            if key == "review":
                out["review"] = cut
            else:
                out["cuts"].append(cut)
        out["resume"] = self.resume()
        return out

    def resume(self):
        cmd = ["python3", str(Path(__file__).resolve().with_name("director.py")), "--root", str(self.root), "--creator", self.creator,
               "--series", self.series, "--mode", self.mode]
        if self.branch:
            cmd.extend(["--branch", self.branch])
        return shlex.join([*cmd, "--", self.reel, "status"])

    def action(self, data):
        validate(data)
        action = data["action"]
        expected, op = data.pop("version", None), data.pop("op", None)
        if not self.reel:
            if action == "status":
                return self.empty()
            if expected != self.empty_version:
                raise ValueError("This project changed. Refresh before continuing.")
            if action != "start":
                raise ValueError("Start a reel first.")
            if not data.pop("memory") and self.mode == "production":
                self.mode, self.branch, self.scope = "temporary", None, None
            reel = "reel-" + secrets.token_hex(6)
            with self.studio() as s:
                current = director.act(s, reel, data, session.version(s, reel), op, origin="ui")
                self.reel = reel
                self.removal = None
                return self.project(current)

        with self.studio() as s:
            if action in ("research","handoff"):
                with session.transaction(s.db):
                    if expected != session.version(s,self.reel):
                        raise ValueError("This project changed. Refresh the Reel tab first.")
                    if action=="handoff":
                        if data["target"]=="bundle":
                            return execution.bundle(s,self.reel)
                        return execution.project(s,self.reel,data["target"])
                    return research.report(s,self.reel)
            if action in ("new", "private"):
                with session.transaction(s.db):
                    if expected != session.version(s, self.reel):
                        raise ValueError("This project changed. Refresh before continuing.")
                    if action == "private":
                        session.invalidate(s)
                        self.mode, self.branch, self.scope = "temporary", None, None
                if self.mode == "temporary":
                    self.branch, self.scope = None, None
                self.reel, self.empty_version = None, secrets.token_hex(32)
                return self.empty()
            if action == "status":
                return self.project(director.state(s, self.reel))
            if action == "start":
                raise ValueError("Open a new reel before starting.")
            current = director.act(s, self.reel, data, expected, op, origin="ui")
            if current["status"] == "removed":
                self.removal = dict(pending=current.get("pending"), resume=self.resume() if current.get("pending") else None)
                self.branch, self.scope, self.reel = None, None, None
                self.empty_version = secrets.token_hex(32)
                return self.empty()
            self.scope = (s.workspace, s.epoch)
            return self.project(current)

    def media(self, url, target):
        if not self.reel:
            raise FileNotFoundError
        with self.studio() as s:
            snapshot = director.state(s, self.reel)
            for key, cut in media_rows(snapshot):
                if not cut.get("digest") or not hmac.compare_digest(url, self.media_url(key, cut)):
                    continue
                path = Path(cut["export"])
                # macOS /var is an alias for /private/var. Trust only the system
                # parent alias. No symlink or traversal is allowed inside a job.
                base = s.root.parent.resolve() / s.root.name
                if (path.suffix.lower() != ".mp4" or not path.is_relative_to(s.root / "jobs")
                        or path.resolve() != base / path.relative_to(s.root)):
                    break
                # Serve the same verified bytes even if a worker replaces the source during playback.
                if footage.digest_file(path, target) == cut["digest"]:
                    return target.tell()
                break
        raise FileNotFoundError


def byte_range(header, size):
    if not header:
        return 0, size - 1
    match = re.fullmatch(r"bytes=(\d{0,18})-(\d{0,18})", header)
    if not match or not any(match.groups()):
        raise ValueError
    first, last = match.groups()
    start = int(first) if first else max(0, size - int(last))
    end = min(size - 1, int(last)) if first and last else size - 1
    if start > end:
        raise ValueError
    return start, end


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass  # Never log media capabilities.

    def reply(self, code, body, mime="application/json", **headers):
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Content-Length", str(len(body) if isinstance(body, bytes) else body))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        if isinstance(body, bytes):
            self.wfile.write(body)

    def error(self, code, message):
        self.reply(code, json.dumps({"error": message}).encode())

    def allowed(self, api=False):
        origin = self.server.origin
        origins = self.headers.get_all("Origin", [])
        return (time.monotonic() < self.server.expires
                and self.headers.get_all("Host") == [origin.removeprefix("http://")]
                and (origins == [origin] or (not api and not origins))
                and self.headers.get("Sec-Fetch-Site", "none") in ("same-origin", "none")
                and (not api or hmac.compare_digest(self.headers.get("Authorization", "").encode(),
                                                    ("Bearer " + self.server.token).encode())))

    def do_POST(self):
        if not self.allowed(api=True):
            return self.error(403, "Session unavailable. Reopen the local workspace.")
        if self.path != "/api":
            return self.error(404, "Unknown action.")
        try:
            length = int(self.headers.get("Content-Length", "-1"))
            if (self.headers.get_content_type() != "application/json" or not 0 < length <= 262144
                    or "Transfer-Encoding" in self.headers or len(self.headers.get_all("Content-Length")) != 1):
                return self.error(400, "Send one small JSON action.")
            data = json.loads(self.rfile.read(length))
            with self.server.lock:
                out = self.server.action(data)
            self.reply(200, json.dumps(out, allow_nan=False).encode())
        except PermissionError:
            self.error(403, "Access changed. Reopen the local workspace.")
        except (KeyError, TypeError, IndexError, RecursionError, UnicodeError, json.JSONDecodeError):
            self.error(400, "Check the submitted fields.")
        except ValueError as exc:
            self.error(409 if "refresh" in str(exc).lower() else 400, str(exc))
        except (OSError, sqlite3.Error):
            self.error(503, "Local history unavailable. Check the studio terminal.")

    def do_GET(self):
        if not self.allowed():
            return self.error(403, "Session unavailable. Reopen the local workspace.")
        if self.path in ("/", "/research", "/handoff"):
            nonce = secrets.token_urlsafe(20)
            html = (research.page(nonce=nonce) if self.path=="/research" else
                    Path(__file__).with_name("handoff.html").read_text().replace("@NONCE@",nonce).replace("@DATA@","null")
                    if self.path=="/handoff" else Path(__file__).with_suffix(".html").read_text().replace("@NONCE@", nonce))
            policy = (f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; "
                      "connect-src 'self'; media-src 'self'; frame-ancestors 'none'; "
                      "base-uri 'none'; form-action 'none'")
            return self.reply(200, html.encode(), "text/html; charset=utf-8", **{"Content-Security-Policy": policy})
        if not re.fullmatch(r"/media/[0-9a-f]{64}", self.path):
            return self.error(404, "Unknown resource.")
        with tempfile.SpooledTemporaryFile(max_size=4 * 1024 * 1024) as src:
            try:
                with self.server.lock:
                    size = self.server.media(self.path, src)
            except (OSError, ValueError, sqlite3.Error):
                return self.error(404, "This cut is unavailable or changed.")
            header = self.headers.get("Range")
            try:
                start, end = byte_range(header, size)
            except ValueError:
                return self.reply(416, b"", **{"Content-Range": f"bytes */{size}"})
            headers = {"Accept-Ranges": "bytes"}
            if header:
                headers["Content-Range"] = f"bytes {start}-{end}/{size}"
            src.seek(start)
            left = end - start + 1
            self.reply(206 if header else 200, left, "video/mp4", **headers)
            try:
                while left:
                    block = src.read(min(65536, left))
                    self.wfile.write(block)
                    left -= len(block)
            except (BrokenPipeError, ConnectionResetError):
                pass  # Seeking cancels the previous range.


def serve(root, creator="default", series="general", reel=None, mode="production", branch=None, port=0):
    return Workspace(root, creator, series, reel, mode, branch, port)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".reel-studio")
    parser.add_argument("--creator", default="default")
    parser.add_argument("--series", default="general")
    parser.add_argument("--mode", choices=("production", "temporary", "rehearsal"), default="production")
    parser.add_argument("--branch")
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("reel", nargs="?")
    with serve(**vars(parser.parse_args())) as server:
        print(server.origin + "/#" + server.token, flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
