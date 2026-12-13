"""Mission presentation and per-agent usage, independent of model-generated answers."""
from collections import Counter
from threading import RLock
from .dashboard import cell
from .routing import route

RULE="━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
def frame(title,lines):
    return "\n".join([RULE,"🔷 EngOmar | "+title,*lines,RULE])

def clean(value,limit=160):
    return " ".join(cell(value).split())[:limit]

def planned_steps(tasks,caps,catalog):
    if not isinstance(tasks,list) or not 1<=len(tasks)<=12: raise ValueError("Plan requires 1–12 steps")
    result=[]
    allowed_scripts={x["id"] for x in caps.query("scripts")}
    for t in tasks:
        if not isinstance(t,dict): raise ValueError("Invalid plan step")
        aid=t.get("role",t.get("engomar_role"))
        a=caps.agents.get(aid)
        if not a or not a["enabled"]: raise ValueError("Unknown or disabled role")
        skills=t.get("skills",t.get("engomar_skills",[]));scripts=t.get("scripts",t.get("engomar_scripts",[]))
        if not isinstance(skills,list) or not isinstance(scripts,list) or len(skills)>12 or len(scripts)>12 or any(not isinstance(x,str) or x not in caps.for_role(aid) for x in skills) or any(not isinstance(x,str) or x not in allowed_scripts for x in scripts): raise ValueError("Unknown or disabled capability")
        goal=clean(t.get("goal",""))
        if not goal: raise ValueError("Provide a one-line goal")
        chosen=route(a,t.get("engomar_complexity",a["tier"]),catalog.get("provider"),catalog.get("models",[]))
        result.append({"role":aid,"name":a.get("name",aid),"model":chosen["model"],"effort":chosen["reasoning_effort"],"skills":sorted(set(skills)),"scripts":sorted(set(scripts)),"goal":goal})
    return result

def signature(step):
    return (step["role"],step["model"],step["effort"],tuple(step["skills"]),tuple(step["scripts"]))

def step_line(step):
    skills=", ".join(step["skills"]) or "none"
    scripts=" | Scripts: "+", ".join(step["scripts"]) if step["scripts"] else ""
    return f"{step['name']} | {step['model']} | {step['effort']} | Skills: {skills}{scripts}\n  {step['goal']}"

def mission_preview(tasks,caps,catalog):
    return frame("Mission Plan",[step_line(s) for s in planned_steps(tasks,caps,catalog)])

def number(usage,*names):
    for n in names:
        v=usage.get(n) if isinstance(usage,dict) else getattr(usage,n,None)
        if isinstance(v,int) and not isinstance(v,bool) and v>=0: return v
    return None

def usage_pair(usage):
    return (number(usage,"input_tokens","prompt_tokens"),number(usage,"output_tokens","completion_tokens"))

class Mission:
    def __init__(self,session,turn,model):
        self.session=session;self.turn=turn;self.model=model or "not reported"
        self.steps=[];self.dispatched=Counter();self.requests={};self.children={}
        self.expected=[];self.sent=False;self.summary_sent=False;self.parent_finished=False
        self.parent_turns={turn} if turn else set()
        self.reported_skills=set()
    def preview(self,steps):
        if not self.sent:
            self.steps=list(steps);self.sent=True
            return frame("Mission Plan",[step_line(s) for s in steps])
        old=Counter(map(signature,self.steps));seen=Counter();added=[]
        for step in steps:
            key=signature(step);seen[key]+=1
            if seen[key]>old[key]: added.append(step)
        self.steps.extend(added)
        return frame("Plan Update",["+ "+step_line(s) for s in added]) if added else None
    def dispatch(self,steps):
        # Rephrasing the same goal is not a change. Extra executions, different
        # routes and additional capabilities are real changes.
        planned=Counter(map(signature,self.steps))
        requested=self.dispatched+Counter(map(signature,steps))
        if not self.sent:
            msg=self.preview(steps)
        else:
            added=[]
            seen=self.dispatched.copy()
            for step in steps:
                key=signature(step);seen[key]+=1
                if seen[key]>planned[key]: added.append(step)
            self.steps.extend(added)
            msg=frame("Plan Update",["+ "+step_line(s) for s in added]) if added else None
        self.dispatched=requested
        self.expected.extend({"step":s,"child":None} for s in steps)
        return msg
    def add_skill(self,name,role=None):
        if name in self.reported_skills: return None
        self.reported_skills.add(name)
        selected={x for s in self.steps if role is None or s["role"]==role for x in s["skills"]}
        if name in selected or "project:"+name in selected or name.removeprefix("engomar:") in selected: return None
        return frame("Plan Update",["+ Skill: "+clean(name,120)])
    def child_start(self,child_id,goal,role):
        if not child_id or child_id in self.children: return
        pending=[e for e in self.expected if e["child"] is None]
        exact=[e for e in pending if e["step"]["goal"]==clean(goal)]
        # The native role may be 'leaf', not the EngOmar specialist ID.
        matches=exact or [e for e in pending if role in (e["step"]["role"],e["step"]["name"])]
        # Do not infer attribution from launch order or model family.
        labels={e["step"]["name"] for e in matches}
        match=matches[0] if matches and len(labels)==1 else None
        if match: match["child"]=child_id
        self.children[child_id]={"name":match["step"]["name"] if match else "Unattributed subagent","status":"running","role":match["step"]["role"] if match else None}
    def child_stop(self,child_id,status):
        if child_id in self.children: self.children[child_id]["status"]=status or "not reported"
    def record(self,session_id,request_id,model,usage):
        if not request_id: return
        key=(session_id,request_id)
        if key not in self.requests: self.requests[key]=(model or "not reported",*usage_pair(usage))
    def pending(self):
        return any(c["status"]=="running" for c in self.children.values()) or any(e["child"] is None for e in self.expected)
    def summary(self):
        rows=[];known=0;complete=True
        subjects=[(self.session,"EngOmar","parent")]+[(sid,c["name"],c["status"]) for sid,c in self.children.items()]
        for sid,name,status in subjects:
            req=[r for (s,_),r in self.requests.items() if s==sid]
            models=", ".join(sorted({r[0] for r in req})) or "not reported"
            amount=sum(i+o for _,i,o in req if i is not None and o is not None)
            full=bool(req) and all(i is not None and o is not None for _,i,o in req)
            known+=amount;complete=complete and full
            val=f"{amount:,}" if full else (f"{amount:,} recorded + missing" if amount else "not reported")
            rows.append(f"{name} | {models} | {val} tokens"+(f" | {status}" if status!="parent" else ""))
        missing=sum(e["child"] is None for e in self.expected)
        if missing:
            complete=False;rows.append(f"{missing} dispatch(es) without linked child receipt | tokens not reported")
        rows.append(f"Total observed: {known:,} tokens" if self.requests else "Total observed: not reported")
        if not complete: rows.append("Partial accounting — missing usage/identity is not estimated.")
        else: rows.append("Reported main-loop usage; auxiliary calls may be excluded.")
        return frame("Execution Summary",rows)

class Missions:
    def __init__(self):
        self.lock=RLock();self.active={};self.by_child={}
    def begin(self,sid,turn,model,continuation=False):
        with self.lock:
            prev=self.active.get(sid)
            if prev and continuation and not prev.summary_sent:
                if turn: prev.parent_turns.add(turn)
                prev.parent_finished=False
                return prev
            if prev:
                for child in prev.children: self.by_child.pop(child,None)
            m=Mission(sid,turn,model);self.active[sid]=m
            # Bound in-memory state; never persist prompts or responses.
            if len(self.active)>128:
                victim=next(k for k in self.active if k!=sid)
                old=self.active.pop(victim)
                for child in old.children: self.by_child.pop(child,None)
            return m
    def get(self,sid): return self.active.get(sid) or self.by_child.get(sid)
    def start_child(self,parent,turn,child,goal,role):
        with self.lock:
            m=self.active.get(parent) or self.by_child.get(parent)
            if not m or m.summary_sent or (parent==m.session and turn and m.parent_turns and turn not in m.parent_turns): return
            m.child_start(child,goal,role)
            if child: self.by_child[child]=m
    def stop_child(self,parent,child,status):
        with self.lock:
            m=self.by_child.get(child)
            if m and (parent==m.session or self.by_child.get(parent) is m):
                m.child_stop(child,status)
    def record(self,sid,turn,rid,model,usage):
        with self.lock:
            m=self.get(sid)
            if not m or m.summary_sent: return
            if sid==m.session and turn and m.parent_turns and turn not in m.parent_turns: return
            m.record(sid,rid,model,usage)
    def finish(self,sid,turn):
        with self.lock:
            m=self.active.get(sid)
            if not m or m.summary_sent or (turn and m.parent_turns and turn not in m.parent_turns): return None
            m.parent_finished=True
            if m.pending(): return None
            m.summary_sent=True
            return m.summary()
