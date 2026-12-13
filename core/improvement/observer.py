"""Deterministic observations and threshold rules; not self-training."""
import hashlib
from .evidence import Evidence,ident
from .policy import policy

# Only categories from the native tool interface are recorded; never arguments.
FAILURE_TOOLS={"terminal","delegate_task","read_file","search_files","skill_view","dromar_calculate","dromar_skill","browser_exec","web_search"}
def opportunity_text(kind,subject):
    if kind=="tool-failure":
        return f"Investigate repeated {subject} failures and propose a reusable prevention or recovery workflow. Use evidence; do not assume a root cause."
    if kind=="extra-skill":
        return f"Review recurring on-demand use of {subject}; determine whether its capability reference or workflow can be made easier to discover. Do not preload skill bodies."
    if kind=="agent-failure":
        return f"Review repeated execution failures for {subject}; examine task fit, routing and validation before suggesting changes."
    return None

class Observer:
    def __init__(self,store):
        self.s=store;self.e=Evidence(store)
    def harvest(self,project):
        if policy(self.s).mode=="off": return 0
        count=0
        for row in self.e.counts(project):
            kind,subject,n=row["kind"],row["subject"],row["occurrences"]
            text=opportunity_text(kind,subject)
            if not text or n<3: continue
            # Atomic link + dedup. User dismissal/publication does not recreate the same proposal.
            with self.s.db() as db:
                db.execute("BEGIN IMMEDIATE")
                if db.execute("SELECT 1 FROM eo_opportunity_links WHERE project=? AND kind=? AND subject=?",(project,kind,subject)).fetchone(): continue
                prior=db.execute("SELECT id FROM eo_proposals WHERE project=? AND text=? ORDER BY id DESC LIMIT 1",(project,text)).fetchone()
                if prior: pid=prior[0]
                else:
                    import time
                    pid=db.execute("INSERT INTO eo_proposals(project,origin,text,created) VALUES (?,?,?,?)",(project,"agent",text,time.time())).lastrowid
                    count+=1
                    self.s.audit(db,"passive improvement opportunity")
                db.execute("INSERT INTO eo_opportunity_links VALUES (?,?,?,?)",(project,kind,subject,pid))
        return count
    def tool(self,project,name,event,status):
        if name in {"engomar_calculate","engomar_skill"}: name="dromar_"+name[8:]
        if name in FAILURE_TOOLS and status in {"error","failed","timeout","blocked"}:
            # Approval denials and blocked actions are not errors to optimize around.
            if status=="blocked": return
            self.e.add(project,"tool-failure",name,event,status="failed")
    def mission(self,project,m):
        if policy(self.s).mode=="off": return 0
        key=m.observation_id
        for sid,c in m.children.items():
            role=c.get("role")
            if not ident(role): continue
            req=[r for (s,_),r in m.requests.items() if s==sid]
            models={r[0] for r in req}
            model=next(iter(models)) if len(models)==1 else ""
            values=[total if total is not None else i+o if i is not None and o is not None else None for _,i,o,total in req]
            tokens=sum(values) if values and all(x is not None for x in values) else None
            status=c.get("status","unknown")
            if status in {"error","timeout"}: status="failed"
            self.e.add(project,"agent-run",role,key+":"+sid,model,tokens,status)
            if status in {"failed","error","timeout"}: self.e.add(project,"agent-failure",role,key+":"+sid,status="failed")
        for role,skill in m.extra_capabilities:
            if ident(skill) and role: self.e.add(project,"extra-skill",skill,key+":"+role)
        return self.harvest(project)
