"""Opt-in local Codex usage smoke probe; no inference, no transcript storage."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
STATE = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state") / "DrOmar-Codex-smoke"
DB = STATE / "usage.sqlite3"
EVENT = "PostModelRequest"


class ClosingConnection(sqlite3.Connection):
    """Commit or roll back, then release the SQLite file handle on Windows."""
    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def db():
    STATE.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10, factory=ClosingConnection)
    c.execute("""CREATE TABLE IF NOT EXISTS calls
        (id INTEGER PRIMARY KEY, at REAL, session TEXT, turn TEXT,
         agent TEXT, role TEXT, model TEXT, effort TEXT, status TEXT,
         input INTEGER, cached INTEGER, output INTEGER, reasoning INTEGER, total INTEGER)""")
    c.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS allowed_roots (path TEXT PRIMARY KEY)")
    c.execute("CREATE TABLE IF NOT EXISTS missions (session TEXT, turn TEXT, start_id INTEGER, end_id INTEGER, started REAL, ended REAL, mode TEXT, PRIMARY KEY(session,turn))")
    c.execute("CREATE TABLE IF NOT EXISTS active_sessions (session TEXT PRIMARY KEY, cwd TEXT NOT NULL)")
    return c


def active_scope(c, session, cwd):
    if not isinstance(session, str) or not isinstance(cwd, str) or not cwd:
        return False
    row = c.execute("SELECT cwd FROM active_sessions WHERE session=?", (session,)).fetchone()
    return bool(row and Path(cwd).resolve().is_relative_to(Path(row[0])))


def in_scope(c, cwd):
    if not isinstance(cwd, str) or not cwd:
        return False
    current = Path(cwd).resolve()
    roots = [ROOT, *(Path(row[0]) for row in c.execute("SELECT path FROM allowed_roots"))]
    return any(current.is_relative_to(root) for root in roots)


def allow_cwd(value):
    root = Path(value).resolve(strict=True)
    if not root.is_dir() or root == root.parent:
        raise ValueError("Specify an existing project directory, not a filesystem root.")
    with db() as c:
        c.execute("INSERT OR IGNORE INTO allowed_roots VALUES (?)", (str(root),))
    print("Allowed project directory: " + str(root))


def count(value):
    return value if type(value) is int and 0 <= value <= 10**12 else None


def clean(value):
    return value[:200] if isinstance(value, str) and value else None


def normalize(u):
    u = u if isinstance(u, dict) else {}
    i, o, t = (count(u.get(k)) for k in ("input_tokens", "output_tokens", "total_tokens"))
    ci = count(u.get("cached_input_tokens"))
    ro = count(u.get("reasoning_output_tokens"))
    if ci is None and isinstance(u.get("input_tokens_details"), dict):
        ci = count(u["input_tokens_details"].get("cached_tokens"))
    if ro is None and isinstance(u.get("output_tokens_details"), dict):
        ro = count(u["output_tokens_details"].get("reasoning_tokens"))
    if i is not None and ci is not None and ci > i:
        ci = None
    if o is not None and ro is not None and ro > o:
        ro = None
    if t is None and i is not None and o is not None:
        t = i + o
    return i, ci, o, ro, t


def record(event):
    if event.get("hook_event_name") != EVENT:
        return
    cwd = event.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        return
    # Global hook registration, but collect only explicitly approved project directories.
    with db() as c:
        if active_scope(c, event.get("session_id"), cwd):
            # Active mission only: exclude activation/close acknowledgments and idle calls.
            if not c.execute("SELECT 1 FROM missions WHERE session=? AND ended IS NULL", (event.get("session_id"),)).fetchone():
                return
        elif c.execute("SELECT 1 FROM settings WHERE key='lifecycle_enabled' AND value=1").fetchone() or not in_scope(c, cwd):
            return
        c.execute("INSERT INTO calls VALUES (NULL,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            time.time(), *(clean(event.get(k)) for k in (
                "session_id", "turn_id", "agent_id", "agent_type", "model",
                "reasoning_effort", "status")), *normalize(event.get("token_usage"))))


def mark():
    with db() as c:
        c.execute("INSERT OR REPLACE INTO settings VALUES ('mark',?)", (time.time(),))
    print("New measurement window started; existing records preserved.")


def aggregate(rows):
    n = len(rows)
    def metric(key):
        known = [r[key] for r in rows if r[key] is not None]
        return {"observed": sum(known) if known else None, "coverage": f"{len(known)}/{n}"}
    result = {k: metric(k) for k in ("input", "cached", "output", "reasoning", "total")}
    uncached = [r["input"] - r["cached"] for r in rows if r["input"] is not None and r["cached"] is not None]
    result["uncached"] = {"observed": sum(uncached) if uncached else None, "coverage": f"{len(uncached)}/{n}"}
    return {"hook_attempts": n, **result}


def report():
    with db() as c:
        c.row_factory = sqlite3.Row
        start = c.execute("SELECT value FROM settings WHERE key='mark'").fetchone()
        if start is None:
            print("No measurement window. Run mark before a fresh test.")
            return
        rows = c.execute("SELECT * FROM calls WHERE at >= ? ORDER BY id", (start[0],)).fetchall()
    groups = {}
    for r in rows:
        key = tuple(r[k] for k in ("session", "turn", "agent", "role", "model", "effort"))
        groups.setdefault(key, []).append(r)
    names = ("session", "turn", "agent", "role", "model", "effort")
    print(json.dumps({"source": EVENT, "scope": "test checkout and explicitly allowed project directories; since mark",
        "note": "Missing agent identity is unassigned, not inferred principal. Counts are hook deliveries, not billing. Cached and reasoning are subsets. Multiple hook registrations may duplicate observations.",
        "total": aggregate(rows),
        "groups": [{**dict(zip(names, k)), **aggregate(v)} for k, v in groups.items()]}, indent=2))


def install(remove=False, lifecycle=False):
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    path = home / "hooks.json"
    config = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {"hooks": {}}
    hooks = config.setdefault("hooks", {})
    entries = {"UserPromptSubmit": "start", "Stop": "finish"} if lifecycle else {EVENT: "record"}
    changed = False
    for event, action in entries.items():
        groups = hooks.setdefault(event, [])
        command = subprocess.list2cmdline([sys.executable, str(Path(__file__).resolve()), action])
        handler = {"type": "command", "command": command, "timeout": 10}
        present = any(handler in g.get("hooks", []) for g in groups)
        if remove and present:
            for g in groups:
                g["hooks"] = [h for h in g.get("hooks", []) if h != handler]
            hooks[event] = [g for g in groups if g.get("hooks")]
            changed = True
        elif not remove and not present:
            groups.append({"hooks": [handler]})
            changed = True
    if lifecycle:
        with db() as c:
            c.execute("INSERT OR REPLACE INTO settings VALUES ('lifecycle_enabled',?)", (0 if remove else 1,))
            if remove:
                c.execute("DELETE FROM active_sessions")
                c.execute("UPDATE missions SET ended=? WHERE ended IS NULL", (time.time(),))
    if not changed:
        print("Requested hook registration already in desired state; no changes.")
        return
    home.mkdir(parents=True, exist_ok=True)
    # Preserve other hook definitions; save an exclusive backup before any change.
    if path.exists():
        backup = home / ("hooks.json.dromar-backup-" + str(time.time_ns()))
        with backup.open("xb") as f:
            f.write(path.read_bytes())
    tmp = home / ("hooks.json.dromar-tmp-" + str(time.time_ns()))
    tmp.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)
    print(("Removed" if remove else "Registered") + " probe hook: " + str(path))
    if not remove:
        print("Review/trust this exact hook in Codex before running it.")


def setup():
    """Install reviewed local hooks and Reader without overwriting unrelated definitions."""
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    target = home / "agents" / "dromar-reader.toml"
    source = ROOT / ".codex" / "agents" / "dromar-reader.toml"
    data = source.read_bytes()
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists() or target.read_bytes() != data:
        if target.exists():
            backup = target.with_name(target.name + ".dromar-backup-" + str(time.time_ns()))
            with backup.open("xb") as f:
                f.write(target.read_bytes())
        tmp = target.with_name(target.name + ".dromar-tmp-" + str(time.time_ns()))
        tmp.write_bytes(data)
        os.replace(tmp, target)
    install()
    install(lifecycle=True)
    print("Reader installed. Review/trust hooks, restart Codex, then type Ask DrOmar.")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["install", "remove", "mark", "record", "report", "allow-cwd", "install-lifecycle", "remove-lifecycle", "start", "finish", "missions", "compare", "analyze", "setup"])
    p.add_argument("directory", nargs="?")
    a = p.parse_args()
    if a.action == "allow-cwd":
        if not a.directory:
            p.error("allow-cwd requires a project directory")
        allow_cwd(a.directory)
    elif a.action == "record":
        event = json.load(sys.stdin)
        if isinstance(event, dict):
            record(event)
    elif a.action in ("start", "finish", "missions", "compare", "analyze"):
        # Imported lazily so the already-qualified PostModelRequest path stays small.
        import lifecycle
        lifecycle.run(sys.modules[__name__], a.action, a.directory)
    elif a.action == "setup":
        setup()
    elif a.action == "install-lifecycle":
        install(lifecycle=True)
    elif a.action == "remove-lifecycle":
        install(remove=True, lifecycle=True)
    elif a.action == "install":
        install()
    elif a.action == "remove":
        install(True)
    elif a.action == "mark":
        mark()
    else:
        report()


if __name__ == "__main__":
    main()
