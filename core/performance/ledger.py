"""Durable mission/task/request ledger. Metadata only; no prompts or tool results."""
import hashlib
import time
import math
from ..mission import number

def digest(value):return hashlib.sha256(str(value).encode("utf-8")).hexdigest()
def duration(value):
    return float(value) if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value) and value>=0 else None
from ..accounting import breakdown as raw_breakdown, merge, sql_total, sql_full

def breakdown(usage):
    i,o,c,r,t=raw_breakdown(usage)
    return i,o,c,r,t if t is not None else i+o if i is not None and o is not None else None

class Ledger:
    def __init__(self,store):
        self.s=store
        with store.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS eo_missions (id INTEGER PRIMARY KEY,key TEXT UNIQUE NOT NULL,project TEXT NOT NULL,session TEXT NOT NULL,kind TEXT NOT NULL DEFAULT 'mission',state TEXT NOT NULL,started REAL NOT NULL,finished REAL);
            CREATE TABLE IF NOT EXISTS eo_task_runs (id INTEGER PRIMARY KEY,mission INTEGER NOT NULL,task TEXT NOT NULL,agent TEXT NOT NULL,status TEXT NOT NULL,started REAL,finished REAL,effort TEXT,UNIQUE(mission,task));
            CREATE TABLE IF NOT EXISTS eo_api_usage (mission INTEGER NOT NULL,task TEXT NOT NULL,request TEXT NOT NULL,provider TEXT,model TEXT,input_tokens INTEGER,output_tokens INTEGER,cached_tokens INTEGER,reasoning_tokens INTEGER,total_tokens INTEGER,duration REAL,created REAL NOT NULL,effort TEXT,PRIMARY KEY(mission,task,request));
            CREATE TABLE IF NOT EXISTS eo_skill_usage (mission INTEGER NOT NULL,task TEXT NOT NULL,skill TEXT NOT NULL,event TEXT NOT NULL,PRIMARY KEY(mission,task,skill,event));
            CREATE TABLE IF NOT EXISTS eo_contributions (mission INTEGER NOT NULL,task TEXT NOT NULL,kind TEXT NOT NULL,source TEXT NOT NULL,PRIMARY KEY(mission,task,kind,source));
            CREATE TABLE IF NOT EXISTS eo_votes (mission INTEGER NOT NULL,kind TEXT NOT NULL,target TEXT NOT NULL,rating INTEGER NOT NULL CHECK(rating IN(-2,-1,1,2)),reason TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(mission,kind,target));
            CREATE TABLE IF NOT EXISTS eo_proposal_links (project TEXT NOT NULL,proposal INTEGER NOT NULL,kind TEXT NOT NULL,target TEXT NOT NULL,source TEXT NOT NULL,PRIMARY KEY(project,proposal,kind,target));
            CREATE TABLE IF NOT EXISTS eo_usage_conflicts (mission INTEGER NOT NULL,task TEXT NOT NULL,request TEXT NOT NULL,field TEXT NOT NULL,PRIMARY KEY(mission,task,request,field));
            CREATE TABLE IF NOT EXISTS eo_turn_links (session TEXT NOT NULL,turn TEXT NOT NULL,mission INTEGER NOT NULL,PRIMARY KEY(session,turn,mission));
            CREATE TABLE IF NOT EXISTS eo_unmatched_events (event TEXT PRIMARY KEY,kind TEXT NOT NULL,created REAL NOT NULL);
            CREATE INDEX IF NOT EXISTS eo_missions_project ON eo_missions(project,id);
            CREATE INDEX IF NOT EXISTS eo_tasks_agent ON eo_task_runs(agent,mission);
            CREATE INDEX IF NOT EXISTS eo_votes_target ON eo_votes(kind,target,mission);
            """)
    def begin(self,m):
        with self.s.db() as db:
            db.execute("INSERT OR IGNORE INTO eo_missions(key,project,session,state,started) VALUES (?,?,?,'running',?)",(m.observation_id,m.project,digest(m.session),time.time()))
            mid=db.execute("SELECT id FROM eo_missions WHERE key=?",(m.observation_id,)).fetchone()[0]
            db.execute("INSERT OR IGNORE INTO eo_task_runs(mission,task,agent,status,started,finished,effort) VALUES (?,?,?,'running',?,NULL,?)",(mid,digest(m.session),"principal-engineer",time.time(),m.effort))
            for turn in m.parent_turns:
                db.execute("INSERT OR IGNORE INTO eo_turn_links VALUES (?,?,?)",(digest(m.session),digest(turn),mid))
        m.ledger_id=mid
        return mid
    def child(self,m,sid):
        if not getattr(m,"ledger_id",None) or sid not in m.children:return
        c=m.children[sid]
        status=c["status"] if c["status"] in {"running","completed","failed","error","timeout","cancelled","interrupted"} else "unknown"
        with self.s.db() as db:
            db.execute("""INSERT INTO eo_task_runs(mission,task,agent,status,started,finished,effort) VALUES (?,?,?,?,?,?,?) ON CONFLICT(mission,task) DO UPDATE SET status=excluded.status,finished=COALESCE(eo_task_runs.finished,excluded.finished)""",(m.ledger_id,digest(sid),c.get("role") or "unattributed",status,time.time(),None if status=="running" else time.time(),None))
            if status=="completed":
                db.execute("INSERT OR IGNORE INTO eo_contributions VALUES (?,?,?,?)",(m.ledger_id,digest(sid),"task-completed","host-receipt"))
    def unmatched(self,session,turn,delegation):
        with self.s.db() as db:
            db.execute("INSERT OR IGNORE INTO eo_unmatched_events VALUES (?,'continuation',?)",(digest((session,turn,delegation)),time.time()))
            db.execute("DELETE FROM eo_unmatched_events WHERE rowid IN (SELECT rowid FROM eo_unmatched_events ORDER BY created DESC LIMIT -1 OFFSET 1000)")
    def recover_receipt(self,sid,turn,rid,provider,model,usage,elapsed=None,effort=None):
        """Enrich only a uniquely identified existing request after restart/eviction."""
        if not sid or not rid:return False
        with self.s.db() as db:
            rows=db.execute("SELECT DISTINCT u.mission FROM eo_api_usage u WHERE u.task=? AND u.request=?",(digest(sid),digest(rid))).fetchall()
            if len(rows)!=1:return False
            mid=rows[0][0]
            if turn:
                linked=db.execute("SELECT mission FROM eo_turn_links WHERE session=? AND turn=?",(digest(sid),digest(turn))).fetchall()
                if linked and (len(linked)!=1 or linked[0][0]!=mid):return False
                parent=db.execute("SELECT session FROM eo_missions WHERE id=?",(mid,)).fetchone()
                if parent and parent[0]==digest(sid) and not linked:return False
        from types import SimpleNamespace
        m=SimpleNamespace(ledger_id=mid,receipt_conflicts=set())
        self.api(m,sid,rid,provider,model,usage,elapsed,effort)
        return True
    def api(self,m,sid,rid,provider,model,usage,elapsed=None,effort=None):
        if not getattr(m,"ledger_id",None) or not rid:return
        task=digest(sid)
        with self.s.db() as db:
            if not db.execute("SELECT 1 FROM eo_task_runs WHERE mission=? AND task=?",(m.ledger_id,task)).fetchone():return
            request=digest(rid)
            fields=("provider","model","input_tokens","output_tokens","cached_tokens","reasoning_tokens","total_tokens","duration","effort")
            incoming=(str(provider)[:60] if provider else None,str(model)[:160] if model else None,*raw_breakdown(usage),duration(elapsed),str(effort)[:30] if effort else None)
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT "+",".join(fields)+" FROM eo_api_usage WHERE mission=? AND task=? AND request=?",(m.ledger_id,task,request)).fetchone()
            if row is None:
                db.execute("INSERT INTO eo_api_usage VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",(m.ledger_id,task,request,*incoming[:-1],time.time(),incoming[-1]))
            else:
                previous=tuple(row[k] for k in fields)
                values,conflicts=merge(previous,incoming)
                if values!=previous:db.execute("UPDATE eo_api_usage SET "+",".join(k+"=?" for k in fields)+" WHERE mission=? AND task=? AND request=?",(*values,m.ledger_id,task,request))
                for idx in conflicts:
                    db.execute("INSERT OR IGNORE INTO eo_usage_conflicts VALUES (?,?,?,?)",(m.ledger_id,task,request,fields[idx]))
                if conflicts:m.receipt_conflicts.add((sid,rid))
    def skill(self,m,sid,skill,event):
        if not getattr(m,"ledger_id",None) or not event or not skill:return
        with self.s.db() as db:
            db.execute("INSERT OR IGNORE INTO eo_skill_usage VALUES (?,?,?,?)",(m.ledger_id,digest(sid),skill,digest(event)))
            db.execute("INSERT OR IGNORE INTO eo_contributions VALUES (?,?,?,?)",(m.ledger_id,digest(sid),"skill-loaded",skill))
    def contribution(self,m,sid,kind,event):
        if not getattr(m,"ledger_id",None) or not event:return
        with self.s.db() as db:db.execute("INSERT OR IGNORE INTO eo_contributions VALUES (?,?,?,?)",(m.ledger_id,digest(sid),kind,digest(event)))
    def start_aux(self,project,session,key):
        with self.s.db() as db:
            return db.execute("INSERT INTO eo_missions(key,project,session,kind,state,started) VALUES (?,?,?,'evolution','running',?)",(key,project,digest(session),time.time())).lastrowid
    def aux_call(self,mid,role,rid,provider,model,usage,elapsed,status):
        with self.s.db() as db:
            task=digest(rid);now=time.time();d=duration(elapsed)
            db.execute("INSERT OR IGNORE INTO eo_task_runs(mission,task,agent,status,started,finished,effort) VALUES (?,?,?,?,?,?,NULL)",(mid,task,role,status,now-(d or 0),now))
            db.execute("INSERT OR IGNORE INTO eo_api_usage VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",(mid,task,digest(rid),provider,model,*breakdown(usage),d,now,None))
            if status=="completed":db.execute("INSERT OR IGNORE INTO eo_contributions VALUES (?,?,?,?)",(mid,task,"evolution-call-completed","host-receipt"))
    def finish_aux(self,mid,state):
        with self.s.db() as db:db.execute("UPDATE eo_missions SET state=?,finished=? WHERE id=?",(state,time.time(),mid))
    def finish(self,m,status="completed"):
        if not getattr(m,"ledger_id",None):return
        for sid in m.children:self.child(m,sid)
        with self.s.db() as db:
            for idx,e in enumerate(m.expected):
                if e["child"] is None:
                    db.execute("INSERT OR IGNORE INTO eo_task_runs(mission,task,agent,status,started,finished,effort) VALUES (?,?,?,?,NULL,NULL,NULL)",(m.ledger_id,digest("dispatch:"+str(idx)),e["step"]["role"],"rejected" if e["rejected"] else "unlinked"))
            db.execute("UPDATE eo_missions SET state=?,finished=? WHERE id=? AND state='running'",(status,time.time(),m.ledger_id))
            db.execute("UPDATE eo_task_runs SET status=?,finished=? WHERE mission=? AND task=? AND status='running'",(status,time.time(),m.ledger_id,digest(m.session)))
            if status=="completed":
                db.execute("INSERT OR IGNORE INTO eo_contributions VALUES (?,?,?,?)",(m.ledger_id,digest(m.session),"response-completed","host-turn"))
    def find(self,project,mid):
        with self.s.db() as db:
            row=db.execute("SELECT * FROM eo_missions WHERE project=? AND id=?",(project,mid)).fetchone()
            if not row:raise ValueError("Unknown mission in this project")
            return dict(row)
    def latest(self,project,session,mid=None):
        with self.s.db() as db:
            if mid is not None:
                row=db.execute("SELECT * FROM eo_missions WHERE project=? AND id=? AND state!='running' AND kind='mission'",(project,mid)).fetchone()
            else:
                row=db.execute("SELECT * FROM eo_missions WHERE project=? AND session=? AND state!='running' AND kind='mission' ORDER BY finished DESC,id DESC LIMIT 1",(project,digest(session))).fetchone()
            if not row:raise ValueError("No completed recorded mission. Use usage all or specify #mission.")
            return dict(row)
    def vote(self,project,session,kind,target,rating,reason="",mid=None):
        if kind not in {"mission","agent","skill","task"} or rating not in {-2,-1,1,2}:raise ValueError("Invalid rating")
        if kind=="task":
            with self.s.db() as db:
                task=db.execute("SELECT t.mission FROM eo_task_runs t JOIN eo_missions m ON m.id=t.mission WHERE m.project=? AND t.id=? AND t.status NOT IN ('unlinked','rejected') AND m.state!='running' AND m.kind='mission'",(project,int(target))).fetchone()
                if not task or mid is not None and mid!=task[0]:raise ValueError("Unknown completed task in this project")
                mid=task[0]
        row=self.latest(project,session,mid);mid=row["id"]
        with self.s.db() as db:
            if kind=="agent" and not db.execute("SELECT 1 FROM eo_task_runs WHERE mission=? AND agent=? AND status NOT IN ('unlinked','rejected')",(mid,target)).fetchone():raise ValueError("Agent did not participate in this mission")
            if kind=="skill" and not db.execute("SELECT 1 FROM eo_skill_usage WHERE mission=? AND skill=?",(mid,target)).fetchone():raise ValueError("Skill was not recorded as used in this mission")
            db.execute("INSERT INTO eo_votes VALUES (?,?,?,?,?,?) ON CONFLICT(mission,kind,target) DO UPDATE SET rating=excluded.rating,reason=excluded.reason,created=excluded.created",(mid,kind,target,rating,reason[:1000],time.time()))
        return mid
    def suggest(self,project,kind,target,text):
        if not 1<=len(text.strip())<=3500:raise ValueError("Provide a suggestion of 1–3500 characters")
        pid,new=self.s.propose_with_status(project,"user",f"[{kind}:{target}] "+text)
        with self.s.db() as db:db.execute("INSERT OR IGNORE INTO eo_proposal_links VALUES (?,?,?,?,?)",(project,pid,kind,target,"user"))
        return pid,new
    def skill_ids(self,project):
        with self.s.db() as db:return {r[0] for r in db.execute("SELECT DISTINCT skill FROM eo_skill_usage u JOIN eo_missions m ON m.id=u.mission WHERE m.project=?",(project,))}
