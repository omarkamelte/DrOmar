"""Plain-text panels; metadata is not injected into normal prompts."""
import json
from .policy import policy
from .evidence import Evidence
from .development import Development
from ..ui.reports import report as frame, clean

def plan(store,project):
    p=policy(store);e=Evidence(store);d=Development(store)
    rows=store.proposals(project);drafts=d.drafts(project)
    counts={(r["kind"],r["subject"]):r["occurrences"] for r in e.counts(project)}
    with store.db() as db:
        links={r["proposal"]:(r["kind"],r["subject"]) for r in db.execute("SELECT kind,subject,proposal FROM eo_opportunity_links WHERE project=?",(project,))}
        targets={}
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='eo_proposal_links'").fetchone():
            for r in db.execute("SELECT proposal,kind,target,source FROM eo_proposal_links WHERE project=?",(project,)):
                targets.setdefault(r["proposal"],[]).append(f"{r['kind']}:{r['target']} ({r['source']})")
    lines=[f"Mode: {p.mode} | Budget ceiling: {p.budget:,} (soft) | Max: {p.max_proposals} proposals",f"Pending: {sum(r['state']=='pending' for r in rows)} | Drafts: {sum(r['id'] in drafts and r['state']=='pending' for r in rows)}"]
    for r in rows:
        state="DRAFT" if r["state"]=="pending" and r["id"] in drafts else r["state"].upper()
        link=links.get(r["id"])
        evidence=f" | Evidence: {counts.get(link,0)} observations" if link else " | User/agent suggestion; unverified"
        if r["id"] in targets:evidence=" | "+", ".join(targets[r["id"]])
        lines.append(f"P{r['id']:02d} [{state}]{evidence}")
        lines.append("  "+clean(r["text"],300))
        if r["note"]: lines.append("  "+clean(r["note"],180))
    if not rows: lines.append("No proposals yet. Passive observation uses no model calls.")
    lines.extend(["View: Config DrOmar > show evidence | show performance | show draft P01",
                  "Develop selected: /dromar evolve P01 budget 5000 allow-soft",
                  "Approve DrOmar P01 | Reject DrOmar P01 | Feedback DrOmar good/bad",
                  "Soft budget: input estimate + output caps + observed usage; a strict total cap is unavailable.",
                  "At most 2 model calls per selected proposal. No automatic development or publication."])
    return frame("Evolution Plan",lines)

def evidence_view(store,project):
    e=Evidence(store);rows=e.counts(project)
    return frame("Evidence",[f"{r['kind']} | {r['subject']} | {r['occurrences']}" for r in rows[:50]] or ["No observations yet."])

def performance_view(store,project):
    e=Evidence(store);rows=e.performance(project)
    lines=[]
    for r in rows:
        avg=f"{r['mean_tokens']:,.0f}" if r['mean_tokens'] is not None else "not reported"
        lines.append(f"{r['agent']} | {r['model'] or 'not reported'} | runs {r['runs']} | completed {r['completed']} | failed {r['failed']} | mean tokens {avg} ({r['measured']} measured)")
    f=e.feedback_counts(project)
    lines+=["Completion is not correctness. Workloads may differ; no automatic route changes.",f"User mission feedback: good {f.get('good',0)} | bad {f.get('bad',0)}"]
    return frame("Performance",lines)

def report(result):
    lines=[]
    for row in result["results"]:
        lines.append(f"P{row['proposal']:02d} | {row['state'].upper()} | "+clean(row.get("capability",row.get("reason","")),200))
    lines.append(f"Model calls: {result['calls']} | Reported tokens: {result['observed']:,} / {result['budget']:,} soft target")
    if result["stopped"]: lines.append("Stopped: "+clean(result["reason"]))
    if result["usage_incomplete"]: lines.append("Actual usage incomplete; reported tokens are a lower bound.")
    lines.append("Review drafts before Approve DrOmar Pxx. Nothing published automatically.")
    return frame("Development",lines)
