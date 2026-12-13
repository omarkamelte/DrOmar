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
        handle(self.store,"p","session","good -DrOmar")
        reopened=UserStore(self.path)
        self.assertIn("75 tokens",handle(reopened,"p","session","usage"))
        self.assertIn("Satisfaction 100.0%",handle(reopened,"p","session","agent perf -DrOmar"))
    def test_duplicate_receipts_same_task(self):
        m=self.mission()
        for _ in range(5):self.ledger.api(m,"session","r","openai-codex","gpt-6.3-astra",{"total_tokens":75})
        with self.store.db() as db:self.assertEqual(usage(db,"p")["total"],75)
    def test_mission_vote_does_not_rate_agent(self):
        m=self.mission();self.ledger.finish(m)
        handle(self.store,"p","session","vbad")
        self.assertIn("Not rated",handle(self.store,"p","session","agent perf -DrOmar"))
    def test_off_disables_auto_suggestions_not_explicit_feedback(self):
        change_policy(self.store,"mode","off")
        m=self.mission();self.ledger.finish(m)
        self.assertIn("Vote saved",handle(self.store,"p","session","bad -DrOmar"))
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

    def test_marked_names_and_explicit_legacy(self):
        m=self.mission();self.ledger.finish(m)
        self.assertIn("Vote saved",handle(self.store,"p","session","good ـDrOmar"))
        self.assertIsNone(handle(self.store,"p","session","good Reader"))
        self.assertIn("Unknown",handle(self.store,"p","session","good -Nobody"))
        self.assertIn("history preserved",handle(self.store,"p","session","rename -Reader علي"))
        self.assertIn("علي",handle(self.store,"p","session","agent perf ـعلي"))
        self.assertIn("علي",handle(self.store,"p","session","agent perf Reader",explicit=True))
        from core.config import Config
        self.store.confirm_catalog("openai-codex",["gpt-6.2-sol"])
        self.assertIn("saved",Config(self.store).handle("p","setmodel ـعلي sol"))
        from core.performance.aliases import references
        self.assertEqual(references(self.store.agents(),"Let -علي read and ـReviewer review"),["reader","reviewer"])
    def test_split_receipts_and_conflicts(self):
        m=self.mission()
        for data in [{"input_tokens":70},{"output_tokens":5},{"input_tokens":99},{"total_tokens":75,"cached_tokens":50}]:
            m.record("session","r","gpt-6.3-astra",data)
            self.ledger.api(m,"session","r","openai-codex","gpt-6.3-astra",data)
        self.ledger.finish(m)
        with self.store.db() as db:
            u=usage(db,"p");self.assertEqual(u["total"],75);self.assertEqual(u["calls"],1)
            self.assertEqual(u["measured"],1);self.assertEqual(u["conflicts"],1)
        self.assertIn("75 tokens",m.summary())
        self.assertIn("conflicting fields",handle(self.store,"p","session","usage"))
    def test_late_receipt_after_restart(self):
        m=self.mission()
        self.ledger.api(m,"session","r","openai-codex","gpt-6.3-astra",{"input_tokens":70})
        self.ledger.finish(m)
        reopened=Ledger(UserStore(self.path))
        self.assertFalse(reopened.recover_receipt("session","unknown","r","openai-codex","gpt-6.3-astra",{"output_tokens":5}))
        self.assertTrue(reopened.recover_receipt("session","turn","r","openai-codex","gpt-6.3-astra",{"output_tokens":5}))
        self.assertIn("75 tokens",handle(self.store,"p","session","usage"))
    def test_missing_delegation_metadata_not_guessed(self):
        ms=Missions();m=ms.begin("p","t","gpt-6.3-astra")
        m.background_ids.add("a")
        self.assertIsNot(ms.begin("p","t2","gpt-6.3-astra",continuation=True),m)
        self.assertEqual(m.background_ids,{"a"})
        self.assertIs(ms.begin("p","t3","gpt-6.3-astra",continuation=True,origin_turn="t"),m)
    def test_child_id_collision_not_reassigned(self):
        ms=Missions();a=ms.begin("p","a","gpt-6.3-astra")
        ms.start_child("p","a","child","goal","leaf")
        b=ms.begin("p","b","gpt-6.3-astra")
        ms.start_child("p","b","child","goal","leaf")
        self.assertIs(ms.by_child["child"],a)
        self.assertNotIn("child",b.children)
    def test_10000_receipts_stress(self):
        m=self.mission()
        for i in range(10000):
            self.ledger.api(m,"session",str(i),"openai-codex","gpt-6.3-astra",{"input_tokens":2,"output_tokens":1})
        for i in range(100):
            self.ledger.api(m,"session",str(i),"openai-codex","gpt-6.3-astra",{"input_tokens":2,"output_tokens":1})
        self.ledger.finish(m)
        with UserStore(self.path).db() as db:
            u=usage(db,"p")
            self.assertEqual((u["calls"],u["measured"],u["total"]),(10000,10000,30000))

    def test_live_receipt_split_summary(self):
        m=self.mission()
        data={"input_tokens":4943,"output_tokens":163,"cached_tokens":16512,"reasoning_tokens":36,"total_tokens":21618}
        m.record("session","r","gpt-6.2-sol",data)
        self.ledger.api(m,"session","r","openai-codex","gpt-6.2-sol",data)
        self.ledger.finish(m)
        for report in [m.summary(),handle(self.store,"p","session","usage"),handle(self.store,"p","session","agent perf -DrOmar")]:
            self.assertIn("21,618 tokens",report)
            self.assertIn("In 4,943 | Out 163 | Cache 16,512",report)
