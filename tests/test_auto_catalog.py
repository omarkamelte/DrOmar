import unittest
from core.routing import effective_catalog,route,roles

class AutoCatalogTests(unittest.TestCase):
    def test_cached_codex_default(self):
        available={"openai-codex":["gpt-6-luna","gpt-6-luna-900k","gpt-6.2-sol","gpt-6.3-astra"],"openai":["gpt-6-astra"]}
        cat=effective_catalog({},available)
        self.assertEqual(cat["source"],"auto (cached)")
        self.assertNotIn("gpt-6-luna-900k",cat["models"])
        for a in roles():
            self.assertEqual(route(a,a["tier"],cat["provider"],cat["models"])["reasoning_effort"],"low")
        self.assertEqual(route(next(a for a in roles() if a["id"]=="reader"),"quick",cat["provider"],cat["models"])["model"],"gpt-6-luna")
    def test_no_automatic_paid_api(self):
        self.assertEqual(effective_catalog({},{"openai":["gpt-6-luna"]})["models"],[])
    def test_confirmed_choices_win(self):
        confirmed={"provider":"openai","models":["gpt-6-luna"]}
        self.assertEqual(effective_catalog(confirmed,{"openai-codex":["gpt-6-astra"]})["provider"],"openai")
