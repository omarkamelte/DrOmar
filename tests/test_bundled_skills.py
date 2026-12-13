import tempfile
import unittest
from pathlib import Path
from core.routing import roles
from core.store import UserStore, SKILLS
from core.config import Config

ROOT=Path(__file__).resolve().parents[1]
EXPECTED={"architecture-governance","architecture-reviewer","motion-designer","improve-codebase-architecture","principal-engineering","seo-audit","solution-architect","engineering-workflow","validation","research"}

class BundledSkillsTests(unittest.TestCase):
    def test_registry_and_files(self):
        self.assertTrue(EXPECTED <= set(SKILLS))
        for r in roles():
            self.assertEqual(r["reasoning"],"low")
            self.assertTrue(set(r["skills"]) <= set(SKILLS))
        for name in EXPECTED:
            p=ROOT/"skills"/name/"SKILL.md"
            self.assertTrue(p.is_file())
            self.assertIn("name: "+name,p.read_text(encoding="utf-8"))
        self.assertTrue((ROOT/"skills"/"seo-audit"/"LICENSE").is_file())
        self.assertTrue((ROOT/"skills"/"motion-designer"/"references"/"motion-patterns.md").is_file())
    def test_config_access_and_disable(self):
        with tempfile.TemporaryDirectory() as td:
            s=UserStore(Path(td)/"state.sqlite3"); c=Config(s)
            self.assertTrue(EXPECTED <= set(s.skill_ids()))
            self.assertIn("architecture-governance",c.roster())
            self.assertIn("architecture-governance",c.handle("p","show skill architecture-governance"))
            c.handle("p","disable skill architecture-governance")
            self.assertNotIn("architecture-governance",c.roster())
            c.handle("p","enable skill architecture-governance")
            self.assertIn("architecture-governance",c.roster())
    def test_manifest_declarations(self):
        manifest=(ROOT/"plugin.yaml").read_text(encoding="utf-8")
        self.assertIn("provides_tools:",manifest)
        self.assertIn("provides_hooks:",manifest)
        for name in ("engomar_calculate","engomar_evolve","engomar_propose","engomar_skill","pre_llm_call","pre_tool_call","post_api_request","post_llm_call"):
            self.assertIn("  - "+name,manifest)
