import tempfile
import unittest
from pathlib import Path
from core.store import UserStore
from core.improvement.policy import policy,change_policy
from core.improvement.evidence import Evidence
from core.improvement.observer import Observer
from core.improvement.budget import Budget,Selection,parse_selection
from core.improvement.development import Development
from core.improvement.presentation import plan,performance_view
from core.mission import Mission

def candidate():
    return {"kind":"formula","id":"sum-values","description":"Sum two values","tier":"quick","skills":[],"text":"","variables":["a","b"],"expression":"a+b","tests":[{"inputs":{"a":1,"b":2},"expected":3},{"inputs":{"a":0,"b":0},"expected":0}],"model":"auto","reasoning":"low"}

class ImprovementTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.s=UserStore(Path(tmp.name)/"state.sqlite3")
        self.o=Observer(self.s);self.d=Development(self.s)
    def test_passive_and_deduplication(self):
        self.assertEqual(policy(self.s).mode,"passive")
        for i in range(3):
            self.o.tool("p","terminal",str(i),"error")
            self.o.tool("p","terminal",str(i),"error")
        self.assertEqual(self.o.harvest("p"),1)
        self.assertEqual(self.o.harvest("p"),0)
        self.assertEqual(self.o.e.counts("p")[0]["occurrences"],3)
        pid=self.s.proposals("p")[0]["id"]
        self.d.reject("p",pid)
        self.o.tool("p","terminal","another","error")
        self.assertEqual(self.o.harvest("p"),0)
        self.assertEqual(self.s.proposals("p")[0]["state"],"rejected")
        self.assertEqual(self.s.proposals("other"),[])
        change_policy(self.s,"mode","off")
        self.o.tool("p","terminal","ignored","error")
        self.assertEqual(self.o.e.counts("p")[0]["occurrences"],4)
    def test_guardrails(self):
        with self.assertRaises(ValueError): change_policy(self.s,"mode","automatic")
        with self.assertRaises(ValueError): change_policy(self.s,"approval","policy")
        with self.assertRaises(ValueError): change_policy(self.s,"budget","-1")
        p=self.s.propose("p","user","Add sum formula")
        self.assertEqual(self.s.propose("p","user"," add   SUM formula "),p)
        def forbidden(*a): self.fail("Unexpected model call")
        for s in [Selection((p,),5000),Selection((p,),6000,True),Selection((p,p),5000,True),Selection((999,),5000,True)]:
            with self.assertRaises(ValueError): self.d.run("p",s,forbidden,forbidden)
        with self.assertRaises(ValueError): self.d.approve("p",p)
    def test_draft_and_approval(self):
        pid=self.s.propose("p","user","sum formula")
        calls=[]
        def gen(p,b):
            calls.append(b.reserve("generate","payload",100))
            b.settle({"total_tokens":100});return candidate()
        def review(p,c,b):
            calls.append(b.reserve("review","payload",100))
            b.settle({"total_tokens":100});return {"approved":True,"reason":"Verified"}
        result=self.d.run("p",Selection((pid,),5000,True),gen,review)
        self.assertEqual(result["calls"],2);self.assertEqual(result["observed"],200)
        self.assertEqual(result["results"][0]["state"],"draft")
        self.assertNotIn("sum-values",self.d.e.scripts())
        self.assertIn("DRAFT",plan(self.s,"p"))
        self.assertIn("sum-values",self.d.show_draft("p",pid)["candidate"]["id"])
        with self.assertRaises(ValueError): self.d.approve("other",pid)
        rev=self.d.approve("p",pid)
        self.assertEqual(self.d.e.run_formula("sum-values",{"a":2,"b":3}),5)
        self.d.e.rollback(rev)
        self.assertNotIn("sum-values",self.d.e.scripts())
    def test_budget_stop_and_missing_usage(self):
        b=Budget(500,2)
        cap=b.reserve("x","y",500)
        self.assertLess(cap,500)
        with self.assertRaises(ValueError): b.settle({"total_tokens":600})
        self.assertEqual(b.observed,600)
        self.assertFalse(b.unknown_usage)
        with self.assertRaises(ValueError): b.reserve("x","y",10)
        b=Budget(5000,2);b.reserve("x","y",100)
        with self.assertRaises(ValueError): b.settle(None)
        self.assertTrue(b.unknown_usage)
        self.assertTrue(b.stopped)
        with self.assertRaises(ValueError): b.reserve("x","y",100)
        p=self.s.propose("p","user","another sum")
        def gen(p,b):
            b.reserve("x","y",100)
            b.settle(None)
        def forbidden(*args): self.fail("Reviewer ran after missing usage")
        result=self.d.run("p",Selection((p,),5000,True),gen,forbidden)
        self.assertTrue(result["usage_incomplete"])
        self.assertNotIn(p,self.d.drafts("p"))
    def test_performance_observations_and_feedback(self):
        m=Mission("p","t","gpt-6.3-astra")
        m.children["child"]={"role":"reader","status":"completed"}
        m.record("child","r","gpt-6.2-sol",{"input_tokens":100,"output_tokens":20})
        m.extra_capabilities.add(("reader","research"))
        self.o.mission("project",m);self.o.mission("project",m)
        row=self.o.e.performance("project")[0]
        self.assertEqual(row["runs"],1);self.assertEqual(row["mean_tokens"],120)
        self.o.e.feedback("project",m.observation_id,"good")
        self.assertIn("good 1",performance_view(self.s,"project"))
        self.assertIn("Completion is not correctness",performance_view(self.s,"project"))
    def test_parse(self):
        self.assertEqual(parse_selection("Evolve EngOmar P01 P02 budget 5000 allow-soft"),Selection((1,2),5000,True))
        with self.assertRaises(ValueError): parse_selection("Evolve EngOmar P01 P01 budget 5000")
