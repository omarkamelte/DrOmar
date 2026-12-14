"""Test the local token probe without accessing real Codex data."""
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout

spec = importlib.util.spec_from_file_location("usage_probe", Path(__file__).resolve().parents[1] / "codex_bridge" / "usage_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class UsageProbeTests(unittest.TestCase):
    def test_usage_subsets_and_missing_data(self):
        self.assertEqual(probe.normalize({"input_tokens": 100, "cached_input_tokens": 80,
                         "output_tokens": 20, "reasoning_output_tokens": 4, "total_tokens": 120}),
                         (100, 80, 20, 4, 120))
        self.assertEqual(probe.normalize(None), (None,) * 5)
        self.assertEqual(probe.normalize({"input_tokens": 50, "output_tokens": 2}), (50, None, 2, None, 52))

    def test_local_grouped_receipts_and_scope(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            state = root / "state"
            with patch.multiple(probe, STATE=state, DB=state / "usage.sqlite3"), redirect_stdout(io.StringIO()):
                probe.mark()
                event = {"hook_event_name": probe.EVENT, "cwd": str(probe.ROOT), "session_id": "parent",
                         "turn_id": "t1", "model": "parent-model", "status": "completed",
                         "token_usage": {"input_tokens": 100, "cached_input_tokens": 80, "output_tokens": 20}}
                probe.record(event)
                probe.record({**event, "agent_id": "reader1", "agent_type": "dromar_reader",
                              "model": "child-model", "token_usage": {"input_tokens": 50, "cached_input_tokens": 10, "output_tokens": 5}})
                probe.record({**event, "cwd": str(root)})
                probe.record({**event, "agent_id": "reader1", "agent_type": "dromar_reader",
                              "model": "child-model", "token_usage": None, "status": "failed"})
                out = io.StringIO()
                with redirect_stdout(out):
                    probe.report()
                result = json.loads(out.getvalue())
                self.assertEqual(result["total"]["hook_attempts"], 3)
                self.assertEqual(result["total"]["total"], {"observed": 175, "coverage": "2/3"})
                self.assertEqual(result["total"]["uncached"], {"observed": 60, "coverage": "2/3"})
                self.assertEqual(len(result["groups"]), 2)
                self.assertIsNone(result["groups"][0]["agent"])
                self.assertEqual(result["groups"][1]["role"], "dromar_reader")
                self.assertEqual(result["groups"][1]["total"]["observed"], 55)

    def test_explicit_desktop_workspace(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            state = root / "state"
            desktop = root / "Documents" / "ChatGPT" / "DrOmar-Codex"
            desktop.mkdir(parents=True)
            sibling = desktop.with_name("OtherProject")
            sibling.mkdir()
            with patch.multiple(probe, STATE=state, DB=state / "usage.sqlite3"), redirect_stdout(io.StringIO()):
                event = {"hook_event_name": probe.EVENT, "cwd": str(desktop),
                         "session_id": "desktop-test", "token_usage": {"input_tokens": 7, "output_tokens": 3}}
                probe.record(event)
                probe.allow_cwd(str(desktop))
                probe.allow_cwd(str(desktop))
                probe.record(event)
                probe.record({**event, "cwd": str(sibling)})
                with probe.db() as c:
                    self.assertEqual(c.execute("SELECT COUNT(*) FROM calls").fetchone()[0], 1)
                    self.assertEqual(c.execute("SELECT COUNT(*) FROM allowed_roots").fetchone()[0], 1)

    def test_install_preserves_other_hooks(self):
        with tempfile.TemporaryDirectory() as td, patch.dict(probe.os.environ, {"CODEX_HOME": td}):
            path = Path(td) / "hooks.json"
            existing = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "other"}]}]}}
            path.write_text(json.dumps(existing), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                probe.install()
                probe.install()
                result = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(result["hooks"]["Stop"], existing["hooks"]["Stop"])
                self.assertEqual(len(result["hooks"][probe.EVENT]), 1)
                probe.install(True)
                self.assertEqual(json.loads(path.read_text(encoding="utf-8"))["hooks"]["Stop"], existing["hooks"]["Stop"])


if __name__ == "__main__":
    unittest.main()
