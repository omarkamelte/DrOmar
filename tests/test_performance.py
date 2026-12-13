import tempfile
import unittest
from pathlib import Path
from core.store import UserStore
from core.mission import Mission
from core.performance.ledger import Ledger,breakdown
from core.performance.commands import handle
from core.performance.analyzer import analyze
from core.performance.metrics import usage,votes
from core.improvement.policy import change_policy
from core.config import Config
from core.ui.panels import render,frame

class PerformanceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.s=UserStore(Path(t.name)/"state.sqlite3");self.l=Ledger(self.s)
    def mission(self,project="p",tokens=120):
        m=Mission("session","turn","gpt-6.3-astra",effort="low")
        m.project=project;self.l.begin(m)
        m.children["child"]={"name":"Reader","role":"reader","status":"completed"}
        self.l.child(m,"child")
        self.l.api(m,"session","parent","openai-codex","gpt-6.3-astra",{"input_tokens":50,"output_tokens":10},1,"low")
        data={"input_tokens":tokens-20,"output_tokens":20,"total_tokens":tokens,"input_tokens_details":{"cached_tokens":10},"output_tokens_details":{"reasoning_tokens":5}}
        self.l.api(m,"child","request","openai-codex","gpt-6.1-terra",data,0.5,"low")
        self.l.api(m,"child","request","openai-codex","gpt-6.1-terra",data,0.5,"low")
        self.l.skill(m,"child","research","load");self.l.skill(m,"child","research","load")
        self.l.finish(m)
        return m
    def cmd(self,text,project="p",session="session"):
        return handle(self.s,project,session,text,lambda s:s.replace("SECRET","[redacted]"))
    def test_usage_feedback_aliases(self):
        m=self.mission()
        self.assertIn("180 tokens",self.cmd("usage"))
        self.assertIn("Cached 10",self.cmd("usage #"+str(m.ledger_id)+" calls"))
        self.assertIn("Reasoning 5",self.cmd("usage #"+str(m.ledger_id)+" calls"))
        self.assertIn("Vote saved",self.cmd("good"))
        self.assertIn("Vote saved",self.cmd("bad -Reader SECRET"))
        self.assertIn("Vote saved",self.cmd("vgood skill -research"))
        self.assertIn("history preserved",self.cmd("rename -Reader Ali"))
        self.assertIn("Ali (Reader)",self.cmd("agent perf -Ali"))
        self.assertIn("120 tokens",self.cmd("agent perf -Reader"))
        self.assertIn("Vote saved",self.cmd("vgood -Ali corrected"))
        self.assertIn("Name already in use",self.cmd("rename -Reviewer Ali"))
        self.assertIn("Reserved name",self.cmd("rename -Reviewer task"))
        self.assertIn("saved",self.cmd("suggest -Ali improve reading"))
        self.assertIn("improve reading",self.cmd("suggestions -Ali"))
        self.assertIn("improve reading",self.cmd("agent perf -Ali detail"))
        self.assertIn("original",self.cmd("resetname -Ali").lower())
        self.assertIn("history preserved",self.cmd("rename -Reader علي"))
        self.assertIn("علي",self.cmd("agent perf -Reader"))
        with self.s.db() as db:
            self.assertEqual(votes(db,"p","mission","mission"),{1:1})
            self.assertEqual(votes(db,"p","agent","reader"),{2:1})
            self.assertEqual(votes(db,"p","skill","research"),{2:1})
            self.assertEqual(usage(db,"p")["total"],180)
            task=db.execute("SELECT id FROM eo_task_runs WHERE agent='reader'").fetchone()[0]
            self.assertEqual(db.execute("SELECT COUNT(*) FROM eo_skill_usage").fetchone()[0],1)
        self.assertIn("Vote saved",self.cmd(f"bad task {task}"))
        self.assertIn("Task-specific votes:",self.cmd("agent perf -Reader detail"))
        self.assertIn("Unknown completed task",self.cmd(f"good task {task}",project="other"))
        self.assertIn("did not participate",self.cmd("bad -Architect"))
        self.assertIn("not recorded",self.cmd("bad skill -validation"))
        self.assertIn("Unknown mission",self.cmd("usage #"+str(m.ledger_id),project="other"))
    def test_automatic_suggestions_and_off(self):
        for i in range(3):
            self.mission();self.cmd("bad skill -research")
        self.assertIn("negative direct ratings",self.cmd("suggestions skill -research"))
        self.assertEqual(analyze(self.s,"p"),0)
        self.assertEqual(len(self.s.proposals("p")),1)
        c=Config(self.s);self.assertIn("saved",c.handle("p","set perf minimum_votes 3"))
        # Distinct user mission votes; not three votes on one request.
        for i in range(3):
            self.mission();self.cmd("vbad -Reader")
        self.assertIn("low direct satisfaction",self.cmd("suggestions -Reader"))
        change_policy(self.s,"mode","off")
        self.assertEqual(analyze(self.s,"p"),0)
    def test_aux_and_partial(self):
        self.mission()
        aux=self.l.start_aux("p","session","aux")
        self.l.aux_call(aux,"reviewer","a","openai-codex","gpt-6.3-astra",{"total_tokens":200},1,"completed")
        self.l.aux_call(aux,"capability-developer","b","openai-codex","gpt-6.2-sol",None,1,"failed")
        self.l.finish_aux(aux,"partial")
        self.assertIn("380 tokens",self.cmd("usage all"))
        self.assertIn("3/4 calls measured",self.cmd("usage all"))
        self.assertIn("200 tokens",self.cmd(f"usage #{aux} calls"))
        self.assertIn("evolution",self.cmd("usage all detail"))
        self.assertEqual(breakdown({"prompt_tokens":100,"completion_tokens":20,"prompt_tokens_details":{"cached_tokens":10},"completion_tokens_details":{"reasoning_tokens":5}}),(100,20,10,5,120))
        self.assertEqual(breakdown(None),(None,None,None,None,None))
    def test_icons_and_palette(self):
        text=frame("Feedback",["👍 good","😡 vbad"])
        self.assertEqual(render(text),text)
        self.assertIn("\x1b[38;2;",render(text,"ansi"))
        self.assertNotIn("\x1b[31m",render(text+"\x1b[31m","ansi"))

    def test_compact_reports_and_detail(self):
        m=self.mission()
        short=self.cmd("agent perf -Reader")
        self.assertIn("In 100 | Out 20 | Cache 10",short)
        self.assertNotIn("Model history (reported)",short)
        self.assertIn("Model history (reported)",self.cmd("agent perf -Reader detail"))
        self.assertNotIn("Task references",self.cmd("usage"))
        self.assertIn("Task references",self.cmd("usage #"+str(m.ledger_id)+" calls"))
        self.assertNotIn("Recent missions",self.cmd("usage all"))
        self.assertIn("Recent missions",self.cmd("usage all detail"))
