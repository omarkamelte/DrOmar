import tempfile
import unittest
from pathlib import Path
from core.project_skills import catalog, read_skill, role_skills
from core.store import UserStore, project_id
from core.config import Config

class ProjectSkillsTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/"repo"; self.root.mkdir()
        (self.root/".git").mkdir()
        self.other=Path(tmp.name)/"other";self.other.mkdir()
        self.store=UserStore(Path(tmp.name)/"state.sqlite3")
        for name in ("solution-architect","principal-engineering","ui-motion-designer","seo-audit","architecture-reviewer","improve-codebase-architecture","platform-architecture-governance"):
            path=self.root/".agents"/"skills"/name;path.mkdir(parents=True)
            (path/"SKILL.md").write_text("---\nname: "+name+"\ndescription: Test\n---\nPRIVATE FIXTURE",encoding="utf-8")
    def test_discovery_scope_and_roles(self):
        entries=catalog(self.root)
        self.assertEqual(len(entries),7)
        self.assertIn("solution-architect",role_skills(entries,"architect"))
        self.assertIn("ui-motion-designer",role_skills(entries,"frontend"))
        self.assertIn("seo-audit",role_skills(entries,"researcher"))
        self.assertEqual(catalog(self.other),{})
        self.assertIn("PRIVATE FIXTURE",read_skill(self.root,"seo-audit"))
        with self.assertRaises(ValueError): read_skill(self.root,"../secret")
    def test_config_and_project_disable(self):
        pid=project_id(self.root)
        c=Config(self.store,cwd=self.root,project=pid)
        self.assertIn("project:seo-audit",c.skills())
        self.assertIn("project:solution-architect",c.roster())
        self.assertIn("PRIVATE FIXTURE",c.handle(pid,"show skill project:seo-audit"))
        self.assertIn("disabled",c.handle(pid,"disable skill project:seo-audit"))
        self.assertIn("seo-audit",self.store.disabled_project_skills(pid))
        self.assertEqual(self.store.disabled_project_skills(project_id(self.other)),set())
        self.assertNotIn("project:seo-audit",c.roster())
        c.handle(pid,"enable skill project:seo-audit")
        self.assertIn("project:seo-audit",c.roster())
    def test_invalid_metadata(self):
        bad=self.root/".agents"/"skills"/"bad";bad.mkdir()
        (bad/"SKILL.md").write_text("---\nname: other\n---\n",encoding="utf-8")
        self.assertNotIn("bad",catalog(self.root))
