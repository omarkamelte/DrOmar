"""SQL reports; no inference, no transcript reads."""
from ..ui.reports import clean, execution, report, satisfaction, usage_rows
from ..usage import uncached

RATINGS={"vgood":2,"good":1,"bad":-1,"vbad":-2}
def votes(db,project,kind,target):
    rows=db.execute("SELECT v.rating,COUNT(*) FROM eo_votes v JOIN eo_missions m ON m.id=v.mission WHERE m.project=? AND v.kind=? AND v.target=? GROUP BY v.rating",(project,kind,target))
    return dict(rows)
def vote_line(v):
    n=sum(v.values())
    score=sum(k*c for k,c in v.items())/n if n else None
    positive=(v.get(2,0)+v.get(1,0))*100/n if n else None
    return " ".join(f"{k} {v.get(x,0)}" for k,x in RATINGS.items())+(f" | Satisfaction {positive:.1f}% | Score {score:+.2f}" if n else " | Not rated")
def token(value):
    return f"{value:,}" if value is not None else "not reported"
def usage(db,project,aid=None,mid=None):
    where="m.project=?";params=[project]
    if aid is not None:where+=" AND t.agent=?";params.append(aid)
    if mid is not None:where+=" AND m.id=?";params.append(mid)
    return dict(db.execute("SELECT COUNT(u.request) calls,COUNT(u.total_tokens) measured,COUNT(u.input_tokens) input_measured,COUNT(u.output_tokens) output_measured,SUM(u.input_tokens) input,SUM(u.output_tokens) output,SUM(u.cached_tokens) cached,SUM(u.reasoning_tokens) reasoning,SUM(u.total_tokens) total,COUNT(u.cached_tokens) cache_measured,COUNT(u.reasoning_tokens) reasoning_measured FROM eo_api_usage u JOIN eo_missions m ON m.id=u.mission JOIN eo_task_runs t ON t.mission=u.mission AND t.task=u.task WHERE "+where,params).fetchone())
def usage_line(u):
    return f"{token(u['total'])} tokens | {u['measured']}/{u['calls']} calls measured"+(" | partial" if u["measured"]!=u["calls"] else "")
def suggestions(store,project,kind=None,target=None):
    with store.db() as db:
        if kind:
            rows=db.execute("SELECT DISTINCT p.id,p.state,p.text FROM eo_proposals p JOIN eo_proposal_links l ON l.proposal=p.id AND l.project=p.project WHERE p.project=? AND l.kind=? AND l.target=? ORDER BY p.id DESC LIMIT 100",(project,kind,target)).fetchall()
        else:
            rows=db.execute("SELECT id,state,text FROM eo_proposals WHERE project=? ORDER BY id DESC LIMIT 100",(project,)).fetchall()
        return [f"P{r['id']:02d} [{r['state']}] {clean(r['text'],250)}" for r in rows]
def agent_details(store,project,aid=None):
    agents=store.agents();lines=["Current project | observed usage since v0.10.0; includes approved evolution"]
    with store.db() as db:
        for k,a in agents.items():
            if aid is not None and aid!=k:continue
            t=dict(db.execute("SELECT COUNT(*) tasks,COUNT(DISTINCT t.mission) requests,SUM(CASE WHEN t.status='completed' THEN 1 ELSE 0 END) completed,SUM(CASE WHEN t.status IN ('failed','error','timeout') THEN 1 ELSE 0 END) failed,AVG(CASE WHEN t.finished IS NOT NULL THEN t.finished-t.started END) seconds FROM eo_task_runs t JOIN eo_missions m ON m.id=t.mission WHERE m.project=? AND t.agent=?",(project,k)).fetchone())
            u=usage(db,project,k);v=votes(db,project,"agent",k)
            name=a.get("name",k);original=a.get("original_name",name)
            lines.append(f"{name}"+(f" ({original})" if original!=name else "")+f" | {t['requests']} requests · {t['tasks']} tasks · turns recorded as completed: {t['completed'] or 0} · failed: {t['failed'] or 0}")
            lines.append("  "+usage_line(u)+" | "+vote_line(v))
            task_votes=dict(db.execute("SELECT v.rating,COUNT(*) FROM eo_votes v JOIN eo_task_runs t ON CAST(t.id AS TEXT)=v.target AND t.mission=v.mission JOIN eo_missions m ON m.id=t.mission WHERE m.project=? AND t.agent=? AND v.kind='task' GROUP BY v.rating",(project,k)))
            if task_votes and not aid:lines.append("  Task votes: "+vote_line(task_votes))
            pending=db.execute("SELECT COUNT(DISTINCT l.proposal) FROM eo_proposal_links l JOIN eo_proposals p ON p.id=l.proposal WHERE l.project=? AND l.kind='agent' AND l.target=? AND p.state='pending'",(project,k)).fetchone()[0]
            if pending:lines.append(f"  {pending} pending suggestions")
            if aid:
                lines.extend(usage_rows([tuple(c)[3:] for c in call_rows(db,project,agent=k)])[1:])
                lines.append("Task-specific votes: "+vote_line(task_votes))
                lines.append(f"Agent-rated requests: {sum(v.values())}; task-rated tasks: {sum(task_votes.values())}")
                lines.append(f"Mean observed task duration: {t['seconds']:.1f}s" if t['seconds'] is not None else "Duration not reported")
                measured=db.execute("SELECT COUNT(*) FROM (SELECT t.mission,t.task FROM eo_task_runs t JOIN eo_missions m ON m.id=t.mission JOIN eo_api_usage u ON u.mission=t.mission AND u.task=t.task WHERE m.project=? AND t.agent=? GROUP BY t.mission,t.task HAVING COUNT(*)=COUNT(u.total_tokens))",(project,k)).fetchone()[0]
                lines.append(f"Tasks with complete reported call usage: {measured}/{t['tasks']}")
                if measured==t["tasks"] and measured and u["total"] is not None:lines.append(f"Mean tokens/task: {u['total']/measured:,.0f}")
                lines.append("Skills actually loaded:")
                for r in db.execute("SELECT s.skill,COUNT(*) loads FROM eo_skill_usage s JOIN eo_task_runs t ON t.mission=s.mission AND t.task=s.task JOIN eo_missions m ON m.id=s.mission WHERE m.project=? AND t.agent=? GROUP BY s.skill ORDER BY loads DESC",(project,k)):
                    lines.append(f"  {r['skill']} | {r['loads']} loads | "+vote_line(votes(db,project,"skill",r["skill"])))
                lines.append("Observed contributions (not quality scores):")
                for r in db.execute("SELECT c.kind,COUNT(*) n FROM eo_contributions c JOIN eo_task_runs t ON t.mission=c.mission AND t.task=c.task JOIN eo_missions m ON m.id=c.mission WHERE m.project=? AND t.agent=? GROUP BY c.kind",(project,k)):lines.append(f"  {r['kind']} ×{r['n']}")
                lines.append("Model history (reported):")
                for r in db.execute("SELECT u.model,u.effort,COUNT(*) calls,SUM(u.total_tokens) total FROM eo_api_usage u JOIN eo_task_runs t ON t.mission=u.mission AND t.task=u.task JOIN eo_missions m ON m.id=u.mission WHERE m.project=? AND t.agent=? GROUP BY u.model,u.effort",(project,k)):lines.append(f"  {clean(r['model'])} | effort {clean(r['effort'] or 'not reported')} | {r['calls']} calls | {token(r['total'])} tokens")
                lines.extend(suggestions(store,project,"agent",k) or ["No linked agent suggestions."])
                for r in db.execute("SELECT DISTINCT s.skill FROM eo_skill_usage s JOIN eo_task_runs t ON t.mission=s.mission AND t.task=s.task JOIN eo_missions m ON m.id=s.mission WHERE m.project=? AND t.agent=?",(project,k)):
                    lines.extend(suggestions(store,project,"skill",r["skill"]))
        if not aid:
            lines.append("Total (includes unattributed tasks): "+usage_line(usage(db,project)))
            lines.append("Details: agent perf NAME | skill perf | suggestions")
    return report("Agent Performance",lines)
def skill_report(store,project,ids,target=None,detail=False):
    lines=["Current project | direct skill votes only"]
    with store.db() as db:
        for sid in sorted(ids if target is None else {target}):
            row=db.execute("SELECT COUNT(*) loads,COUNT(DISTINCT s.mission) missions FROM eo_skill_usage s JOIN eo_missions m ON m.id=s.mission WHERE m.project=? AND s.skill=?",(project,sid)).fetchone()
            v=votes(db,project,"skill",sid)
            if not (v or target or detail):continue
            lines.append(f"{sid} | {row['loads']} loads · {row['missions']} missions | "+(vote_line(v) if detail or target else satisfaction(v,row["missions"])))
            if target:lines.extend(suggestions(store,project,"skill",sid) or ["No linked suggestions."])
    if not target and not detail:lines.append("Details: skill perf details")
    else:lines.append("Skill token shares are not inferred from agent token usage.")
    return report("Skill Performance",lines)
def usage_details(store,project,mid=None,show_calls=False):
    agents=store.agents()
    def name(k):return agents.get(k,{}).get("name",k)
    with store.db() as db:
        lines=usage_rows([tuple(c)[3:] for c in call_rows(db,project,mid)])
        for r in db.execute("SELECT t.agent,COUNT(u.request) calls,SUM(u.total_tokens) total FROM eo_task_runs t JOIN eo_missions m ON m.id=t.mission LEFT JOIN eo_api_usage u ON u.mission=t.mission AND u.task=t.task WHERE m.project=? AND (? IS NULL OR m.id=?) GROUP BY t.agent",(project,mid,mid)):
            lines.append(f"{name(r['agent'])} | {r['calls']} calls | {token(r['total'])} tokens")
        if mid is not None:
            lines.append("Task references (good task ID):")
            for r in db.execute("SELECT id,agent,status FROM eo_task_runs WHERE mission=? ORDER BY id",(mid,)):lines.append(f"  {r[0]} | {name(r[1])} | {r[2]}")
            lines.append("Feedback: good #"+str(mid)+" | bad NAME #"+str(mid))
            if show_calls:
                for r in db.execute("SELECT t.agent,t.id,u.* FROM eo_api_usage u JOIN eo_task_runs t ON t.mission=u.mission AND t.task=u.task WHERE u.mission=? ORDER BY u.created",(mid,)):
                    lines.append(f"Task {r['id']} · {name(r['agent'])} · {clean(r['provider'])}/{clean(r['model'])} · {r['request'][:8]}")
                    lines.append(f"  Input {token(r['input_tokens'])} | Output {token(r['output_tokens'])} | Cached input {token(r['cached_tokens'])} | Uncached input {token(uncached(r['input_tokens'],r['cached_tokens']))} | Reasoning {token(r['reasoning_tokens'])} | Total {token(r['total_tokens'])}")
                    lines.append(f"  Effort: {clean(r['effort']) if r['effort'] else 'not reported'} | Duration: {r['duration'] if r['duration'] is not None else 'not reported'}")
        if mid is None:
            # Preserve legacy aggregate separately; it cannot be assigned to individual roles.
            legacy=db.execute("SELECT COUNT(*) n,SUM(input_tokens) i,SUM(output_tokens) o FROM eo_metrics WHERE project=?",(project,)).fetchone()
            if legacy["n"]:lines.append(f"Legacy unallocated metrics: {legacy['n']} calls | total input {token(legacy['i'])} | output {token(legacy['o'])} (not added)")
            lines.append("Recent missions (usage #ID calls):")
            for r in db.execute("SELECT m.id,m.kind,m.state,(SELECT SUM(u.total_tokens) FROM eo_api_usage u WHERE u.mission=m.id) total FROM eo_missions m WHERE m.project=? ORDER BY m.id DESC LIMIT 10",(project,)):
                lines.append(f"  #{r['id']} | {r['kind']} | {r['state']} | {token(r['total'])} tokens")
        lines.append("Observed usage only; not a quota/billing total.")
    return report("Usage"+(f" #{mid}" if mid else " | All"),lines)

def call_rows(db, project, mid=None, agent=None):
    return db.execute("""SELECT t.agent,u.model,u.effort,u.input_tokens,u.output_tokens,
        u.cached_tokens,u.reasoning_tokens,u.total_tokens
        FROM eo_api_usage u JOIN eo_missions m ON m.id=u.mission
        JOIN eo_task_runs t ON t.mission=u.mission AND t.task=u.task
        WHERE m.project=? AND (? IS NULL OR m.id=?) AND (? IS NULL OR t.agent=?)""",
        (project,mid,mid,agent,agent)).fetchall()


def agent_report(store,project,aid=None,detail=False):
    if aid is not None or detail:
        return agent_details(store,project,aid)
    agents=store.agents()
    with store.db() as db:
        calls=call_rows(db,project)
        rows=db.execute("""SELECT t.agent,AVG(t.finished-t.started) seconds,COUNT(DISTINCT CASE WHEN m.kind='mission' AND m.finished IS NOT NULL
            THEN m.id END) eligible
            FROM eo_task_runs t JOIN eo_missions m ON m.id=t.mission
            WHERE m.project=? AND t.started IS NOT NULL GROUP BY t.agent ORDER BY t.agent""",(project,))
        participants=[]
        for row in rows:
            key=row['agent']
            routes=[tuple(c)[1:3] for c in calls if c['agent']==key]
            feedback=satisfaction(votes(db,project,'agent',key),row['eligible'])
            participants.append((agents.get(key,{}).get('name',key),routes,feedback,
                                 [tuple(c)[3:] for c in calls if c['agent']==key],row['seconds']))
        seconds=db.execute("""SELECT AVG(t.finished-t.started) FROM eo_task_runs t JOIN eo_missions m
            ON m.id=t.mission WHERE m.project=? AND t.started IS NOT NULL""",(project,)).fetchone()[0]
    return execution('Historical agent performance', [tuple(c)[3:] for c in calls], participants,
                     seconds, 'Mean task duration', footer='Details: agent perf NAME | agent perf details')


def usage_report(store,project,mid=None,show_calls=False,detail=False):
    if show_calls or detail:
        return usage_details(store,project,mid,show_calls)
    agents=store.agents()
    with store.db() as db:
        calls=call_rows(db,project,mid)
        rows=db.execute("""SELECT t.agent,SUM(t.finished-t.started) seconds FROM eo_task_runs t JOIN eo_missions m ON m.id=t.mission
            WHERE m.project=? AND (? IS NULL OR m.id=?) AND t.started IS NOT NULL GROUP BY t.agent ORDER BY t.agent""",
            (project,mid,mid))
        participants=[(agents.get(r[0],{}).get('name',r[0]),[tuple(c)[1:3] for c in calls if c['agent']==r[0]],None,
                       [tuple(c)[3:] for c in calls if c['agent']==r[0]],r['seconds']) for r in rows]
        kind=state=None
        if mid is None:
            seconds=db.execute('SELECT AVG(finished-started) FROM eo_missions WHERE project=?',(project,)).fetchone()[0]
        else:
            kind,state,seconds=db.execute('SELECT kind,state,finished-started FROM eo_missions WHERE project=? AND id=?',(project,mid)).fetchone()
        eligible=db.execute("""SELECT COUNT(*) FROM eo_missions WHERE project=? AND kind='mission'
            AND finished IS NOT NULL AND (? IS NULL OR id=?)""",(project,mid,mid)).fetchone()[0]
        ratings=dict(db.execute("""SELECT v.rating,COUNT(*) FROM eo_votes v JOIN eo_missions m ON m.id=v.mission
            WHERE m.project=? AND v.kind='mission' AND (? IS NULL OR m.id=?) GROUP BY v.rating""",(project,mid,mid)))
    title='Historical usage' if mid is None else f'{str(kind).capitalize()} usage #{mid}'
    notes=[satisfaction(ratings,eligible)] if eligible else []
    if state and state!='completed':notes.insert(0,f'Run state: {clean(state)}')
    return execution(title,[tuple(c)[3:] for c in calls],participants,seconds,
                     'Mean run duration' if mid is None else 'Duration',
                     notes=notes,
                     footer='Details: usage all details' if mid is None else f'Details: usage #{mid} calls')
