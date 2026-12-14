"""Bounded, local lifecycle reporting and advisory efficiency analysis."""
import json
from pathlib import Path
import sqlite3
import sys
import time

POLICY = (
    "DrOmar: solve simple questions, calculations and single lookups directly. "
    "Delegate only explicit requests or substantial independent work with clear benefit. "
    "Use dromar_reader for targeted reading when helpful; choose other available native agents only as justified. "
    "Wait for all delegated work before answering. "
    "For substantial work state a short plan once; prefer one focused Reader over multiple agents. "
    "Give agents only the necessary task, paths and output constraints; avoid copying full history "
    "or listing unrelated tools/skills. Use minimal relevant evidence and reuse results. "
    "Use native progress, and finish with a concise result and material limitations. "
    "Do not estimate tokens or call tools merely to report usage."
)
MODES = {
    "[DrOmar benchmark direct]": "direct",
    "[DrOmar benchmark delegated]": "delegated",
}
BENCHMARK_TASK = "Retrieve Reader's assigned skill from dromar-smoke MCP dromar_catalog (section skills, role reader). Return the skill ID and actual tool receipt."


def identity(event, name):
    if not isinstance(event, dict) or event.get("hook_event_name") != name:
        return None
    s, t = event.get("session_id"), event.get("turn_id")
    return (s, t) if isinstance(s, str) and s and isinstance(t, str) and t else None


def begin(probe, event):
    key = identity(event, "UserPromptSubmit")
    if key is None:
        return {}
    prompt = event.get("prompt")
    command = prompt.strip().casefold() if isinstance(prompt, str) else ""
    mode = "normal"
    if isinstance(prompt, str):
        for marker, candidate in MODES.items():
            if prompt.strip() == marker + "\n" + BENCHMARK_TASK:
                mode = candidate
                break
    with probe.db() as c:
        cwd = event.get("cwd")
        if command == "ask dromar":
            if not isinstance(cwd, str) or not cwd:
                return {}
            root = Path(cwd).resolve()
            if not root.is_dir() or root == root.parent:
                return {"systemMessage": "DrOmar: select a local project directory first."}
            c.execute("INSERT OR REPLACE INTO active_sessions VALUES (?,?)", (key[0], str(root)))
            c.execute("UPDATE missions SET ended=? WHERE session=? AND ended IS NULL", (time.time(), key[0]))
            return {"systemMessage": "DrOmar active in this conversation. Ask normally; usage appears after every task.",
                    "hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                           "additionalContext": "DrOmar is now active. Reply briefly that it is ready; do not run tools or delegate."}}
        if command == "close dromar":
            c.execute("DELETE FROM active_sessions WHERE session=?", (key[0],))
            c.execute("UPDATE missions SET ended=? WHERE session=? AND ended IS NULL", (time.time(), key[0]))
            return {"systemMessage": "DrOmar inactive in this conversation.",
                    "hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                           "additionalContext": "DrOmar is inactive. Acknowledge briefly without tools."}}
        if not probe.active_scope(c, key[0], cwd):
            return {}
        exists = c.execute("SELECT mode FROM missions WHERE session=? AND turn=?", key).fetchone()
        if exists:
            return {}
        # Abandoned/open prior turns are not treated as completed samples.
        c.execute("UPDATE missions SET ended=? WHERE session=? AND ended IS NULL", (time.time(), key[0]))
        start = c.execute("SELECT COALESCE(MAX(id),0) FROM calls").fetchone()[0]
        c.execute("INSERT INTO missions VALUES (?,?,?,NULL,?,NULL,?)", (*key, start, time.time(), mode))
    if mode == "direct":
        policy = "Benchmark direct: use the MCP tool in the root; do not delegate. Return only skill ID and receipt."
    elif mode == "delegated":
        policy = "Benchmark delegated: spawn exactly one dromar_reader, request this lookup, wait and return skill ID and receipt. Do not do the lookup in the root."
    else:
        policy = POLICY
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": policy}}


def mission_rows(c, m):
    # Root uses its own turn ID; child turn IDs differ but share the host session.
    # Exclude synthetic probes and any unassigned rows from unrelated turns.
    return c.execute(
        """SELECT * FROM calls WHERE session=? AND id>? AND id<=?
           AND (turn=? OR agent IS NOT NULL) ORDER BY id""",
        (m["session"], m["start_id"], m["end_id"], m["turn"])).fetchall()


def details(probe, c, m):
    rows = mission_rows(c, m)
    groups = {}
    for r in rows:
        k = (r["agent"], r["role"], r["model"], r["effort"])
        groups.setdefault(k, []).append(r)
    return {
        "session": m["session"], "turn": m["turn"], "mode": m["mode"],
        "seconds": round(max(0, m["ended"] - m["started"]), 2),
        "total": probe.aggregate(rows),
        "status_counts": {status: sum(r["status"] == status for r in rows) for status in ("completed", "failed", "cancelled")},
        "groups": [{"agent": k[0], "role": k[1], "model": k[2], "effort": k[3],
                    **probe.aggregate(v)} for k, v in groups.items()],
    }


def recent(probe, c, limit=20):
    c.row_factory = sqlite3.Row
    rows = c.execute("SELECT * FROM missions WHERE end_id IS NOT NULL ORDER BY ended DESC LIMIT ?", (limit,)).fetchall()
    return [details(probe, c, m) for m in rows]


def complete_metric(group, key):
    m = group[key]
    n = group["hook_attempts"]
    return m["observed"] if n and m["coverage"] == f"{n}/{n}" else None


def fmt(group, key):
    val = complete_metric(group, key)
    if val is not None:
        return f"{val:,}"
    m = group[key]
    return "unknown" if m["observed"] is None else f"{m['observed']:,} partial ({m['coverage']})"


def summary(d):
    t = d["total"]
    if not t["hook_attempts"]:
        return "DrOmar | No model-request events captured for this turn."
    lines = [
        f"DrOmar | {d['seconds']:.1f}s | {t['hook_attempts']} attempts | {fmt(t, 'total')} tokens",
        f"Input {fmt(t, 'input')} (cached {fmt(t, 'cached')}; uncached {fmt(t, 'uncached')}) | Output {fmt(t, 'output')} | Reasoning {fmt(t, 'reasoning')}",
    ]
    for g in d["groups"]:
        role = g["role"] or ("Principal" if not g["agent"] else "subagent")
        if g["agent"]:
            role += " [" + g["agent"][-8:] + "]"
        lines.append(f"{role} / {g['model'] or 'unknown model'}: {fmt(g, 'total')} tokens, {g['hook_attempts']} attempts | In {fmt(g, 'input')} / cache {fmt(g, 'cached')} / out {fmt(g, 'output')} / uncached {fmt(g, 'uncached')} / reasoning {fmt(g, 'reasoning')} | effort {g['effort'] or 'unreported'}")
    return "\n".join(lines)


def proposals(samples):
    # Independent, deterministic rules. Never mutate routing or model choices.
    rules = {"large-input": [], "delegation-overhead": [], "missing-effort": [], "failed-requests": []}
    for d in samples:
        if d["mode"] != "normal":
            continue
        t, groups = d["total"], d["groups"]
        i = complete_metric(t, "input")
        n = t["hook_attempts"]
        evidence = {"session": d["session"], "turn": d["turn"]}
        if n and i is not None and i / n >= 20000:
            rules["large-input"].append({**evidence, "input_per_attempt": round(i / n)})
        total = complete_metric(t, "total")
        children = [g for g in groups if g["agent"]]
        vals = [complete_metric(g, "total") for g in children]
        if total and children and all(v is not None for v in vals) and sum(vals) / total >= .5:
            rules["delegation-overhead"].append({**evidence, "child_token_share": round(sum(vals) / total, 3)})
        failed = d.get("status_counts", {}).get("failed", 0)
        if failed:
            rules["failed-requests"].append({**evidence, "failed_attempts": failed})
        if groups and any(not g["effort"] for g in groups):
            rules["missing-effort"].append(evidence)
    actions = {
        "large-input": "Inspect tool schemas, loaded skills and inherited context; benchmark a bounded task before/after.",
        "delegation-overhead": "Review whether delegation improved quality or latency; compare against direct execution before changing routing.",
        "missing-effort": "Qualify runtime effort metadata; do not infer actual effort from configured effort.",
        "failed-requests": "Investigate repeated failed model requests; measure retries before altering models or routing.",
    }
    return [{"id": k, "state": "proposed", "evidence": v, "action": actions[k]}
            for k, v in rules.items() if len(v) >= 3]


def analyze(probe, c):
    items = proposals(recent(probe, c))
    c.execute("CREATE TABLE IF NOT EXISTS efficiency_proposals (id TEXT PRIMARY KEY, payload TEXT, updated REAL)")
    for p in items:
        c.execute("INSERT OR REPLACE INTO efficiency_proposals VALUES (?,?,?)",
                  (p["id"], json.dumps(p), time.time()))
    return items


def finish(probe, event):
    key = identity(event, "Stop")
    if key is None:
        return {}
    with probe.db() as c:
        c.row_factory = sqlite3.Row
        if not probe.active_scope(c, key[0], event.get("cwd")):
            return {}
        m = c.execute("SELECT * FROM missions WHERE session=? AND turn=? AND ended IS NULL", key).fetchone()
        if not m:
            return {}
        end = c.execute("SELECT COALESCE(MAX(id),0) FROM calls").fetchone()[0]
        c.execute("UPDATE missions SET end_id=?,ended=? WHERE session=? AND turn=?", (end, time.time(), *key))
        m = c.execute("SELECT * FROM missions WHERE session=? AND turn=?", key).fetchone()
        d = details(probe, c, m)
        analyze(probe, c)
    # UI-only notification: no block, continuation prompt, or model request.
    return {"systemMessage": summary(d)}


def comparison(samples):
    # Fixed identical task, latest completed runs, separate sessions, same root model.
    def root_model(d):
        models = {g["model"] for g in d["groups"] if not g["agent"] and g["model"]}
        return next(iter(models)) if len(models) == 1 else None
    pairs = []
    for a in samples:
        if a["mode"] != "direct" or any(g["agent"] for g in a["groups"]):
            continue
        for b in samples:
            if b["mode"] != "delegated" or a["session"] == b["session"]:
                continue
            if not root_model(a) or root_model(a) != root_model(b):
                continue
            if len({g["agent"] for g in b["groups"] if g["agent"]}) != 1 or not any(g["role"] == "dromar_reader" for g in b["groups"]):
                continue
            if all(complete_metric(d["total"], "total") is not None for d in (a,b)):
                pairs.append((a,b))
    if not pairs:
        return {"status": "no comparable completed pair", "task": BENCHMARK_TASK}
    a,b = pairs[0]
    metrics = {}
    for k in ("input","cached","uncached","output","total"):
        av,bv = (complete_metric(d["total"], k) for d in (a,b))
        metrics[k] = {"direct": av, "delegated": bv, "delta": bv-av if av is not None and bv is not None else None}
    return {"status": "observed comparison; verify identical correct skill/receipt, root effort and cache conditions manually",
            "root_model": root_model(a), "direct": a, "delegated": b, "metrics": metrics,
            "seconds_delta": round(b["seconds"]-a["seconds"],2)}


def run(probe, action, arg=None):
    if action in ("start", "finish"):
        event = json.load(sys.stdin)
        result = begin(probe,event) if action == "start" else finish(probe,event)
        print(json.dumps(result))
    else:
        with probe.db() as c:
            samples = recent(probe,c)
            result = samples if action == "missions" else comparison(samples) if action == "compare" else analyze(probe,c)
        print(json.dumps(result, indent=2))
