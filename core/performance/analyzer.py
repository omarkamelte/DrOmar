"""Evidence-linked suggestions; does not change routes or capabilities."""
import time
from ..improvement.policy import policy

def analyze(store,project):
    if policy(store).mode=="off":return 0
    cfg=store.setting("performance_thresholds",{})
    minimum=int(cfg.get("minimum_votes",10));rate=int(cfg.get("satisfaction",70));negative=int(cfg.get("negative_votes",3));failures=int(cfg.get("failures",3))
    count=0
    with store.db() as db:
        db.execute("BEGIN IMMEDIATE")
        def add(kind,target,rule,description):
            nonlocal count
            source="perf:"+rule
            if db.execute("SELECT 1 FROM eo_proposal_links WHERE project=? AND kind=? AND target=? AND source=?",(project,kind,target,source)).fetchone():return
            text=f"[{kind}:{target}] {description}"
            p=db.execute("INSERT INTO eo_proposals(project,origin,text,created) VALUES (?,?,?,?)",(project,"agent",text,time.time())).lastrowid
            db.execute("INSERT INTO eo_proposal_links VALUES (?,?,?,?,?)",(project,p,kind,target,source));count+=1
        for r in db.execute("SELECT v.kind,v.target,COUNT(*) n,SUM(v.rating>0) positive,SUM(v.rating<0) negative FROM eo_votes v JOIN eo_missions m ON m.id=v.mission WHERE m.project=? AND v.kind IN ('agent','skill') GROUP BY v.kind,v.target",(project,)).fetchall():
            if r["kind"]=="skill" and r["negative"]>=negative:
                add("skill",r["target"],"negative","Review skill quality based on repeated negative user ratings; inspect direct evidence before changes.")
            if r["kind"]=="agent" and r["n"]>=minimum and 100*r["positive"]/r["n"]<rate:
                add("agent",r["target"],"satisfaction","Investigate low direct user satisfaction; compare task fit, skills and model routing. No automatic tuning.")
        for r in db.execute("SELECT t.agent,COUNT(*) n FROM eo_task_runs t JOIN eo_missions m ON m.id=t.mission WHERE m.project=? AND t.status IN ('failed','error','timeout') AND t.agent!='unattributed' GROUP BY t.agent HAVING COUNT(*)>=?",(project,failures)).fetchall():
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='eo_opportunity_links'").fetchone() or not db.execute("SELECT 1 FROM eo_opportunity_links WHERE project=? AND kind='agent-failure' AND subject=?",(project,r["agent"])).fetchone():
                add("agent",r["agent"],"failures","Investigate repeated observed task failures. Determine cause before changing routing or skills.")
        for r in db.execute("SELECT t.agent,COUNT(*) n FROM eo_votes v JOIN eo_task_runs t ON CAST(t.id AS TEXT)=v.target AND t.mission=v.mission JOIN eo_missions m ON m.id=t.mission WHERE m.project=? AND v.kind='task' AND v.rating<0 AND t.agent!='unattributed' GROUP BY t.agent HAVING COUNT(*)>=?",(project,negative)).fetchall():
            add("agent",r["agent"],"negative-task","Investigate repeated negative ratings on individual tasks. Review evidence, not token count alone.")
        # Attach already-existing passive observer proposals to stable targets.
        for r in db.execute("SELECT kind,subject,proposal FROM eo_opportunity_links WHERE project=? AND kind IN ('agent-failure','extra-skill')",(project,)).fetchall() if db.execute("SELECT 1 FROM sqlite_master WHERE name='eo_opportunity_links'").fetchone() else []:
            db.execute("INSERT OR IGNORE INTO eo_proposal_links VALUES (?,?,?,?,?)",(project,r["proposal"],"agent" if r["kind"]=="agent-failure" else "skill",r["subject"],"observer"))
    return count
