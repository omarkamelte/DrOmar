"""Lifecycle regression tests; no live models, transcripts or user database."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1] / "codex_bridge"

def load(name):
    spec = importlib.util.spec_from_file_location(name, BASE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

probe, life = load("usage_probe"), load("lifecycle")


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        state = Path(self.tmp.name) / "state"
        self.patcher = patch.multiple(probe, STATE=state, DB=state / "usage.sqlite3")
        self.patcher.start()
        self.addCleanup(self.patcher.stop)
        with probe.db() as c:
            c.execute("INSERT INTO settings VALUES ('lifecycle_enabled',1)")

    def event(self, name, session="s", turn="t", **kwargs):
        return {"hook_event_name": name, "session_id": session, "turn_id": turn,
                "cwd": str(probe.ROOT), **kwargs}

    def record(self, session="s", turn="t", agent=None, role=None, model="root-model", i=100, cache=80, o=20):
        probe.record(self.event(probe.EVENT, session, turn, agent_id=agent,
                                agent_type=role, model=model, token_usage={
                                    "input_tokens": i, "cached_input_tokens": cache, "output_tokens": o}))

    def start(self, session="s", turn="t", prompt="test"):
        with probe.db() as c:
            active = probe.active_scope(c, session, str(probe.ROOT))
        if not active:
            life.begin(probe, self.event("UserPromptSubmit", session, "activation", prompt="Ask DrOmar"))
        return life.begin(probe, self.event("UserPromptSubmit", session, turn, prompt=prompt))

    def stop(self, session="s", turn="t"):
        return life.finish(probe, self.event("Stop", session, turn))

    def samples(self):
        with probe.db() as c:
            return life.recent(probe,c)

    def test_automatic_summary_isolated_and_idempotent(self):
        self.record()  # old requests must not enter mission
        result = self.start(prompt="private content not stored")
        self.assertIn("directly", result["hookSpecificOutput"]["additionalContext"])
        self.record()
        self.record("other-session", "other-turn")
        self.record("s", "child-turn", "child", "dromar_reader", "sol", i=50, cache=10, o=5)
        self.record("s", "unrelated-turn")
        self.assertEqual(self.start(), {})
        stop = self.stop()
        self.assertEqual(set(stop), {"systemMessage"})
        self.assertIn("175 tokens", stop["systemMessage"])
        self.assertIn("dromar_reader [child] / sol", stop["systemMessage"])
        self.assertIn("Principal / root-model", stop["systemMessage"])
        self.assertEqual(self.stop(), {})
        d = self.samples()[0]
        self.assertEqual(d["total"]["total"], {"observed": 175, "coverage": "2/2"})
        self.assertNotIn("private content", json.dumps(d))

    def test_outside_scope_and_abandoned_turn(self):
        event = self.event("UserPromptSubmit", cwd_override="ignored")
        event["cwd"] = self.tmp.name
        self.assertEqual(life.begin(probe,event), {})
        self.start(turn="old")
        self.record(turn="old")
        self.start(turn="new")
        self.record(turn="new")
        self.assertEqual(self.stop(turn="old"), {})
        self.stop(turn="new")
        self.assertEqual(len(self.samples()),1)
        self.assertEqual(self.samples()[0]["turn"],"new")

    def test_activation_close_and_new_session_isolation(self):
        inactive = self.event("UserPromptSubmit", prompt="normal")
        self.assertEqual(life.begin(probe, inactive), {})
        self.record()
        with probe.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM calls").fetchone()[0], 0)
        result = life.begin(probe, self.event("UserPromptSubmit", turn="activate", prompt="  aSk DrOmar  "))
        self.assertIn("active", result["systemMessage"])
        self.record(turn="activate")
        life.begin(probe, inactive)
        self.record()
        self.record(session="other")
        self.assertEqual(life.begin(probe, self.event("UserPromptSubmit", session="other", prompt="normal")), {})
        self.stop()
        self.assertEqual(self.samples()[0]["total"]["hook_attempts"], 1)
        life.begin(probe, self.event("UserPromptSubmit", turn="close", prompt="Close DrOmar"))
        self.assertEqual(life.begin(probe, self.event("UserPromptSubmit", turn="next", prompt="normal")), {})
        self.record(turn="next")
        with probe.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM calls").fetchone()[0], 1)

    def test_activation_pins_explicit_desktop_project(self):
        project = Path(self.tmp.name) / "desktop"
        project.mkdir()
        start = self.event("UserPromptSubmit", turn="activate", prompt="Ask DrOmar")
        start["cwd"] = str(project)
        self.assertIn("active", life.begin(probe, start)["systemMessage"])
        task = self.event("UserPromptSubmit")
        task["cwd"] = str(project)
        self.assertIn("hookSpecificOutput", life.begin(probe, task))
        call = self.event(probe.EVENT, model="root", token_usage={"input_tokens":10,"output_tokens":1})
        call["cwd"] = str(project)
        probe.record(call)
        call["cwd"] = str(project.parent)
        probe.record(call)
        stop = self.event("Stop")
        stop["cwd"] = str(project)
        self.assertIn("11 tokens", life.finish(probe,stop)["systemMessage"])

    def test_partial_coverage_not_zero(self):
        self.start()
        probe.record(self.event(probe.EVENT, model="root-model", token_usage=None))
        self.assertIn("unknown tokens", self.stop()["systemMessage"])

    def test_fixed_benchmark_and_comparison(self):
        for mode in ("direct","delegated"):
            result = self.start(mode, prompt=f"[DrOmar benchmark {mode}]\n{life.BENCHMARK_TASK}")
            self.assertIn("Benchmark " + mode, result["hookSpecificOutput"]["additionalContext"])
            self.record(mode)
            if mode == "delegated":
                self.record(mode,"child","r","dromar_reader","sol",i=50,cache=10,o=5)
            self.stop(mode)
        result=life.comparison(self.samples())
        self.assertEqual(result["metrics"]["total"], {"direct":120,"delegated":175,"delta":55})
        self.assertEqual(result["root_model"], "root-model")

    def test_advisory_rules_need_three_distinct_completed_missions(self):
        for index in range(3):
            s = str(index)
            self.start(s)
            self.record(s, i=25000, cache=10000)
            self.record(s,"child","r","dromar_reader","sol",i=40000,cache=20000)
            self.stop(s)
            result = life.proposals(self.samples())
            if index < 2:
                self.assertEqual(result, [])
        self.assertEqual({p["id"] for p in result},{"large-input","delegation-overhead","missing-effort"})
        with probe.db() as c:
            self.assertEqual(c.execute("SELECT COUNT(*) FROM efficiency_proposals").fetchone()[0],3)


if __name__ == "__main__":
    unittest.main()
