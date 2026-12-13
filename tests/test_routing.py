import unittest
import tempfile
import json
from pathlib import Path
from core.routing import roles, route, discover_cached_models

class RoutingTests(unittest.TestCase):
    def test_all_low(self):
        self.assertTrue(all(r["reasoning"] == "low" for r in roles()))

    def test_cost_tiers(self):
        r = next(r for r in roles() if r["id"] == "researcher")
        models = ["gpt-6-luna", "gpt-6.2-sol", "gpt-6.3-astra"]
        self.assertEqual(route(r, "quick", "openai-codex", models)["model"], "gpt-6-luna")
        self.assertEqual(route(r, "complex", "openai-codex", models)["model"], "gpt-6.3-astra")
        self.assertEqual(route(r, "standard", "openai-codex", models)["reasoning_effort"], "low")

    def test_reject_external_and_invalid(self):
        for provider, models in [("anthropic", ["gpt-6-luna"]), ("openai", ["claude"]), ("openai", [])]:
            with self.assertRaises(ValueError):
                route(roles()[0], "standard", provider, models)

    def test_single_confirmed_model(self):
        self.assertEqual(route(roles()[0], "standard", "openai", ["gpt-6-luna"])["model"], "gpt-6-luna")

    def test_cache(self):
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "provider_models_cache.json").write_text(json.dumps({"openai-codex":{"models":["gpt-6-luna", {"id":"gpt-6.2-sol"}, "claude"]},"anthropic":{"models":["claude"]}}))
            self.assertEqual(discover_cached_models(td), {"openai-codex":["gpt-6-luna","gpt-6.2-sol"]})
