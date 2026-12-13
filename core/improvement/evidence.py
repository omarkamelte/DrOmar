"""Local evidence; no prompts, paths, outputs, credentials or command arguments."""
import hashlib
import re
import time
from .policy import policy

def ident(value):
    return isinstance(value,str) and bool(re.fullmatch(r"[a-zA-Z0-9_.:-]{1,120}",value))

class Evidence:
    def __init__(self,store):
        self.s=store
        with store.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS eo_observations(project TEXT NOT NULL,kind TEXT NOT NULL,subject TEXT NOT NULL,event TEXT NOT NULL,model TEXT NOT NULL DEFAULT '',tokens INTEGER,status TEXT NOT NULL DEFAULT '',created REAL NOT NULL,PRIMARY KEY(project,kind,subject,event));
            CREATE TABLE IF NOT EXISTS eo_opportunity_links(project TEXT NOT NULL,kind TEXT NOT NULL,subject TEXT NOT NULL,proposal INTEGER NOT NULL,PRIMARY KEY(project,kind,subject));
            CREATE TABLE IF NOT EXISTS eo_feedback(project TEXT NOT NULL,mission TEXT NOT NULL,rating TEXT NOT NULL,PRIMARY KEY(project,mission));
            """)
    def add(self,project,kind,subject,event,model="",tokens=None,status=""):
        if policy(self.s).mode=="off" or not project or not event or not ident(subject) or not ident(kind): return False
        digest=hashlib.sha256(str(event).encode()).hexdigest()
        model=model if ident(model) else ""
        tokens=tokens if isinstance(tokens,int) and not isinstance(tokens,bool) and tokens>=0 else None
        status=status if status in {"completed","failed","blocked","cancelled","partial","unknown","ok"} else "unknown"
        with self.s.db() as db:
            cur=db.execute("INSERT OR IGNORE INTO eo_observations VALUES (?,?,?,?,?,?,?,?)",(project,kind,subject,digest,model,tokens,status,time.time()))
            # Bound retained observations; proposal links remain.
            db.execute("DELETE FROM eo_observations WHERE project=? AND rowid NOT IN (SELECT rowid FROM eo_observations WHERE project=? ORDER BY created DESC,rowid DESC LIMIT 5000)",(project,project))
            return cur.rowcount==1
    def counts(self,project):
        with self.s.db() as db:
            return [dict(r) for r in db.execute("SELECT kind,subject,COUNT(*) AS occurrences FROM eo_observations WHERE project=? GROUP BY kind,subject ORDER BY occurrences DESC,kind,subject",(project,))]
    def performance(self,project):
        with self.s.db() as db:
            return [dict(r) for r in db.execute("SELECT subject AS agent,model,COUNT(*) AS runs,COUNT(tokens) AS measured,AVG(tokens) AS mean_tokens,SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) AS completed,SUM(CASE WHEN status='failed' THEN 1 ELSE 0 END) AS failed FROM eo_observations WHERE project=? AND kind='agent-run' GROUP BY subject,model ORDER BY subject,model",(project,))]
    def link(self,project,kind,subject):
        with self.s.db() as db:
            return db.execute("SELECT proposal FROM eo_opportunity_links WHERE project=? AND kind=? AND subject=?",(project,kind,subject)).fetchone()
    def feedback(self,project,mission,rating):
        if policy(self.s).mode=="off": raise ValueError("Observation is off")
        if rating not in {"good","bad"} or not mission: raise ValueError("Rate a completed mission good or bad")
        with self.s.db() as db:
            db.execute("INSERT INTO eo_feedback VALUES (?,?,?) ON CONFLICT(project,mission) DO UPDATE SET rating=excluded.rating",(project,mission,rating))
    def feedback_counts(self,project):
        with self.s.db() as db:
            return {r[0]:r[1] for r in db.execute("SELECT rating,COUNT(*) FROM eo_feedback WHERE project=? GROUP BY rating",(project,))}
