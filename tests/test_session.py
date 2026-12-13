import tempfile
import unittest
from pathlib import Path
from core.session import SessionController

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "state.sqlite3"
        self.c = SessionController(self.path)

    def test_activation_and_close(self):
        self.assertIsNone(self.c.before_turn("a", "hello"))
        self.assertIn("is active", self.c.before_turn("a", " Ask  EngOmar ")["message"])
        self.assertIn("context", self.c.before_turn("a", "implement a feature"))
        self.assertIsNone(self.c.before_turn("b", "hello"))
        self.assertIn("inactive", self.c.before_turn("a", "Close EngOmar")["message"])
        self.assertIsNone(self.c.before_turn("a", "hello"))

    def test_restart_and_idempotency(self):
        self.c.command("a", "ask")
        self.c.command("a", "ask")
        self.assertTrue(SessionController(self.path).active("a"))

    def test_not_a_command(self):
        for text in ['"Ask EngOmar"', "please Ask EngOmar", [{"text": "Ask EngOmar"}]]:
            self.assertIsNone(self.c.before_turn("a", text))
        self.assertFalse(self.c.active("a"))

    def test_missing_session(self):
        self.assertIn("session ID", self.c.command("", "ask"))
        self.assertFalse(self.c.active(""))

    def test_unimplemented_commands_are_explicit(self):
        self.assertIn("not implemented", self.c.before_turn("a", "Evolve EngOmar")["message"])
