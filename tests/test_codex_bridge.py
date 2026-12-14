"""Exercise the Codex smoke adapter as a separate stdio process."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "codex_bridge" / "server.py"


class CodexBridgeTests(unittest.TestCase):
    def exchange(self, *requests):
        payload = "".join(json.dumps(r) + "\n" for r in requests)
        proc = subprocess.run([sys.executable, str(SERVER)], input=payload,
                              capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        return [json.loads(line) for line in proc.stdout.splitlines()]

    def request(self, method, rid, params=None):
        return {"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}}

    def test_initialize_discover_and_call_real_core(self):
        init, listing, result, second, pong = self.exchange(
            self.request("initialize", 1, {"protocolVersion": "2025-11-25",
                                          "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            self.request("tools/list", 2),
            self.request("tools/call", 3, {"name": "dromar_calculate", "arguments": {"p": .37, "q": .81}}),
            self.request("tools/call", 4, {"name": "dromar_calculate", "arguments": {"p": .5, "q": .4}}),
            self.request("ping", 5))
        self.assertEqual(init["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(init["result"]["serverInfo"]["name"], "dromar-codex-smoke")
        self.assertEqual(listing["result"]["tools"][0]["name"], "dromar_calculate")
        a = json.loads(result["result"]["content"][0]["text"])
        b = json.loads(second["result"]["content"][0]["text"])
        self.assertEqual(a["source"], "DrOmar Core")
        self.assertEqual(a["formula"], "independent-events")
        self.assertAlmostEqual(a["value"], .2997)
        self.assertAlmostEqual(b["value"], .2)
        self.assertRegex(a["receipt"], r"^[a-f0-9]{32}$")
        self.assertNotEqual(a["receipt"], b["receipt"])
        self.assertEqual(pong["result"], {})
        self.assertEqual([x["id"] for x in (init, listing, result, second, pong)], [1, 2, 3, 4, 5])

    def test_reject_invalid_arguments_and_unknown_methods(self):
        inputs = [{"p": 2, "q": .4}, {"p": True, "q": .4}, {"p": .5},
                  {"p": .5, "q": .4, "extra": 1}, {"p": "0.5", "q": .4}]
        responses = self.exchange(*[
            self.request("tools/call", i, {"name": "dromar_calculate", "arguments": args})
            for i, args in enumerate(inputs)
        ], self.request("tools/call", 10, {"name": "unknown", "arguments": {}}),
           self.request("unknown", 11))
        for response in responses[:-2]:
            self.assertTrue(response["result"]["isError"])
        self.assertEqual(responses[-2]["error"]["code"], -32602)
        self.assertEqual(responses[-1]["error"]["code"], -32601)

    def test_catalog_reads_real_registry(self):
        reader, skills, agents, invalid = self.exchange(
            self.request("tools/call", 1, {"name": "dromar_catalog", "arguments": {"section": "agents", "role": "reader"}}),
            self.request("tools/call", 2, {"name": "dromar_catalog", "arguments": {"section": "skills", "role": "reader"}}),
            self.request("tools/call", 3, {"name": "dromar_catalog", "arguments": {"section": "agents"}}),
            self.request("tools/call", 4, {"name": "dromar_catalog", "arguments": {"section": "agents", "role": "missing"}}))
        a, s, all_agents = [json.loads(r["result"]["content"][0]["text"]) for r in (reader, skills, agents)]
        root = SERVER.parents[1]
        registry = json.loads((root / "registry" / "agents.json").read_text(encoding="utf-8"))
        bindings = json.loads((root / "registry" / "skill-bindings.json").read_text(encoding="utf-8"))
        expected = {x["id"] for x in registry if x["enabled"]}
        self.assertEqual({x["id"] for x in all_agents["items"]}, expected)
        self.assertEqual(len(a["items"]), 1)
        self.assertEqual(a["items"][0]["name"], "Reader")
        self.assertEqual(a["scope"], "bundled-defaults")
        self.assertEqual(a["items"][0]["reasoning"], "low")
        self.assertEqual({x["id"] for x in s["items"]},
                         {x for x in bindings["reader"] if (root / "skills" / x / "SKILL.md").is_file()})
        self.assertTrue(s["items"])
        self.assertTrue(all(x["roles"] == ["reader"] for x in s["items"]))
        self.assertEqual(invalid["error"]["code"], -32602)
        self.assertNotEqual(a["receipt"], s["receipt"])


if __name__ == "__main__":
    unittest.main()
