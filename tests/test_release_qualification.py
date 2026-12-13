"""Additional release qualification; no external API calls."""
import tempfile
import unittest
from pathlib import Path
from core.store import UserStore
from core.mission import Mission,Missions
from core.performance.ledger import Ledger
from core.performance.commands import handle
from core.performance.metrics import usage
from core.improvement.policy import change_policy

class QualificationTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/"state.sqlite3";self.store=UserStore(self.path);self.ledger=Ledger(self.store)
    def mission(self):
        m=Mission("session","turn","gpt-6.3-astra");m.project="p";self.ledger.begin(m)
        return m
    def test_restart_retains_votes_and_usage(self):
        m=self.mission()
        self.ledger.api(m,"session","r","openai-codex","gpt-6.3-astra",{"total_tokens":75})
        self.ledger.finish(m)
        handle(self.store,"p","session","good DrOmar")
        reopened=UserStore(self.path)
        self.assertIn("75 tokens",handle(reopened,"p","session","usage"))
        self.assertIn("Satisfaction 100.0%",handle(reopened,"p","session","agent perf DrOmar"))
    def test_duplicate_receipts_same_task(self):
        m=self.mission()
        for _ in range(5):self.ledger.api(m,"session","r","openai-codex","gpt-6.3-astra",{"total_tokens":75})
        with self.store.db() as db:self.assertEqual(usage(db,"p")["total"],75)
    def test_mission_vote_does_not_rate_agent(self):
        m=self.mission();self.ledger.finish(m)
        handle(self.store,"p","session","vbad")
        self.assertIn("Not rated",handle(self.store,"p","session","agent perf DrOmar"))
    def test_off_disables_auto_suggestions_not_explicit_feedback(self):
        change_policy(self.store,"mode","off")
        m=self.mission();self.ledger.finish(m)
        self.assertIn("Vote saved",handle(self.store,"p","session","bad DrOmar"))
        self.assertEqual(self.store.proposals("p"),[])
    def test_ordinary_english_not_intercepted(self):
        for message in ["Good morning, please explain the architecture","Rename the variable in the controller","Suggest three approaches to testing","Usage of a Python context manager"]:
            with self.subTest(message=message):self.assertIsNone(handle(self.store,"p","session",message))
    def test_late_usage_enriches_original_receipt(self):
        m=self.mission()
        self.ledger.api(m,"session","r","openai-codex","gpt-6.3-astra",None)
        self.ledger.api(m,"session","r","openai-codex","gpt-6.3-astra",{"total_tokens":75})
        with self.store.db() as db:self.assertEqual(usage(db,"p")["total"],75)
    def test_unknown_delegation_id_does_not_resume_unrelated_mission(self):
        ms=Missions();m=ms.begin("session","first","gpt-6.3-astra")
        m.background_ids.add("real")
        other=ms.begin("session","second","gpt-6.3-astra",continuation=True,delegation_id="different")
        self.assertIsNot(other,m)
        self.assertIn("real",m.background_ids)
    def test_partial_usage_summary_and_ledger_agree(self):
        m=self.mission();data={"input_tokens":75}
        m.record("session","r","gpt-6.3-astra",data)
        self.ledger.api(m,"session","r","openai-codex","gpt-6.3-astra",data)
        self.ledger.finish(m,"partial")
        self.assertIn("75",m.summary())
        self.assertIn("75 tokens",handle(self.store,"p","session","usage"))
