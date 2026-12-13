import tempfile
import unittest
from pathlib import Path
from core.store import UserStore
from core.session import SessionController
from core.improvement.evidence import Evidence
from core.improvement.policy import change_policy,policy
from core.identity import state_path
from core.commands import product_command
from scripts.migrate_state import migrate

class MigrationTests(unittest.TestCase):
    def test_legacy_copy_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)
            source=home/"plugin-data"/"engomar"/"state.sqlite3"
            s=UserStore(source);SessionController(source).set_active("old",True)
            s.confirm_catalog("openai-codex",["gpt-6.2-sol"])
            s.update_agent("reader",model="gpt-6.2-sol")
            s.propose("project","user","a proposal")
            s.remember("project","local note")
            s.set_skill("validation",False)
            change_policy(s,"budget","2000")
            Evidence(s).add("project","tool-failure","terminal","e1",status="failed")
            def data_dir(name): return home/"plugin-data"/name
            with self.assertRaises(RuntimeError): state_path(data_dir)
            dest=migrate(home)
            self.assertTrue(state_path(data_dir).samefile(dest))
            new=UserStore(dest)
            self.assertEqual(new.agents()["reader"]["model"],"gpt-6.2-sol")
            self.assertEqual(new.proposals("project"),s.proposals("project"))
            self.assertEqual(new.knowledge("project"),["local note"])
            self.assertIn("validation",new.disabled_skills())
            self.assertEqual(policy(new).budget,2000)
            self.assertEqual(Evidence(new).counts("project")[0]["occurrences"],1)
            self.assertTrue(SessionController(source).active("old"))
            self.assertFalse(SessionController(dest).active("old"))
            with self.assertRaises(ValueError): migrate(home)
    def test_fresh_install_and_old_command_alias(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(state_path(lambda name:Path(td)/name).parent.name,"dromar")
        self.assertEqual(product_command("Ask EngOmar"),("ask dromar",None))
        self.assertEqual(product_command("Config DrOmar"),("config dromar",None))
