"""Explicit, selected development and separate publication; no background worker."""
import json
import time
from uuid import uuid4
from .policy import policy
from .budget import Budget
from ..evolution import Evolution

class Development:
    def __init__(self,store,supported=None):
        self.s=store;self.e=Evolution(store,supported)
        with store.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS eo_drafts(project TEXT NOT NULL,proposal INTEGER NOT NULL,proposal_text TEXT NOT NULL,candidate TEXT NOT NULL,verdict TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(project,proposal));
            CREATE TABLE IF NOT EXISTS eo_development_runs(id TEXT PRIMARY KEY,project TEXT NOT NULL,selection TEXT NOT NULL,budget INTEGER NOT NULL,calls INTEGER NOT NULL DEFAULT 0,observed INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL,created REAL NOT NULL);
            CREATE UNIQUE INDEX IF NOT EXISTS eo_one_development ON eo_development_runs(project) WHERE state='running';
            """)
    def drafts(self,project):
        with self.s.db() as db:
            return {r["proposal"]:dict(r) for r in db.execute("SELECT * FROM eo_drafts WHERE project=?",(project,))}
    def proposal(self,project,pid):
        with self.s.db() as db:
            r=db.execute("SELECT id,project,origin,text,state,note FROM eo_proposals WHERE project=? AND id=?",(project,pid)).fetchone()
            if not r: raise ValueError("Unknown proposal in this project")
            return dict(r)
    def run(self,project,selection,generate,review):
        p=policy(self.s)
        if p.mode=="off": raise ValueError("Evolution is off; enable passive or budgeted in Config")
        if not selection.allow_soft: raise ValueError("Strict total-token limits are unavailable in Hermes. No calls made. Add allow-soft only if you accept the estimated budget and possible overrun.")
        if not 1<=len(selection.ids)<=p.max_proposals or not 1<=selection.budget<=p.budget: raise ValueError("Selection exceeds your saved proposal or budget limit")
        if len(set(selection.ids))!=len(selection.ids) or any(not isinstance(i,int) or isinstance(i,bool) or i<1 for i in selection.ids): raise ValueError("Select distinct positive proposal IDs")
        proposals=[self.proposal(project,i) for i in selection.ids]
        existing=self.drafts(project)
        if any(x["state"]!="pending" or x["id"] in existing for x in proposals): raise ValueError("Select pending proposals without drafts. View or approve existing drafts first.")
        run_id=uuid4().hex
        with self.s.db() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM eo_development_runs WHERE project=? AND state='running'",(project,)).fetchone(): raise ValueError("A development run is already active; inspect runs before proceeding")
            for pid in selection.ids:
                row=db.execute("SELECT state FROM eo_proposals WHERE project=? AND id=?",(project,pid)).fetchone()
                if not row or row[0]!="pending" or db.execute("SELECT 1 FROM eo_drafts WHERE project=? AND proposal=?",(project,pid)).fetchone(): raise ValueError("Selection changed; view the plan again")
            db.execute("INSERT INTO eo_development_runs(id,project,selection,budget,state,created) VALUES (?,?,?,?,?,?)",(run_id,project,json.dumps(selection.ids),selection.budget,"running",time.time()))
        budget=Budget(selection.budget,2*len(proposals))
        results=[]
        try:
            for prop in proposals:
                if budget.stopped: break
                try:
                    current_policy=policy(self.s)
                    if current_policy.mode=="off" or current_policy.budget<selection.budget:
                        budget.abort("User policy changed; further calls stopped",unknown_usage=False)
                        raise ValueError(budget.reason)
                    candidate=generate(prop,budget)
                    if self.e._prepare(candidate,prop) is None: raise ValueError("Candidate deferred")
                    current_policy=policy(self.s)
                    if current_policy.mode=="off" or current_policy.budget<selection.budget:
                        budget.abort("User policy changed; further calls stopped",unknown_usage=False)
                        raise ValueError(budget.reason)
                    verdict=review(prop,candidate,budget)
                    if not isinstance(verdict,dict) or set(verdict)!={"approved","reason"} or verdict["approved"] is not True or not isinstance(verdict["reason"],str) or not 1<=len(verdict["reason"].strip())<=3000:
                        raise ValueError("Independent reviewer did not approve")
                    if budget.stopped: raise ValueError(budget.reason)
                    with self.s.db() as db:
                        db.execute("BEGIN IMMEDIATE")
                        current=db.execute("SELECT state,text FROM eo_proposals WHERE id=? AND project=?",(prop["id"],project)).fetchone()
                        if not current or current[0]!="pending" or current[1]!=prop["text"]: raise ValueError("Proposal changed")
                        db.execute("INSERT INTO eo_drafts VALUES (?,?,?,?,?,?)",(project,prop["id"],prop["text"],json.dumps(candidate,ensure_ascii=False),json.dumps(verdict,ensure_ascii=False),time.time()))
                        self.s.audit(db,"local draft staged")
                    results.append({"proposal":prop["id"],"state":"draft","capability":candidate["id"]})
                except Exception as exc:
                    note=str(exc)[:250] if isinstance(exc,ValueError) else type(exc).__name__
                    self.e.defer(project,prop["id"],note)
                    results.append({"proposal":prop["id"],"state":"pending","reason":note})
                    if budget.stopped or "budget" in note.lower(): break
        finally:
            with self.s.db() as db:
                db.execute("UPDATE eo_development_runs SET calls=?,observed=?,state=? WHERE id=?",(budget.calls,budget.observed,"stopped" if budget.stopped else "finished",run_id))
        return {"results":results,"calls":budget.calls,"observed":budget.observed,"budget":budget.limit,"usage_incomplete":budget.unknown_usage,"stopped":budget.stopped,"reason":budget.reason}
    def approve(self,project,pid):
        if policy(self.s).mode=="off": raise ValueError("Evolution is off")
        draft=self.drafts(project).get(pid)
        if not draft: raise ValueError("No reviewed draft")
        p=self.proposal(project,pid)
        if p["text"]!=draft["proposal_text"] or p["state"]!="pending": raise ValueError("Stale draft")
        revision=self.e.publish(project,p,json.loads(draft["candidate"]),json.loads(draft["verdict"]))
        with self.s.db() as db: db.execute("DELETE FROM eo_drafts WHERE project=? AND proposal=?",(project,pid))
        return revision
    def reject(self,project,pid):
        with self.s.db() as db:
            db.execute("BEGIN IMMEDIATE")
            cur=db.execute("UPDATE eo_proposals SET state='rejected',note='dismissed by user' WHERE project=? AND id=? AND state='pending'",(project,pid))
            if not cur.rowcount: raise ValueError("No pending proposal")
            db.execute("DELETE FROM eo_drafts WHERE project=? AND proposal=?",(project,pid))
            self.s.audit(db,"user dismissed proposal")
    def show_draft(self,project,pid):
        d=self.drafts(project).get(pid)
        if not d: raise ValueError("No reviewed draft for this proposal")
        return {"candidate":json.loads(d["candidate"]),"review":json.loads(d["verdict"])}
    def runs(self,project):
        with self.s.db() as db:
            return [dict(r) for r in db.execute("SELECT id,selection,budget,calls,observed,state FROM eo_development_runs WHERE project=? ORDER BY created DESC LIMIT 20",(project,))]
