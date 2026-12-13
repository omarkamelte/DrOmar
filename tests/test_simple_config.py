import json
import tempfile
import unittest
from pathlib import Path
from core.commands import product_command, resolve_model, model_numbers
from core.reasoning import cached_efforts
from core.store import UserStore
from core.config import Config

class SimpleConfigTests(unittest.TestCase):
    def test_shortcuts_and_numbers(self):
        with tempfile.TemporaryDirectory() as td:
            s=UserStore(Path(td)/"db")
            models=["gpt-6-luna","gpt-6.1-terra","gpt-6.2-sol","gpt-6.3-astra"]
            c=Config(s,advertised={"openai-codex":models},supported=lambda p,m:("low","high"))
            self.assertIn("agnt03",c.overview())
            self.assertIn("EngOmar",c.overview())
            self.assertIn("low, high",c.models())
            self.assertIn("saved",c.handle("p","setmodel agnt03 model 02"))
            self.assertEqual(s.agents()["developer"]["model"],sorted(models)[1])
            c.handle("p","change reader model to terra")
            self.assertEqual(s.agents()["reader"]["model"],"gpt-6.1-terra")
            c.handle("p","disable researcher")
            self.assertFalse(s.agents()["researcher"]["enabled"])
            c.handle("p","setthink Reader high")
            self.assertEqual(s.agents()["reader"]["reasoning"],"high")
    def test_typos_and_metadata(self):
        self.assertIsNotNone(product_command("confin engomar")[1])
        self.assertEqual(product_command("please configure EngOmar"),(None,None))
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"provider_models_cache.json"
            p.write_text(json.dumps({"openai-codex":{"models":[{"id":"gpt-6-luna","supported_reasoning_levels":[{"effort":"low"},{"effort":"high"}]}]}}))
            self.assertEqual(cached_efforts(td,"openai-codex","gpt-6-luna"),("low","high"))
