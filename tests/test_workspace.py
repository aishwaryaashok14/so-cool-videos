"""Exercise the same loopback protocol as the browser, against actual studio records."""
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

from test_studio import idea
import director
import session
import workspace


class Workspace(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve() / "private"
        self.server = workspace.serve(self.root, "me", "food", port=0)
        self.addCleanup(self.server.server_close)
        thread = Thread(target=self.server.serve_forever, args=(.01,), daemon=True)
        thread.start()
        self.addCleanup(self.server.shutdown)

    def call(self, data=None, path="/api", **headers):
        conn = HTTPConnection(*self.server.server_address, timeout=5)
        self.addCleanup(conn.close)
        defaults = {"Origin": self.server.origin, "Authorization": "Bearer " + self.server.token,
                    "Content-Type": "application/json"}
        conn.request("POST" if data is not None else "GET", path,
                     json.dumps(data) if data is not None else None, {**defaults, **headers})
        response = conn.getresponse()
        raw = response.read()
        return response.status, response.headers, raw

    def api(self, action="status", expected=200, **data):
        code, headers, raw = self.call(dict(action=action, **data))
        self.assertEqual(code, expected, raw)
        self.assertEqual(headers["Cache-Control"], "no-store")
        return json.loads(raw)

    def start(self, memory=True, brief="Why does bread rise?"):
        return self.api("start", version=self.api()["version"], brief=brief, memory=memory)

    def test_private_before_any_read_and_stale_scope_after_switch(self):
        current = self.start(memory=False)
        self.assertFalse(self.root.exists())
        self.assertEqual(current["mode"], "temporary")
        temp = session.open_studio(self.root, "me", "food", "temporary", current["branch"])
        self.addCleanup(shutil.rmtree, temp.root, True)
        self.addCleanup(temp.db.close)
        self.assertEqual(director.state(temp, current["reel"])["version"], current["version"])
        clean = self.api("new", version=current["version"])
        self.assertEqual(clean["status"], "empty")
        self.api("start", version=current["version"], memory=True, brief="Stale", expected=409)
        self.assertFalse(self.root.exists())

    def test_authentication_allowlist_and_expiry(self):
        for headers in ({"Host": "attacker.test"}, {"Origin": "null"},
                        {"Origin": "https://attacker.test"}, {"Authorization": ""}):
            self.assertEqual(403, self.call({"action": "status"}, **headers)[0])
        for path in ("/../history.sqlite3", "/media/../../secret", "/api?reel=other"):
            self.assertEqual(404, self.call(path=path)[0])
        for data in ({"action": "draft", "plan": {}}, {"action": "queue", "file": "/etc/passwd"},
                     {"action": "status", "reel": "other"}, {"action": "status", "mode": "study"},
                     {"action": "start", "brief": "x", "memory": "false", "version": self.api()["version"]}):
            self.assertEqual(self.call(data)[0], 400)
        self.assertFalse(self.root.exists())
        self.server.expires = 0
        self.api(expected=403)

    def test_text_only_and_epoch_rotation(self):
        markup = '</script><img src=x onerror="alert(1)">'
        current = self.start(brief=markup)
        self.assertEqual(self.api()["brief"]["brief"], markup)
        code, headers, html = self.call(path="/")
        self.assertEqual(code, 200)
        self.assertNotIn(markup.encode(), html)
        self.assertNotIn(b"innerHTML", html)
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        s = session.open_studio(self.root, "me", "food")
        self.addCleanup(s.db.close)
        private = self.api("private", version=current["version"])
        self.assertEqual((private["mode"], private["status"]), ("temporary", "empty"))
        with self.assertRaises(ValueError):
            session.version(s, current["reel"])

    def test_research_requires_session_and_freeze_and_does_not_log_an_offer(self):
        current=self.start()
        reel=current["reel"]
        code,headers,html=self.call(path="/research")
        self.assertEqual(code,200)
        self.assertIn("frame-ancestors 'none'",headers["Content-Security-Policy"])
        self.assertNotIn(b"Why does bread rise?",html)
        self.assertNotIn(b"innerHTML",html)
        self.assertNotIn(b"@NONCE@",html)
        self.assertEqual(self.call(dict(action="research"),Authorization="")[0],403)
        self.api("research",version=current["version"],expected=400)
        s=session.open_studio(self.root,"me","food")
        self.addCleanup(s.db.close)
        for action in ("freeze","draft"):
            director.act(s,reel,dict(action=action,plan=idea()),session.version(s,reel))
        d=self.api()
        self.assertTrue(d["can_research"])
        self.api("research",version=current["version"],expected=409)
        self.api("reflect",version=d["version"],board=d["board"],recognition=True,expected=400)
        saved=self.api("reflect",version=d["version"],board=d["board"],freedom=4)
        report=self.api("research",version=saved["version"])
        self.assertEqual(report["freedom"],dict(n=1,mean=4))
        self.assertEqual(report["counts"]["shown"],0)
        self.assertEqual(self.api()["version"],saved["version"])
        self.assertNotIn(str(self.root),json.dumps(report))
        self.assertIsNone(self.api()["presentation"])

    def test_model_handoff_is_local_approved_scoped_and_read_only(self):
        from render import demo_plan
        p=demo_plan()
        current=self.start(brief=p["brief"])
        reel=current["reel"]
        code,headers,body=self.call(path="/handoff")
        self.assertEqual(code,200)
        self.assertNotIn(b"@DATA@",body)
        self.assertNotIn(b"innerHTML",body)
        self.assertIn("connect-src 'self'",headers["Content-Security-Policy"])
        self.assertNotIn(p["brief"].encode(),body)
        self.assertEqual(self.call(dict(action="handoff",target="spec"),Authorization="")[0],403)
        self.api("handoff",target="bundle",version=current["version"],expected=400)
        s=session.open_studio(self.root,"me","food")
        self.addCleanup(s.db.close)
        p["locks"]=dict(local_path="/private/studio",voice_id="private_voice")
        p["visual_policy"]=dict(must=["Preserve the pot."],avoid=["Dish"])
        for action in ("freeze","draft"):
            director.act(s,reel,dict(action=action,plan=p),session.version(s,reel))
        d=self.api()
        self.assertEqual(d["plan"]["visual_policy"],p["visual_policy"])
        self.api("handoff",version=d["version"],target="runway",expected=400)
        a=self.api("approve",revision=d["revision"],version=d["version"])
        self.api("handoff",version=d["version"],target="spec",expected=409)
        bundle=self.api("handoff",version=a["version"],target="bundle")
        self.assertEqual(bundle["spec"]["id"],bundle["packets"]["veo"]["spec"])
        self.assertNotIn("private_voice",json.dumps(bundle))
        self.assertNotIn("/private/studio",json.dumps(bundle))
        self.assertEqual(self.api()["version"],a["version"])
        self.api("handoff",version=a["version"],target="submit",expected=400)
        self.assertEqual(self.api()["status"],"approved")

    def test_chat_roundtrip_and_stale_approval(self):
        p = idea()
        reel = self.start()["reel"]
        s = session.open_studio(self.root, "me", "food")
        self.addCleanup(s.db.close)
        def host(action, **fields):
            return director.act(s, reel, dict(action=action, **fields), session.version(s, reel))
        host("freeze", plan=p)
        p["directions"][0]["private_note"] = "unrelated personal note"
        p["locks"]=dict(voice_id="voice-under-review",model="demo",take_number=3,local_path="/hidden")
        host("draft", plan=p)
        snap = self.api()
        self.assertNotIn("unrelated personal note", json.dumps(snap))
        self.assertIsNone(self.api()["presentation"])
        titles = [r["title"] for r in snap["plan"]["directions"]]
        self.assertEqual(snap["plan"]["locks"],dict(voice_id="voice-under-review",model="demo",take_number=3))
        host("present",offered=titles[:1],label=None)
        partial=self.api()
        self.assertEqual(partial["offer"],dict(offered=titles[:1],label=None))
        shown = self.api("present", offered=titles, label=titles[0], version=partial["version"])
        self.assertEqual(self.api()["offer"],dict(offered=titles,label=titles[0]))
        self.assertEqual(self.api()["presentation"], shown["presentation"])
        edited = self.api("edit", version=shown["version"], script="New spoken words.",
                          beats=[b["action"] for b in snap["plan"]["directions"][0]["beats"]])
        self.assertEqual(director.state(s, reel)["revision"], edited["revision"])
        self.assertEqual(director.state(s, reel)["plan"]["script"], "New spoken words.")
        self.api("approve", revision=shown["revision"], version=shown["version"], expected=409)
        approved = self.api("approve", revision=edited["revision"], version=edited["version"])
        self.assertEqual(approved["status"], "approved")
        self.assertEqual(self.api()["version"], session.version(s, reel))
        session.invalidate(s)
        self.api(expected=403)

    def test_media_by_capability_only_and_digest_checked(self):
        self.start()
        (self.root / "jobs").mkdir(exist_ok=True)
        film = self.root / "jobs" / "preview.mp4"
        film.write_bytes(b"0123456789")
        record = {"id": 42, "export": str(film), "digest": sha256(film.read_bytes()).hexdigest()}
        real = director.state
        with patch.object(director, "state", lambda s, r: dict(real(s, r), cuts=[record])):
            snap = self.api()
            self.assertNotIn(str(film), json.dumps(snap))
            url = snap["cuts"][0]["media"]
            code, headers, raw = self.call(path=url, Range="bytes=2-5", Authorization="")
            self.assertEqual((code, headers["Content-Range"], raw), (206, "bytes 2-5/10", b"2345"))
            self.assertEqual(self.call(path=url, Range="bytes=-2")[2], b"89")
            self.assertEqual(self.call(path=url, Range="bytes=10-")[0], 416)
            self.assertEqual(self.call(path=url, Origin="https://attacker.test")[0], 403)
            self.assertNotEqual(self.call(path=url+"x")[0], 200)
            film.write_bytes(b"not the approved cut")
            self.assertEqual(self.call(path=url)[0], 404)
            film.unlink()
            film.symlink_to(self.root / "history.sqlite3")
            self.assertEqual(self.call(path=url)[0], 404)

    def test_aliased_temporary_root_preserves_verified_video(self):
        alias = self.root.parent/"tmp-alias"
        alias.symlink_to(self.root.parent, target_is_directory=True)
        with patch("session.tempfile.gettempdir",return_value=str(alias)):
            first = self.start(memory=False)
            with self.server.studio() as s:
                self.addCleanup(shutil.rmtree,s.root,True)
                path=s.root/"jobs"/"preview.mp4"
                path.parent.mkdir()
                path.write_bytes(b"movie")
                s.add(first["reel"],"finish",{"export":str(path),"digest":sha256(b"movie").hexdigest()})
            media=self.api()["cuts"][0]["media"]
            self.assertEqual(b"movie",self.call(path=media)[2])
            original=path.with_suffix(".copy")
            path.rename(original)
            path.symlink_to(original)
            self.assertEqual(404,self.call(path=media)[0])
