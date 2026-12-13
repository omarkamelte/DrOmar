"""Local-only user layer. The official registry is never mutated."""
import hashlib
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from .routing import roles, valid_model, PROVIDERS, EFFORTS

ROOT = Path(__file__).resolve().parents[1]
SKILLS = tuple(sorted(p.name for p in (ROOT / "skills").iterdir() if p.is_dir() and (p / "SKILL.md").is_file()))

def project_id(cwd):
    path = Path(cwd).resolve()
    root = next((p for p in (path, *path.parents) if (p / ".git").exists()), path)
    return hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:24]

class UserStore:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS eo_settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_overrides (id TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_agent_aliases (agent TEXT PRIMARY KEY,name TEXT NOT NULL,folded TEXT UNIQUE NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_tuning (id TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_agents (id TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_skills (id TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_disabled_skills (id TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS eo_disabled_scripts (id TEXT PRIMARY KEY);
            CREATE TABLE IF NOT EXISTS eo_disabled_project_skills (project TEXT NOT NULL,id TEXT NOT NULL,PRIMARY KEY(project,id));
            CREATE TABLE IF NOT EXISTS eo_session (id TEXT PRIMARY KEY, project TEXT NOT NULL, configuring INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_proposals (id INTEGER PRIMARY KEY, project TEXT NOT NULL, origin TEXT NOT NULL, text TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending', created REAL NOT NULL, note TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS eo_metrics (request_id TEXT PRIMARY KEY, project TEXT NOT NULL, model TEXT NOT NULL, provider TEXT NOT NULL, input_tokens INTEGER, output_tokens INTEGER, cached_tokens INTEGER, duration REAL);
            CREATE TABLE IF NOT EXISTS eo_knowledge (project TEXT NOT NULL, id INTEGER PRIMARY KEY, text TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_audit (id INTEGER PRIMARY KEY, event TEXT NOT NULL, created REAL NOT NULL);
            """)
    @contextmanager
    def db(self):
        conn = sqlite3.connect(self.path, timeout=5)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()
    def audit(self, db, event):
        db.execute("INSERT INTO eo_audit(event,created) VALUES (?,?)", (event, time.time()))
    def setting(self, key, default=None):
        with self.db() as db:
            r=db.execute("SELECT value FROM eo_settings WHERE key=?", (key,)).fetchone()
            return json.loads(r[0]) if r else default
    def catalog(self):
        return self.setting("catalog", {})
    def confirm_catalog(self, provider, models):
        models = sorted(set(models))
        if provider not in PROVIDERS or not models or len(models)>100 or not all(valid_model(m) for m in models):
            raise ValueError("Enter an OpenAI provider and 1–100 exact model IDs confirmed in Hermes /model.")
        value={"provider":provider,"models":models}
        with self.db() as db:
            db.execute("INSERT INTO eo_settings VALUES ('catalog',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(json.dumps(value),))
            self.audit(db,"catalog changed by user")
        return value
    def overrides(self):
        with self.db() as db:
            return {r[0]:json.loads(r[1]) for r in db.execute("SELECT id,value FROM eo_overrides")}
    def agents(self):
        result = {r["id"]:r for r in roles()}
        with self.db() as db:
            result.update({r[0]:json.loads(r[1]) for r in db.execute("SELECT id,value FROM eo_agents") if r[0] not in result})
        with self.db() as db:
            for row in db.execute("SELECT id,value FROM eo_tuning"):
                if row[0] in result: result[row[0]]={**result[row[0]],**json.loads(row[1])}
        for aid, override in self.overrides().items():
            if aid in result:
                result[aid] = {**result[aid],**override}
        with self.db() as db:
            aliases={r[0]:r[1] for r in db.execute("SELECT agent,name FROM eo_agent_aliases")}
        for aid,a in result.items():
            a["original_name"]=a.get("name",aid)
            if aid in aliases: a["name"]=aliases[aid]
        return result
    def update_agent(self, aid, available_models=None, **changes):
        if aid not in self.agents():
            raise ValueError("Unknown agent: "+aid)
        if aid=="principal-engineer" and changes.get("enabled") is False:
            raise ValueError("Use Close DrOmar to deactivate the principal.")
        if "model" in changes and changes["model"]!="auto" and changes["model"] not in (available_models if available_models is not None else self.catalog().get("models",[])):
            raise ValueError("Model not confirmed. Use 'confirm models' first.")
        if "reasoning" in changes and changes["reasoning"] not in EFFORTS:
            raise ValueError("Invalid reasoning level.")
        if not set(changes)<= {"model","reasoning","enabled"}:
            raise ValueError("Invalid override.")
        with self.db() as db:
            r=db.execute("SELECT value FROM eo_overrides WHERE id=?",(aid,)).fetchone()
            new={**(json.loads(r[0]) if r else {}),**changes}
            db.execute("INSERT INTO eo_overrides VALUES (?,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value",(aid,json.dumps(new)))
            self.audit(db,"user override: "+aid)
    def skill_ids(self):
        with self.db() as db:
            return sorted(set(SKILLS)|{r[0] for r in db.execute("SELECT id FROM eo_skills")})
    def disabled_skills(self):
        with self.db() as db:
            return {r[0] for r in db.execute("SELECT id FROM eo_disabled_skills")}
    def set_skill(self, sid, enabled):
        if sid not in self.skill_ids():
            raise ValueError("Unknown DrOmar skill.")
        with self.db() as db:
            if enabled:
                db.execute("DELETE FROM eo_disabled_skills WHERE id=?",(sid,))
            else:
                db.execute("INSERT OR IGNORE INTO eo_disabled_skills VALUES (?)",(sid,))
            self.audit(db,"user skill override: "+sid)
    def disabled_scripts(self):
        with self.db() as db:
            return {r[0] for r in db.execute("SELECT id FROM eo_disabled_scripts")}
    def set_script(self,sid,enabled):
        with self.db() as db:
            if enabled: db.execute("DELETE FROM eo_disabled_scripts WHERE id=?",(sid,))
            else: db.execute("INSERT OR IGNORE INTO eo_disabled_scripts VALUES (?)",(sid,))
            self.audit(db,"user script preference changed")
    def disabled_project_skills(self,project):
        with self.db() as db:
            return {r[0] for r in db.execute("SELECT id FROM eo_disabled_project_skills WHERE project=?",(project,))}
    def set_project_skill(self,project,sid,enabled):
        with self.db() as db:
            if enabled: db.execute("DELETE FROM eo_disabled_project_skills WHERE project=? AND id=?",(project,sid))
            else: db.execute("INSERT OR IGNORE INTO eo_disabled_project_skills VALUES (?,?)",(project,sid))
            self.audit(db,"project skill preference changed")
    def skill_detail(self, sid):
        if sid in SKILLS:
            return (ROOT/"skills"/sid/"SKILL.md").read_text(encoding="utf-8")
        with self.db() as db:
            r=db.execute("SELECT value FROM eo_skills WHERE id=?",(sid,)).fetchone()
            if not r:
                raise ValueError("Unknown skill.")
            return json.loads(r[0])["text"]
    def session(self, sid, project, configuring=False):
        if not sid:
            raise ValueError("No session ID.")
        with self.db() as db:
            db.execute("INSERT INTO eo_session VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET project=excluded.project,configuring=excluded.configuring",(sid,project,int(configuring)))
    def session_info(self, sid):
        with self.db() as db:
            r=db.execute("SELECT project,configuring FROM eo_session WHERE id=?",(sid,)).fetchone()
            return dict(r) if r else {}
    def propose(self, project, origin, content):
        return self.propose_with_status(project,origin,content)[0]
    def propose_with_status(self,project,origin,content):
        content=content.strip()
        if not project or origin not in {"user","agent"} or not 1<=len(content)<=4000:
            raise ValueError("Provide a project-scoped proposal of 1–4000 characters.")
        normalized=" ".join(content.casefold().split())
        with self.db() as db:
            db.execute("BEGIN IMMEDIATE")
            for existing in db.execute("SELECT id,text FROM eo_proposals WHERE project=? AND state='pending'",(project,)):
                if " ".join(existing["text"].casefold().split())==normalized:
                    return existing["id"],False
            c=db.execute("INSERT INTO eo_proposals(project,origin,text,created) VALUES (?,?,?,?)",(project,origin,content,time.time()))
            self.audit(db,"proposal queued: "+origin)
            return c.lastrowid,True
    def proposals(self, project, state=None):
        with self.db() as db:
            q="SELECT id,origin,text,state,note FROM eo_proposals WHERE project=?"
            params=[project]
            if state:
                q+=" AND state=?";params.append(state)
            return [dict(r) for r in db.execute(q+" ORDER BY id DESC LIMIT 100",params)]
    def record(self, project, request_id, provider, model, usage, duration):
        if not request_id or not project:
            return
        def metric(*names):
            for n in names:
                v=usage.get(n) if isinstance(usage,dict) else getattr(usage,n,None)
                if isinstance(v,int) and not isinstance(v,bool) and v>=0:
                    return v
            return None
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO eo_metrics VALUES (?,?,?,?,?,?,?,?)",(request_id,project,str(model)[:160],str(provider)[:60],metric("input_tokens","prompt_tokens"),metric("output_tokens","completion_tokens"),metric("cached_tokens","cached_input_tokens","cache_read_input_tokens","cache_read_tokens"),duration if isinstance(duration,(int,float)) else None))
    def metrics(self, project):
        with self.db() as db:
            return [dict(r) for r in db.execute("SELECT provider,model,COUNT(*) AS calls,SUM(input_tokens) AS input,SUM(output_tokens) AS output,SUM(cached_tokens) AS cached FROM eo_metrics WHERE project=? GROUP BY provider,model",(project,))]
    def remember(self, project, content):
        if not 1<=len(content.strip())<=2000:
            raise ValueError("Note must contain 1–2000 characters.")
        with self.db() as db:
            db.execute("INSERT INTO eo_knowledge(project,text) VALUES (?,?)",(project,content.strip()))
            self.audit(db,"user project note")
    def knowledge(self, project):
        with self.db() as db:
            return [r[0] for r in db.execute("SELECT text FROM eo_knowledge WHERE project=? ORDER BY id DESC LIMIT 10",(project,))]
