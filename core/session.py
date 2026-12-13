"""Session activation with explicit command matching and isolated durable state."""
import sqlite3
from contextlib import closing
from pathlib import Path

VERSION = "0.3.0"
GUIDANCE = (
    "EngOmar is active for this session. Act as Principal Engineer Omar. "
    "Choose the simplest sufficient approach; reuse existing tools and skills. "
    "Keep changes focused, verify results, report failures honestly. "
    "Preserve Hermes approvals and project instructions. Avoid unnecessary model calls. "
    "Do not change EngOmar's own code or settings during normal project work. "
    "Use OpenAI models only; request low reasoning. Sprint 3 delegates using the configured native backend; parent controls remain native. It does not enforce "
    "per-agent routing or thinking; use Hermes /model and /reasoning low."
)
COMMANDS = {"ask engomar": "ask", "close engomar": "close",
            "config engomar": "config", "evolve engomar": "evolve"}

class SessionController:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, active INTEGER NOT NULL CHECK(active IN (0,1)))")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=5)
        return db

    def active(self, sid):
        if not sid:
            return False
        with closing(self.connect()) as db:
            row = db.execute("SELECT active FROM sessions WHERE id=?", (sid,)).fetchone()
            return bool(row and row[0])

    def set_active(self, sid, value):
        if not sid:
            raise ValueError("Hermes did not provide a session ID. Start a normal session first.")
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO sessions VALUES (?,?) ON CONFLICT(id) DO UPDATE SET active=excluded.active", (sid, int(value)))

    def command(self, sid, action):
        action = " ".join(action.casefold().split())
        if action == "ask":
            try:
                self.set_active(sid, True)
            except ValueError as exc:
                return str(exc)
            return f"EngOmar is active.\nVersion: {VERSION}\nRuntime: Hermes\nSprint 3: native delegation when configured. Set /reasoning low and select OpenAI in /model."
        if action == "close":
            try:
                self.set_active(sid, False)
            except ValueError as exc:
                return str(exc)
            return "EngOmar is inactive. Hermes normal mode restored. Prior conversation context remains; use /new for a clean context."
        if action in {"status", ""}:
            return f"EngOmar {VERSION}: {'active' if self.active(sid) else 'inactive'}"
        if action in {"config", "evolve"}:
            return f"{action.title()} EngOmar is not implemented in Sprint 3."
        return "Usage: /engomar ask|close|status"

    def before_turn(self, sid, message):
        if isinstance(message, str):
            action = COMMANDS.get(" ".join(message.casefold().split()))
            if action:
                return {"action": "block", "message": self.command(sid, action)}
        if self.active(sid):
            return {"context": GUIDANCE}
        return None
