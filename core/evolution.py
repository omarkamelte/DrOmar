"""Transactional, bounded local evolution; executable artifacts remain quarantined."""
import json
import time
from .formula import ID, validate_formula, calculate, BUILTIN
from .routing import TIERS, EFFORTS, PROVIDERS, valid_model

MAX_BATCH=3
MAX_TEXT=3000
KINDS={"agent","skill","formula","tune","defer"}
def clean_text(text,maximum=MAX_TEXT):
    if not isinstance(text,str) or not 1<=len(text.strip())<=maximum:
        raise ValueError("Invalid text size")
    return text.strip()

def _id(value):
    if not isinstance(value,str) or not ID.fullmatch(value): raise ValueError("Invalid capability ID")
    return value

def _json(value): return json.dumps(value,sort_keys=True,ensure_ascii=False)

class Evolution:
    def __init__(self,store,supported=None):
        self.s=store; self.supported=supported or (lambda p,m:None)
        with self.s.db() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS eo_scripts (id TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_tuning (id TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS eo_revisions (id INTEGER PRIMARY KEY,proposal INTEGER NOT NULL,kind TEXT NOT NULL,target TEXT NOT NULL,before_value TEXT,after_value TEXT NOT NULL,created REAL NOT NULL,rolled_back INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS eo_evolve_grants (session TEXT PRIMARY KEY,project TEXT NOT NULL,expires REAL NOT NULL);
            """)
    def authorize(self,session,project):
        with self.s.db() as db:
            db.execute("INSERT OR REPLACE INTO eo_evolve_grants VALUES (?,?,?)",(session,project,time.time()+300))
    def revoke(self,session):
        with self.s.db() as db: db.execute("DELETE FROM eo_evolve_grants WHERE session=?",(session,))
    def consume(self,session,project):
        with self.s.db() as db:
            row=db.execute("DELETE FROM eo_evolve_grants WHERE session=? AND project=? AND expires>=? RETURNING session",(session,project,time.time())).fetchone()
            return bool(row)
    def scripts(self):
        with self.s.db() as db: return {**BUILTIN,**{r[0]:json.loads(r[1]) for r in db.execute("SELECT id,value FROM eo_scripts") if r[0] not in BUILTIN}}
    def run_formula(self,aid,inputs):
        if aid in self.s.disabled_scripts(): raise ValueError("Formula disabled by user")
        spec=self.scripts().get(aid)
        if not spec: raise ValueError("Unknown formula")
        if not isinstance(inputs,dict): raise ValueError("Formula inputs must be an object")
        if aid in {"independent-events","binomial-pmf"} and any(not isinstance(inputs.get(k),(float,int)) or isinstance(inputs[k],bool) or not 0<=inputs[k]<=1 for k in ("p","q") if k in spec["variables"]):
            raise ValueError("Probability must be in [0,1]")
        return calculate(spec,inputs)
    def _prepare(self,candidate,proposal):
        if not isinstance(candidate,dict) or set(candidate)!={"kind","id","description","tier","skills","text","variables","expression","tests","model","reasoning"}:
            raise ValueError("Candidate must match the capability schema")
        kind=candidate["kind"]; aid=_id(candidate["id"])
        if kind not in KINDS: raise ValueError("Invalid capability kind")
        if kind=="defer": return None
        description=clean_text(candidate["description"],500)
        if kind=="agent":
            if aid in self.s.agents() or len(self.s.agents())>=64: raise ValueError("Duplicate agent or roster limit")
            tier=candidate["tier"]; skills=candidate["skills"]
            if tier not in TIERS or not isinstance(skills,list) or len(skills)>8 or not all(x in self.s.skill_ids() and x not in self.s.disabled_skills() for x in skills):
                raise ValueError("Unknown or disabled skill, or invalid tier")
            return "eo_agents",aid,{"id":aid,"description":description,"tier":tier,"skills":skills,"enabled":True,"reasoning":"low","model":"auto"}
        if kind=="skill":
            if aid in self.s.skill_ids() or len(self.s.skill_ids())>=128: raise ValueError("Duplicate skill or library limit")
            content=clean_text(candidate["text"])
            # External code/links and shell procedures are not installed by the automatic lane.
            if "```" in content or "http://" in content.lower() or "https://" in content.lower():
                raise ValueError("External material or executable examples require manual review")
            return "eo_skills",aid,{"description":description,"text":content,"source":"local-evolution","version":1}
        if kind=="formula":
            if aid in self.scripts() or len(self.scripts())>=128: raise ValueError("Duplicate formula or library limit")
            spec={"description":description,"variables":candidate["variables"],"expression":candidate["expression"],"tests":candidate["tests"]}
            validate_formula(spec)
            return "eo_scripts",aid,spec
        if kind=="tune":
            if aid=="principal-engineer": raise ValueError("Principal runtime settings remain user-owned")
            agent=self.s.agents().get(aid)
            if not agent or not agent["enabled"]: raise ValueError("Unknown/disabled agent")
            if proposal["origin"]!="user": raise ValueError("Automatic tuning needs comparative benchmark evidence; deferred in this preview")
            overrides=self.s.overrides().get(aid,{})
            model=candidate["model"]; effort=candidate["reasoning"]
            if {"model","reasoning"} & set(overrides): raise ValueError("User-pinned settings cannot be evolved")
            cat=self.s.catalog()
            if model not in cat.get("models",[]) or effort not in EFFORTS: raise ValueError("Unconfirmed route")
            levels=self.supported(cat.get("provider"),model)
            if effort!="low" and (not levels or effort not in levels): raise ValueError("Reasoning level not confirmed")
            return "eo_tuning",aid,{"model":model,"reasoning":effort}
        raise ValueError("Unsupported kind")
    def publish(self,project,proposal,candidate,review):
        if not isinstance(review,dict) or set(review)!={"approved","reason"} or review.get("approved") is not True or not isinstance(review.get("reason"),str) or not 1<=len(review["reason"].strip())<=3000:
            raise ValueError("Independent reviewer did not approve")
        prepared=self._prepare(candidate,proposal)
        if prepared is None: raise ValueError("Candidate deferred")
        table,aid,value=prepared
        # Table is selected from fixed trusted code; never from model-provided SQL.
        with self.s.db() as db:
            db.execute("BEGIN IMMEDIATE")
            p=db.execute("SELECT state,origin FROM eo_proposals WHERE id=? AND project=?",(proposal["id"],project)).fetchone()
            if not p or p["state"]!="pending": raise ValueError("Proposal no longer pending")
            prior=db.execute(f"SELECT value FROM {table} WHERE id=?",(aid,)).fetchone()
            if table!="eo_tuning" and prior: raise ValueError("Capability already exists")
            if table=="eo_tuning":
                pinned=db.execute("SELECT value FROM eo_overrides WHERE id=?",(aid,)).fetchone()
                if pinned and {"model","reasoning"}&set(json.loads(pinned[0])): raise ValueError("User override appeared during review")
            after=_json(value)
            db.execute(f"INSERT INTO {table} VALUES (?,?) ON CONFLICT(id) DO UPDATE SET value=excluded.value",(aid,after))
            rev=db.execute("INSERT INTO eo_revisions(proposal,kind,target,before_value,after_value,created) VALUES (?,?,?,?,?,?)",(proposal["id"],table,aid,prior[0] if prior else None,after,time.time())).lastrowid
            db.execute("UPDATE eo_proposals SET state='applied',note=? WHERE id=?",("revision "+str(rev)+"; "+review["reason"][:500],proposal["id"]))
            self.s.audit(db,"local capability published: "+aid)
            return rev
    def defer(self,project,pid,reason):
        with self.s.db() as db:
            db.execute("UPDATE eo_proposals SET note=? WHERE id=? AND project=? AND state='pending'",(str(reason)[:500],pid,project))
    def rollback(self,revision):
        with self.s.db() as db:
            db.execute("BEGIN IMMEDIATE")
            r=db.execute("SELECT * FROM eo_revisions WHERE id=? AND rolled_back=0",(revision,)).fetchone()
            if not r: raise ValueError("Unknown or already rolled-back revision")
            table=r["kind"]; aid=r["target"]
            if table not in {"eo_agents","eo_skills","eo_scripts","eo_tuning"}: raise ValueError("Invalid stored revision")
            latest=db.execute(f"SELECT value FROM {table} WHERE id=?",(aid,)).fetchone()
            if not latest or latest[0]!=r["after_value"]: raise ValueError("Newer change exists; roll it back first")
            # Do not remove a local skill still referenced by an installed local agent.
            if table=="eo_skills" and r["before_value"] is None:
                for a in db.execute("SELECT value FROM eo_agents"):
                    if aid in json.loads(a[0]).get("skills",[]): raise ValueError("Skill has dependent agents; roll those back first")
            if r["before_value"] is None: db.execute(f"DELETE FROM {table} WHERE id=?",(aid,))
            else: db.execute(f"UPDATE {table} SET value=? WHERE id=?",(r["before_value"],aid))
            db.execute("UPDATE eo_revisions SET rolled_back=1 WHERE id=?",(revision,))
            db.execute("UPDATE eo_proposals SET state='pending',note='rolled back by user' WHERE id=?",(r["proposal"],))
            self.s.audit(db,"local revision rolled back: "+str(revision))
    def run(self,project,generate,review):
        results=[]
        for proposal in list(reversed(self.s.proposals(project,"pending")))[:MAX_BATCH]:
            try:
                candidate=generate(proposal)
                prepared=self._prepare(candidate,proposal)
                if prepared is None: raise ValueError("Model deferred proposal")
                verdict=review(proposal,candidate)
                rev=self.publish(project,proposal,candidate,verdict)
                results.append({"proposal":proposal["id"],"state":"applied","revision":rev,"capability":candidate["id"]})
            except Exception as exc:
                # Do not persist arbitrary provider exception text; it can include request data.
                note=str(exc)[:300] if isinstance(exc,ValueError) else type(exc).__name__
                self.defer(project,proposal["id"],note)
                results.append({"proposal":proposal["id"],"state":"pending","reason":note})
        return results

CANDIDATE_SCHEMA={"type":"object","additionalProperties":False,"required":["kind","id","description","tier","skills","text","variables","expression","tests","model","reasoning"],"properties":{
    "kind":{"type":"string","enum":sorted(KINDS)},"id":{"type":"string"},"description":{"type":"string"},
    "tier":{"type":"string","enum":list(TIERS)},"skills":{"type":"array","items":{"type":"string"}},
    "text":{"type":"string"},"variables":{"type":"array","items":{"type":"string"}},"expression":{"type":"string"},
    "tests":{"type":"array","items":{"type":"object","additionalProperties":False,"required":["inputs","expected"],"properties":{"inputs":{"type":"object","additionalProperties":{"type":"number"}},"expected":{"type":"number"}}}},
    "model":{"type":"string"},"reasoning":{"type":"string"}}}
REVIEW_SCHEMA={"type":"object","additionalProperties":False,"required":["approved","reason"],"properties":{"approved":{"type":"boolean"},"reason":{"type":"string"}}}
