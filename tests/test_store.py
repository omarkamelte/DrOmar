import tempfile
import unittest
from pathlib import Path
from core.store import UserStore
from core.config import Config

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"state.sqlite3"
        self.s=UserStore(self.path)
        self.c=Config(self.s,supported=lambda p,m:("low","medium","high"))
    def test_catalog_and_override(self):
        self.c.handle("p","confirm models openai-codex gpt-6.2-sol")
        self.c.handle("p","set backend model gpt-6.2-sol")
        self.c.handle("p","set backend reasoning high")
        self.c.handle("p","disable agent frontend")
        a=UserStore(self.path).agents()
        self.assertEqual(a["backend"]["reasoning"],"high")
        self.assertEqual(a["backend"]["model"],"gpt-6.2-sol")
        self.assertFalse(a["frontend"]["enabled"])
        self.assertEqual(a["architect"]["reasoning"],"low")
    def test_reject_invalid_changes(self):
        self.assertIn("No configuration changed",self.c.handle("p","confirm models anthropic claude"))
        self.assertIn("No configuration changed",self.c.handle("p","set backend model gpt-6.2-sol"))
        self.assertIn("No configuration changed",self.c.handle("p","disable agent principal-engineer"))
        self.assertTrue(self.s.agents()["principal-engineer"]["enabled"])
    def test_proposal_memory_scope(self):
        self.c.handle("p","propose add specialist")
        self.c.handle("p","remember private project note")
        self.assertEqual(len(self.s.proposals("p")),1)
        self.assertEqual(self.s.proposals("other"),[])
        self.assertEqual(self.s.knowledge("other"),[])
        self.assertEqual(self.s.knowledge("p"),["private project note"])
    def test_disable_skill(self):
        self.c.handle("p","disable skill validation")
        self.assertIn("validation",self.s.disabled_skills())
        self.c.handle("p","enable skill validation")
        self.assertNotIn("validation",self.s.disabled_skills())
    def test_metric_idempotent(self):
        for _ in range(2): self.s.record("p","req1","openai","gpt-6.2-sol",{"input_tokens":10,"output_tokens":2},.2)
        self.assertEqual(self.s.metrics("p")[0]["calls"],1)
        self.assertEqual(self.s.metrics("p")[0]["input"],10)
        self.assertEqual(self.s.metrics("other"),[])
