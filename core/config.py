"""Deterministic text commands: only explicit user input changes local configuration."""
import re
import json
from .improvement.policy import policy, change_policy
from .improvement.development import Development
from .improvement.presentation import plan as evolution_plan, evidence_view, performance_view
from .routing import EFFORTS, effective_catalog
from .commands import legacy_command, normalize, agent_numbers, resolve_model
from .evolution import Evolution
from .project_skills import catalog, read_skill
from .capabilities import Capabilities
from .dashboard import Dashboard

HELP = """Quick commands (case insensitive):
setmodel agnt03 model 05 | change Reader model to terra
setthink Reader low | disable Researcher | enable Researcher
models | agents | skills | scripts | done
agent perf [NAME] | skill perf [NAME] | usage all | suggestions [NAME]
rename Reader Ali | resetname Ali | good/bad/vgood/vbad [NAME]
ask <natural-language configuration request> (AI fallback)
Other commands:
confirm models openai-codex MODEL_ID MODEL_ID
set backend model MODEL_ID|auto
set backend reasoning low|medium|high|xhigh|max
disable agent frontend / enable agent frontend
disable skill validation / enable skill validation
show agents / show agent NAME / show models / show skills / show skill validation
show skill project:SKILL_ID / disable skill project:SKILL_ID / enable skill project:SKILL_ID
propose add a SQL Server specialist
show proposals / show metrics / show scripts / show script SCRIPT_ID
show evolution | show evidence | show performance | show draft P01 | show evolution runs
set evolution mode off|passive|assisted|budgeted
set evolution budget 5000 | set evolution max-proposals 3
disable script FORMULA_ID / enable script FORMULA_ID
rollback evolution REVISION
remember a project note
show memory
done (leave Config)
Use agent names (e.g. WebSearcher, BackendDeveloper) or stable IDs. Use /model and /reasoning low for the principal's actual runtime model/effort. New capabilities are proposals, not installed by Config."""

class Config:
    def __init__(self, store, advertised=None, supported=None, redact=None, cwd=None, project=None, principal_model=None, principal_effort=None):
        self.s=store
        self.cwd=cwd
        self.project=project
        self.advertised=advertised or {}
        self.supported=supported or (lambda provider,model:None)
        self.redact=redact or (lambda x:x)
        self.principal_model=principal_model
        self.principal_effort=principal_effort
    def project_entries(self):
        return catalog(self.cwd) if self.cwd is not None else {}
    def capabilities(self):
        return Capabilities(self.s,self.cwd,self.project)
    def dashboard(self):
        return Dashboard(self.capabilities(),effective_catalog(self.s.catalog(),self.advertised),self.advertised,self.supported,self.principal_model,self.principal_effort)
    def roster(self):
        return self.dashboard().agents(detail=True)
    def models(self):
        return self.dashboard().models()
    def skills(self):
        return self.dashboard().skills()
    def overview(self):
        pending=len(self.s.proposals(self.project,"pending")) if self.project else 0
        return self.dashboard().overview(pending,HELP)
    def plan(self,project):
        return evolution_plan(self.s,project)
    def agent_id(self,value):
        from .performance.aliases import resolve_agent
        return resolve_agent(self.s.agents(),value)
    def handle(self, project, raw):
        text=raw.strip()
        lower=legacy_command(normalize(text))
        try:
            if lower in {"help","config dromar","config engomat"}: return self.overview()
            if lower=="show agents": return self.roster()
            if lower.startswith("show agent "):
                aid=self.agent_id(lower[11:].strip())
                a=self.s.agents()[aid]
                return "\n".join([a.get("name",aid)+" ["+aid+"]",a["description"],"Enabled: "+str(a["enabled"]),"Model policy: "+a["model"],"Thinking: "+a["reasoning"],"Skill references: "+", ".join(self.capabilities().for_role(aid))])
            if lower=="show models": return self.models()
            if lower=="show skills": return self.skills()
            if lower in {"show proposals","evolve-plan dromar"}: return self.plan(project)
            if lower=="show all": return self.dashboard().overview(len(self.s.proposals(project,"pending")),HELP,full=True)
            if lower in {"show metrics","show metrics details"}:
                from .performance.ledger import Ledger
                from .performance.metrics import usage_report
                Ledger(self.s)
                return usage_report(self.s,project,detail=lower.endswith(" details"))
            if lower=="show evolution":
                p=policy(self.s)
                return f"Mode: {p.mode} | Budget ceiling: {p.budget} (soft) | Max proposals: {p.max_proposals} | Publication approval: required"
            if lower=="show evidence": return evidence_view(self.s,project)
            if lower in {"show performance","show performance details"}:
                from .performance.ledger import Ledger
                from .performance.metrics import agent_report
                Ledger(self.s)
                return agent_report(self.s,project,detail=lower.endswith(" details"))
            if lower=="show performance thresholds": return json.dumps(self.s.setting("performance_thresholds",{"minimum_votes":10,"satisfaction":70,"negative_votes":3,"failures":3,"token_spike":2}))
            threshold=re.fullmatch(r"set perf (minimum_votes|satisfaction|negative_votes|failures|token_spike) ([0-9]+)",lower)
            if threshold:
                key,value=threshold[1],int(threshold[2])
                if not (2<=value<=10 if key=="token_spike" else 1<=value<=(100 if key=="satisfaction" else 1000)): raise ValueError("Threshold out of range")
                with self.s.db() as db:
                    db.execute("BEGIN IMMEDIATE")
                    row=db.execute("SELECT value FROM eo_settings WHERE key='performance_thresholds'").fetchone()
                    settings=json.loads(row[0]) if row else {}
                    settings[key]=value
                    db.execute("INSERT INTO eo_settings VALUES ('performance_thresholds',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(json.dumps(settings),))
                return "✅ Performance threshold saved"
            if lower in {"set ui colors ansi","set ui colors icons"}:
                mode=lower.split()[-1]
                with self.s.db() as db:db.execute("INSERT INTO eo_settings VALUES ('ui_colors',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(json.dumps(mode),))
                return "✅ UI colors: "+mode+" | ANSI support depends on Hermes client"
            if lower=="show evolution runs": return json.dumps(Development(self.s).runs(project),indent=2)
            setting=re.fullmatch(r"set evolution (mode|budget|max-proposals|approval) ([a-z0-9-]+)",lower)
            if setting:
                change_policy(self.s,*setting.groups())
                return "OK | evolution "+setting[1]+": "+setting[2]+" | saved."
            draft=re.fullmatch(r"show draft p?([0-9]+)",lower)
            if draft: return json.dumps(Development(self.s,self.supported).show_draft(project,int(draft[1])),indent=2,ensure_ascii=True)
            if lower=="show scripts": return self.dashboard().scripts()
            if lower.startswith("show script "):
                aid=lower[12:].strip()
                row=next((x for x in self.capabilities().scripts() if x["id"]==aid),None)
                if not row: raise ValueError("Unknown script")
                return "\n".join(f"{k}: {v}" for k,v in row.items())
            script_match=re.fullmatch(r"(enable|disable) script ([a-z0-9-]+)",lower)
            if script_match:
                action,aid=script_match.groups()
                if aid not in Evolution(self.s).scripts(): raise ValueError("Only registered formulas can be toggled; maintenance scripts are manual.")
                self.s.set_script(aid,action=="enable")
                return f"script {aid} {'enabled' if action=='enable' else 'disabled'}. User choice saved."
            if lower.startswith("rollback evolution "):
                revision=int(lower.split()[-1]); Evolution(self.s).rollback(revision)
                return "Local revision rolled back."
            if lower=="show memory": return repr(self.s.knowledge(project))
            if lower.startswith("show skill "):
                name=lower[11:].strip()
                if name.startswith("project:"):
                    if self.cwd is None: raise ValueError("No active project")
                    return read_skill(self.cwd,name[8:])
                return self.s.skill_detail(name)
            if lower.startswith("confirm models "):
                items=lower.split()
                if len(items)<4: raise ValueError("Specify provider and model IDs.")
                self.s.confirm_catalog(items[2],items[3:])
                return "Confirmed catalog saved. Hermes still validates access at dispatch."
            m=re.fullmatch(r"(enable|disable) (agent|skill) ((?:project:)?[a-z0-9-]+)",lower)
            if m:
                enabled=m[1]=="enable"
                if m[2]=="agent": self.s.update_agent(self.agent_id(m[3]),enabled=enabled)
                elif m[3].startswith("project:"):
                    sid=m[3][8:]
                    if sid not in self.project_entries() or not self.project: raise ValueError("Unknown project skill")
                    self.s.set_project_skill(self.project,sid,enabled)
                else: self.s.set_skill(m[3],enabled)
                return f"{m[2]} {m[3]} {'enabled' if enabled else 'disabled'}. User choice saved."
            m=re.fullmatch(r"set ([a-z0-9-]+) (model|reasoning) ([a-z0-9._ -]+)",lower)
            if m:
                aid, field, value=m.groups()
                aid=self.agent_id(aid)
                if field=="model": value=resolve_model(value,effective_catalog(self.s.catalog(),self.advertised))
                if aid=="principal-engineer":
                    if field=="model" and value!="auto": return "DrOmar uses Hermes parent. Run: /model "+value+" --provider openai-codex --reasoning low"
                    raise ValueError("Use native Hermes /model and /reasoning for DrOmar.")
                if field=="reasoning":
                    agent=self.s.agents().get(aid)
                    if not agent: raise ValueError("Unknown agent.")
                    cat=effective_catalog(self.s.catalog(),self.advertised); model=agent.get("model","auto")
                    checks=cat.get("models",[]) if model=="auto" else [model]
                    if value not in EFFORTS: raise ValueError("Invalid reasoning level.")
                    if value!="low":
                        if not checks or any(value not in (self.supported(cat.get("provider"),x) or ()) for x in checks):
                            raise ValueError("Reasoning support not confirmed for all possible routes. Pin a supported model first.")
                self.s.update_agent(aid,available_models=effective_catalog(self.s.catalog(),self.advertised).get("models",[]),**{field:value})
                return f"OK | {self.s.agents()[aid].get('name',aid)} | {field}: {value} | saved."
            if lower.startswith("propose "):
                pid=self.s.propose(project,"user",self.redact(text[8:]))
                return f"Proposal #{pid} queued for Evolve DrOmar."
            if lower.startswith("remember "):
                self.s.remember(project,self.redact(text[9:]))
                return "Project note saved locally."
            return "No configuration changed. Try: setmodel Reader terra | models | agents | ask <request> | done."
        except ValueError as e:
            return "No configuration changed: "+str(e)
