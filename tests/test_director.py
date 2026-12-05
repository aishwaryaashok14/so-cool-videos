from test_studio import Studio, idea
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import director


class Direct(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.s=Studio(Path(temp.name),"creator","story")
        self.addCleanup(self.s.db.close)
        self.plan=idea()
        self.r="bread"

    def act(self,action,**data):
        return director.act(self.s,self.r,dict(action=action,**data),director.state(self.s,self.r)["version"])

    def test_pending_frozen_offer_and_change(self):
        p=self.plan
        with patch.object(self.s,"context",side_effect=AssertionError("too early")):
            a=self.act("start",brief=p["brief"])
            self.assertEqual("awaiting_host",a["status"])
            with self.assertRaises(ValueError):
                self.act("draft",plan=p)
        self.act("freeze",plan=p)
        board=self.act("draft",plan=p)
        self.assertIsNone(board["presentation"])
        self.assertEqual("draft",board["status"])
        titles=[r["title"] for r in board["plan"]["directions"]]
        shown=self.act("present",offered=titles,label=titles[0])
        self.assertNotEqual(shown["version"],board["version"])
        with self.assertRaises(ValueError):
            director.act(self.s,self.r,dict(action="approve",revision=board["revision"]),board["version"])
        pending=self.act("decide",choice="picked",title=titles[1])
        self.assertEqual("awaiting_revision",pending["status"])
        with self.assertRaises(ValueError):
            self.act("approve",revision=board["revision"])
        p["chosen"]=p["draft_for"]=titles[1]
        p["script"]="A new script."
        revised=self.act("draft",plan=p)
        self.assertIsNone(revised["presentation"])
        self.assertEqual(titles[1],revised["plan"]["directions"][0]["title"])

    def test_read_only_brief_and_own(self):
        self.act("start",brief=self.plan["brief"],limit="draft")
        self.act("independent",words="My own idea")
        self.act("freeze",plan=self.plan)
        d=self.act("draft",plan=self.plan)
        with self.assertRaises(ValueError):
            self.act("approve",revision=d["revision"])

    def test_draft_only_cannot_be_bypassed_by_old_cli(self):
        p=self.plan
        self.act("start",brief=p["brief"],limit="draft")
        self.act("freeze",plan=p)
        d=self.act("draft",plan=p)
        with self.assertRaises(ValueError):
            self.s.approve(self.r,d["revision"])

    def test_temporary_typo_does_not_delete_another_project(self):
        import session
        import shutil
        s=session.open_studio(self.s.root,"creator","story","temporary")
        self.addCleanup(shutil.rmtree,s.root,True)
        self.addCleanup(s.db.close)
        director.act(s,"one",dict(action="start",brief="A leaf."),session.version(s,"one"))
        with self.assertRaises(ValueError):
            director.act(s,"typo",dict(action="cancel"),session.version(s,"typo"))
        self.assertEqual("awaiting_host",director.state(s,"one")["status"])

    def test_replay_cannot_restore_a_revoked_note(self):
        p=self.plan
        self.act("start",brief=p["brief"])
        with self.assertRaises(ValueError):
            director.context(self.s,self.r)
        path=self.s.root/"note"
        path.write_text("private text")
        payload=dict(action="material",spec=dict(id="note",kind="note",path=str(path),permission="reference"))
        expected=director.state(self.s,self.r)["version"]
        self.assertTrue(director.act(self.s,self.r,payload,expected,"one")["materials"]["available"])
        self.act("revoke",id="note")
        self.assertFalse(director.act(self.s,self.r,payload,expected,"one")["materials"]["available"])
        self.act("freeze",plan=p)
        self.assertIn("preferences",director.context(self.s,self.r))
        self.assertNotIn("private text",str(director.context(self.s,self.r)))
