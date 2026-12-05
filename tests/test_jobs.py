from test_studio import Studio, idea
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from render import demo_plan


class Approval(unittest.TestCase):
    def setUp(self):
        d=TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.s=Studio(Path(d.name),"me","series")
        self.addCleanup(self.s.db.close)

    def board(self,p):
        return self.s.board("r",p,self.s.root/"board.html")["revision"]

    def test_subject(self):
        p=idea()
        p["locks"]={"take":"one"}
        self.s.approve("r",self.board(p))
        p["directions"][1]["why"]="Another reason."
        p["seconds"]-=1
        self.board(p)
        self.assertEqual(self.s.approved("r")["script"],p["script"])
        p["locks"]["take"]="two"
        self.board(p)
        with self.assertRaises(ValueError):
            self.s.approved("r")

    def test_silent_and_legacy(self):
        p=demo_plan()
        old=self.board(p)
        self.s.add("r","approve",dict(revision=old))
        self.s.approved("r")
        p["seconds"]+=1
        self.board(p)
        with self.assertRaises(ValueError):
            self.s.approved("r")
        self.s.approve("r",self.board(p))
        self.board(demo_plan(True))
        with self.assertRaises(ValueError):
            self.s.approved("r")
