"""Mission presentation and per-agent usage, independent of model-generated answers."""
from collections import Counter
from threading import RLock
from uuid import uuid4
from .dashboard import cell
from .routing import route

from .ui.panels import frame, RULE
from .ui.icons import ICONS

def clean(value,limit=160):
    return " ".join(cell(value).split())[:limit]

def planned_steps(tasks,caps,catalog,principal_model=None,principal_effort=None):
    if not isinstance(tasks,list) or not 1<=len(tasks)<=12: raise ValueError("Plan requires 1–12 steps")
    result=[]
    allowed_scripts={x["id"] for x in caps.query("scripts")}
    for t in tasks:
        if not isinstance(t,dict): raise ValueError("Invalid plan step")
        aid=t.get("role",t.get("dromar_role"))
        a=caps.agents.get(aid)
        if not a or not a["enabled"]: raise ValueError("Unknown or disabled role")
        skills=t.get("skills",t.get("dromar_skills",[]));scripts=t.get("scripts",t.get("dromar_scripts",[]))
        if not isinstance(skills,list) or not isinstance(scripts,list) or len(skills)>12 or len(scripts)>12 or any(not isinstance(x,str) or x not in caps.for_role(aid) for x in skills) or any(not isinstance(x,str) or x not in allowed_scripts for x in scripts): raise ValueError("Unknown or disabled capability")
        goal=clean(t.get("goal",""))
        if not goal: raise ValueError("Provide a one-line goal")
        chosen=({"model":principal_model or "not reported","reasoning_effort":principal_effort or "not reported"} if aid=="principal-engineer" else route(a,t.get("dromar_complexity",a["tier"]),catalog.get("provider"),catalog.get("models",[])))
        result.append({"role":aid,"name":a.get("name",aid),"model":chosen["model"],"effort":chosen["reasoning_effort"],"skills":sorted(set(skills)),"scripts":sorted(set(scripts)),"goal":goal})
    return result

def signature(step):
    return (step["role"],step["model"],step["effort"],tuple(step["skills"]),tuple(step["scripts"]))

def step_line(step):
    skills=" | Skills: "+", ".join(step["skills"]) if step["skills"] else ""
    scripts=" | Scripts: "+", ".join(step["scripts"]) if step["scripts"] else ""
    return f"{step['name']} | {step['model']} | {step['effort']}{skills}{scripts}\n  {step['goal']}"

def mission_preview(tasks,caps,catalog):
    return frame("Mission Plan",[step_line(s) for s in planned_steps(tasks,caps,catalog)])

from .accounting import number, breakdown, merge, amount

def usage_pair(usage):
    i,o,_,_,t=breakdown(usage)
    return i,o,t

class Mission:
    def __init__(self,session,turn,model,effort=None):
        self.session=session;self.turn=turn;self.model=model or "not reported";self.effort=effort
        self.steps=[];self.dispatched=Counter();self.requests={};self.children={}
        self.expected=[];self.sent=False;self.summary_sent=False;self.parent_finished=False
        self.parent_turns={turn} if turn else set()
        self.reported_skills=set();self.queued_updates=[]
        self.observation_id=uuid4().hex;self.project=None;self.extra_capabilities=set();self.new_proposals=0;self.assisted_proposal_used=False
        self.background_ids=set();self.seen_receipts=set();self.uncorrelated=False
        self.ledger_id=None;self.ledger_error=False;self.receipt_conflicts=set();self.cache_fields={}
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
    def dispatch(self,steps,call_id=None):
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
        self.expected.extend({"step":s,"child":None,"call":call_id,"rejected":False} for s in steps)
        return msg
    def add_skill(self,name,role=None):
        key=(role,name)
        if key in self.reported_skills: return None
        self.reported_skills.add(key)
        selected={x for s in self.steps if role is None or s["role"]==role for x in s["skills"]}
        if name in selected or "project:"+name in selected or name.removeprefix("dromar:").removeprefix("engomar:") in selected: return None
        self.extra_capabilities.add((role,name))
        return frame("Plan Update",["+ Skill: "+clean(name,120)])
    def child_start(self,child_id,goal,role):
        if not child_id or child_id in self.children: return
        pending=[e for e in self.expected if e["child"] is None and not e["rejected"]]
        exact=[e for e in pending if e["step"]["goal"]==clean(goal)]
        # The native role may be 'leaf', not the DrOmar specialist ID.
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
        incoming=(clean(model or "not reported"),*usage_pair(usage))
        cache=breakdown(usage)[2]
        if key not in self.cache_fields or self.cache_fields[key] is None:self.cache_fields[key]=cache
        old=self.requests.get(key)
        if old is None:self.requests[key]=incoming
        else:
            values,conflicts=merge((None if old[0]=="not reported" else old[0],*old[1:]),(None if incoming[0]=="not reported" else incoming[0],*incoming[1:]))
            self.requests[key]=(values[0] or "not reported",*values[1:])
            if conflicts:self.receipt_conflicts.add(key)
    def receipt(self,call_id,payload,status):
        if call_id and call_id in self.seen_receipts: return
        entries=[e for e in self.expected if e["call"]==call_id and not e["rejected"]]
        if call_id and not entries: return
        if not entries: return
        if call_id: self.seen_receipts.add(call_id)
        if status in {"error","blocked","failed","interrupted","cancelled"} or payload.get("error") or payload.get("success") is False:
            for e in entries:
                if e["child"] is None: e["rejected"]=True
            return
        if payload.get("status")=="dispatched" or payload.get("mode")=="background":
            units=payload.get("units",[])
            ids={u.get("delegation_id") for u in units if isinstance(u,dict) and isinstance(u.get("delegation_id"),str)} if isinstance(units,list) else set()
            if not ids and isinstance(payload.get("delegation_id"),str): ids={payload["delegation_id"]}
            self.background_ids.update(ids or {call_id or "__unidentified__"})
    def accept_completion(self,delegation_id=None):
        if delegation_id in self.background_ids:
            self.background_ids.discard(delegation_id)
        elif delegation_id is None and len(self.background_ids)==1:
            self.background_ids.clear()
        elif self.background_ids:
            # Multiple unidentifiable deliveries are not safely assignable.
            self.uncorrelated=True
        self.parent_finished=False
    def pending(self):
        return bool(self.background_ids) or any(c["status"]=="running" for c in self.children.values())
    def summary(self):
        rows=[];known=0;complete=not self.uncorrelated and not self.pending();has_numbers=False
        subjects=[(self.session,"DrOmar","parent")]+[(sid,c["name"],c["status"]) for sid,c in self.children.items()]
        grouped={}
        for sid,name,status in subjects:
            req=[r for (s,_),r in self.requests.items() if s==sid]
            models=", ".join(sorted({r[0] for r in req})) or "not reported"
            key=(name,models)
            group=grouped.setdefault(key,{"amount":0,"count":0,"full":True,"has":False,"statuses":[]})
            group["count"]+=1
            group["statuses"].append(status)
            group["full"]=group["full"] and bool(req)
            for _,i,o,total in req:
                known_amount,full,observed=amount(i,o,total)
                group["has"]|=observed
                group["amount"]+=known_amount
                group["full"]&=full
        for (name,models),g in grouped.items():
            known+=g["amount"];complete&=g["full"];has_numbers|=g["has"]
            val=f"{g['amount']:,} tokens" if g["has"] else "tokens not reported"
            if g["has"] and not g["full"]: val+=" (partial)"
            label=name+(f" ×{g['count']}" if g["count"]>1 else "")
            status=", ".join(sorted(set(g["statuses"])-{"parent","completed"}))
            marker="✅" if not status else "❌" if status in {"failed","error","timeout"} else "⚠"
            rows.append(f"{marker} {label} | {models} | {val}"+(" | "+status if status else ""))
        missing=sum(e["child"] is None and not e["rejected"] for e in self.expected)
        if missing:
            complete=False;rows.append(f"{missing} dispatch(es) without linked child receipt")
        if any(c["name"]=="Unattributed subagent" for c in self.children.values()): complete=False
        if self.pending(): rows.append("Mission still has pending background receipts.")
        rows.append(("🪙 Total observed: "+f"{known:,} tokens") if has_numbers else "🪙 Total observed: not reported")
        def observed_field(values):
            nums=[v for v in values if v is not None]
            return f"{sum(nums):,}"+("+" if len(nums)<len(values) else "") if nums else "not reported"
        req=list(self.requests.values())
        if req:rows.append("In "+observed_field([r[1] for r in req])+" | Out "+observed_field([r[2] for r in req])+" | Cache "+observed_field([self.cache_fields.get(k) for k in self.requests]))
        if not complete:rows.append("⚠ partial / missing data")
        rows.append("Observed usage; not a quota/billing total.")
        if self.new_proposals: rows.append(f"+ {self.new_proposals} improvement opportunities | Evolve-Plan DrOmar")
        if self.receipt_conflicts:rows.append("⚠ Conflicting usage receipts; first reported values retained.")
        if self.ledger_error:rows.append("⚠ Persistent ledger may be incomplete; local database write failed.")
        if self.ledger_id:
            rows.insert(0,f"Mission #{self.ledger_id}")
            rows.append("Rate: vgood / good / bad / vbad")
        return frame("Execution Summary",rows)

class Missions:
    """Keep concurrent parent missions isolated; only resume a verified host continuation."""
    def __init__(self):
        self.lock=RLock();self.active={};self.by_child={};self.by_turn={};self.history=[];self.unmatched=[]
    def begin(self,sid,turn,model,continuation=False,origin_turn=None,delegation_id=None,effort=None):
        with self.lock:
            current=self.by_turn.get((sid,turn)) if turn else None
            if current:
                self.active[sid]=current
                return current
            if continuation:
                candidates=[m for m in self.history if m.session==sid and not m.summary_sent and (m.background_ids or m.expected)]
                if origin_turn:
                    candidates=[m for m in candidates if origin_turn in m.parent_turns]
                if delegation_id:
                    matched=[m for m in candidates if delegation_id in m.background_ids]
                    candidates=matched
                if not delegation_id and not origin_turn:candidates=[]
                if len(candidates)==1:
                    m=candidates[0]
                    m.accept_completion(delegation_id)
                    if turn: m.parent_turns.add(turn);self.by_turn[(sid,turn)]=m
                    self.active[sid]=m
                    return m
            m=Mission(sid,turn,model,effort)
            if continuation:
                m.uncorrelated=True
                self.unmatched.append((sid,turn,delegation_id))
                self.unmatched=self.unmatched[-128:]
            self.active[sid]=m;self.history.append(m)
            if turn: self.by_turn[(sid,turn)]=m
            if len(self.history)>128:
                old=next((x for x in self.history if x.summary_sent),self.history[0])
                self.history.remove(old)
                for key,v in list(self.by_turn.items()):
                    if v is old: self.by_turn.pop(key,None)
                for key,v in list(self.by_child.items()):
                    if v is old: self.by_child.pop(key,None)
                if self.active.get(old.session) is old: self.active.pop(old.session,None)
            return m
    def get(self,sid,turn=None):
        if sid in self.by_child: return self.by_child[sid]
        if turn:
            m=self.by_turn.get((sid,turn))
            if m: return m
            active=self.active.get(sid)
            if active and not active.parent_turns: return active
            return None
        return self.active.get(sid)
    def start_child(self,parent,turn,child,goal,role):
        with self.lock:
            m=self.get(parent,turn)
            if not m or m.summary_sent or not child: return
            if child in self.by_child and self.by_child[child] is not m:
                self.unmatched.append((parent,turn,child));self.unmatched=self.unmatched[-128:]
                return
            m.child_start(child,goal,role)
            if child: self.by_child[child]=m
    def stop_child(self,parent,child,status,turn=None,role=None):
        with self.lock:
            m=self.by_child.get(child) if child else self.get(parent,turn)
            if not m or m.summary_sent or (parent!=m.session and self.by_child.get(parent) is not m): return
            if not child:
                matches=[sid for sid,c in m.children.items() if c["status"]=="running" and (not role or role in (c["role"],c["name"],"leaf","orchestrator"))]
                if len(matches)!=1: return
                child=matches[0]
            m.child_stop(child,status)
    def record(self,sid,turn,rid,model,usage):
        with self.lock:
            m=self.get(sid,turn)
            if not m: return
            m.record(sid,rid,model,usage)
    def finish(self,sid,turn):
        with self.lock:
            m=self.get(sid,turn)
            if not m or m.session!=sid or m.summary_sent: return None
            m.parent_finished=True
            if m.pending(): return None
            m.summary_sent=True
            return m.summary()
    def usage(self,sid):
        with self.lock:
            relevant=[m for m in self.history if m.session==sid]
            if not relevant: return "DrOmar | No mission usage recorded in this session."
            return (self.active.get(sid) or relevant[-1]).summary()
