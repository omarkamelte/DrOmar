import tempfile
import unittest
from pathlib import Path
from core.store import UserStore
from core.evolution import Evolution
from core.formula import validate_formula,calculate,BUILTIN

def candidate(kind="formula",aid="joint-prob"):
    return {"kind":kind,"id":aid,"description":"Joint probability","tier":"standard","skills":[],"text":"Use validated arithmetic.","variables":["p","q"],"expression":"p*q","tests":[{"inputs":{"p":0.5,"q":0.5},"expected":0.25},{"inputs":{"p":0,"q":1},"expected":0}],"model":"auto","reasoning":"low"}

class EvolutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.s=UserStore(Path(self.tmp.name)/"state.sqlite3");self.e=Evolution(self.s)
    def test_formula_and_rollback(self):
        self.s.propose("p","user","calculate joint probability")
        report=self.e.run("p",lambda p:candidate(),lambda p,c:{"approved":True,"reason":"checked"})
        self.assertEqual(report[0]["state"],"applied")
        self.assertAlmostEqual(self.e.run_formula("joint-prob",{"p":0.5,"q":0.4}),0.2)
        self.e.rollback(report[0]["revision"])
        self.assertNotIn("joint-prob",self.e.scripts())
        self.assertEqual(self.s.proposals("p")[0]["state"],"pending")
    def test_reject_unsafe_and_bad_tests(self):
        self.s.propose("p","agent","unsafe expression")
        c=candidate();c["expression"]="__import__('os').system('x')"
        self.assertEqual(self.e.run("p",lambda p:c,lambda p,c:{"approved":True,"reason":"checked"})[0]["state"],"pending")
        self.assertNotIn("joint-prob",self.e.scripts())
    def test_reviewer_refusal(self):
        self.s.propose("p","user","new skill")
        self.assertEqual(self.e.run("p",lambda p:candidate("skill","safe-skill"),lambda p,c:{"approved":False,"reason":"not useful"})[0]["state"],"pending")
        self.assertNotIn("safe-skill",self.s.skill_ids())
    def test_agent_low_and_project_scope(self):
        self.s.propose("p","user","new agent")
        self.assertEqual(self.e.run("other",lambda p:candidate(),lambda p,c:{"approved":True,"reason":"ok"}),[])
        self.e.run("p",lambda p:candidate("agent","statistics-helper"),lambda p,c:{"approved":True,"reason":"ok"})
        self.assertEqual(self.s.agents()["statistics-helper"]["reasoning"],"low")
    def test_grant_once(self):
        self.assertFalse(self.e.consume("s","p"))
        self.e.authorize("s","p")
        self.assertFalse(self.e.consume("s","other"))
        self.assertTrue(self.e.consume("s","p"))
        self.assertFalse(self.e.consume("s","p"))
    def test_builtins(self):
        for v in BUILTIN.values(): validate_formula(v)
        self.assertAlmostEqual(self.e.run_formula("binomial-pmf",{"n":4,"k":2,"p":0.5}),.375)
    def test_user_pin_not_changed(self):
        self.s.confirm_catalog("openai-codex",["gpt-6.2-sol"])
        self.s.update_agent("backend",model="gpt-6.2-sol")
        self.s.propose("p","user","tune backend")
        c=candidate("tune","backend"); c["model"]="gpt-6.2-sol"
        self.assertEqual(self.e.run("p",lambda p:c,lambda p,c:{"approved":True,"reason":"ok"})[0]["state"],"pending")
