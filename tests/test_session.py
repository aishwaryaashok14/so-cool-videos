import sqlite3
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from test_studio import Studio, idea
from creative_memory import pilot
from session import open_studio, transact, version, forget, invalidate


class History(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def connect(self, **kw):
        studio = open_studio(self.root, kw.pop("creator", "me"), kw.pop("series", "food"), **kw)
        self.addCleanup(studio.db.close)
        return studio

    def test_legacy(self):
        with sqlite3.connect(self.root/"history.sqlite3") as db:
            db.execute("CREATE TABLE events(id INTEGER PRIMARY KEY,creator TEXT,series TEXT,reel TEXT,kind TEXT,recorded TEXT,data TEXT)")
            db.execute("""INSERT INTO events VALUES(1,'me','food','roll','feedback','2025-01-01','{"key":"pace","value":"slow","scope":"series","reason":"pause"}')""")
        db.close()
        s=self.connect()
        self.assertEqual("slow",s.context("other",[])["preferences"]["pace"]["value"])
        rev=s.board("roll",idea(),self.root/"one.html")["revision"]
        s.approve("roll",rev)
        self.assertEqual(self.connect().approved("roll")["brief"],idea()["brief"])
        self.assertEqual(0,pilot(s.events())["started"])
        self.assertEqual(1,len(list(self.root.glob("*.bak"))))

    def test_replay_race_and_scopes(self):
        s=self.connect()
        v=version(s,"one")
        def submit(_):
            other=Studio(self.root,"me","food")
            try:
                return transact(other,"one",v,"same",{"x":1},lambda: other.add("one","note",{}))
            finally:
                other.db.close()
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual([1,1],list(pool.map(submit, range(2))))
        self.assertEqual(1,len(list(s.events())))
        for op in ["different","same"]:
            with self.assertRaises(ValueError):
                transact(s,"one",v,op,{"x":2},lambda: None)
        with self.assertRaises(ValueError):
            transact(self.connect(series="travel"),"one",v,"same",{},lambda: None)
        self.assertEqual([],list(self.connect(creator="other").events()))
        invalidate(s)
        with self.assertRaises(ValueError):
            s.add("one","stale",{})

    def test_isolation_and_erasure(self):
        for kind in ("rehearsal","temporary","study"):
            s=self.connect(mode=kind)
            s.add("one","note",{})
        self.assertFalse((self.root/"history.sqlite3").exists())
        s=self.connect()
        ref=s.feedback("one","pace","slow","private","series")
        saved=sqlite3.connect(self.root/"saved")
        s.db.backup(saved)
        forget(s,"one",ref)
        self.assertFalse(s.context("next",[])["preferences"])
        saved.backup(s.db)
        saved.close()
        self.assertFalse(self.connect().context("next",[])["preferences"])

    def test_restore_before_removed_event_and_reject_non_integer(self):
        s=self.connect()
        s.add("one","note",{})
        saved=sqlite3.connect(self.root/"earlier")
        s.db.backup(saved)
        ref=s.feedback("one","pace","slow","private","series")
        with self.assertRaises(ValueError):
            forget(s,"one",float(ref))
        forget(s,"one",ref)
        saved.backup(s.db)
        saved.close()
        restored=self.connect()
        fresh=restored.add("new","note",{})
        self.assertGreater(fresh,ref)
        self.assertEqual(fresh,self.connect().latest("new","note")["id"])
