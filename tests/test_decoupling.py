import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core.config import Config
from core.capabilities import Capabilities
from core.store import UserStore
from core.routing import roles
from core.evolution import Evolution

ROOT=Path(__file__).resolve().parents[1]
class DecouplingTests(unittest.TestCase):
    def test_independent_registries(self):
        agents=json.loads((ROOT/"registry"/"agents.json").read_text())
        ids={a["id"] for a in agents}
        self.assertEqual(len(ids),17)
        self.assertEqual(len({a["name"] for a in agents}),17)
        self.assertTrue({"Developer","Researcher","Reader","WebSearcher","ToolOperator"}<={a["name"] for a in agents})
        for a in agents: self.assertFalse({"model","skills","reasoning","tier"}&a.keys())
        self.assertEqual(set(json.loads((ROOT/"registry"/"skill-bindings.json").read_text())),ids)
        self.assertTrue(all(r["reasoning"]=="low" for r in roles()))
    def test_dashboard_does_not_read_skill_bodies(self):
        with tempfile.TemporaryDirectory() as td:
            store=UserStore(Path(td)/"state.sqlite3")
            store.confirm_catalog("openai-codex",["gpt-6-luna","gpt-6.2-sol","gpt-6.3-astra"])
            config=Config(store,project="p")
            with patch.object(store,"skill_detail",side_effect=AssertionError("body read")):
                overview=config.overview()
                for label in ("Reader","WebSearcher","ToolOperator","gpt-6-luna","show scripts","show skills"):
                    self.assertIn(label,overview)
                full=config.handle("p","show all")
                for label in ("independent-events","backup-state","seo-audit"): self.assertIn(label,full)
            config.handle("p","disable agent WebSearcher")
            self.assertFalse(store.agents()["web-searcher"]["enabled"])
            config.handle("p","set Reader model gpt-6-luna")
            self.assertEqual(store.agents()["reader"]["model"],"gpt-6-luna")
            config.handle("p","disable script binomial-pmf")
            self.assertNotIn("binomial-pmf",[r["id"] for r in Capabilities(store).query("scripts")])
            with self.assertRaises(ValueError): Evolution(store).run_formula("binomial-pmf",{"n":4,"k":2,"p":.5})
