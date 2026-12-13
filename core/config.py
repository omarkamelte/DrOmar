"""Deterministic text commands: only explicit user input changes local configuration."""
import re
from .routing import EFFORTS
from .evolution import Evolution
from .project_skills import catalog, read_skill, role_skills

HELP = """Config commands (case insensitive):
confirm models openai-codex MODEL_ID MODEL_ID
set backend model MODEL_ID|auto
set backend reasoning low|medium|high|xhigh|max
disable agent frontend / enable agent frontend
disable skill validation / enable skill validation
show agents / show models / show skills / show skill validation
show skill project:SKILL_ID / disable skill project:SKILL_ID / enable skill project:SKILL_ID
propose add a SQL Server specialist
show proposals / show metrics / show scripts
rollback evolution REVISION
remember a project note
show memory
done (leave Config)
Agent IDs appear in the roster. Use /model and /reasoning low for the principal's actual runtime model/effort. New capabilities are proposals, not installed by Config."""

class Config:
    def __init__(self, store, advertised=None, supported=None, redact=None, cwd=None, project=None):
        self.s=store
        self.cwd=cwd
        self.project=project
        self.advertised=advertised or {}
        self.supported=supported or (lambda provider,model:None)
        self.redact=redact or (lambda x:x)
    def project_entries(self):
        return catalog(self.cwd) if self.cwd is not None else {}
    def roster(self):
        locked=self.s.overrides()
        entries=self.project_entries(); disabled=self.s.disabled_project_skills(self.project) if self.project else set()
        official_disabled=self.s.disabled_skills()
        return "\n".join(f"{r['id']} | {'enabled' if r['enabled'] else 'disabled'} | {r.get('model','auto')} | {r['reasoning']} | skills: {', '.join([x for x in r['skills'] if x not in official_disabled]+['project:'+x for x in role_skills(entries,r['id'],disabled)])} | {'user override' if r['id'] in locked else 'default'}" for r in self.s.agents().values())
    def models(self):
        cat=self.s.catalog()
        result=["Confirmed by user: "+repr(cat),"Hermes picker cache (advertised, may be stale): "+repr(self.advertised)]
        for model in cat.get("models",[]):
            levels=self.supported(cat["provider"],model)
            result.append(model+": "+(", ".join(levels) if levels else "reasoning levels unknown; verify using /reasoning"))
        return "\n".join(result)
    def skills(self):
        disabled=self.s.disabled_skills()
        rows=[f"{sid} | {'disabled' if sid in disabled else 'enabled'}" for sid in self.s.skill_ids()]
        project_disabled=self.s.disabled_project_skills(self.project) if self.project else set()
        rows.extend(f"project:{name} | {'disabled' if name in project_disabled else 'enabled'} | discovered (native trust/scan required) | roles: {', '.join(entry['roles'])}" for name,entry in self.project_entries().items())
        return "\n".join(rows)
    def overview(self):
        return "Config EngOmar\n\nAgents:\n"+self.roster()+"\n\nModels:\n"+self.models()+"\n\nSkills:\n"+self.skills()+"\n\n"+HELP
    def handle(self, project, raw):
        text=raw.strip()
        lower=text.casefold()
        try:
            if lower in {"help","config engomar"}: return self.overview()
            if lower=="show agents": return self.roster()
            if lower=="show models": return self.models()
            if lower=="show skills": return self.skills()
            if lower=="show proposals": return repr(self.s.proposals(project))
            if lower=="show metrics": return repr(self.s.metrics(project))
            if lower=="show scripts": return repr({k:v["description"] for k,v in Evolution(self.s).scripts().items()})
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
                if m[2]=="agent": self.s.update_agent(m[3],enabled=enabled)
                elif m[3].startswith("project:"):
                    sid=m[3][8:]
                    if sid not in self.project_entries() or not self.project: raise ValueError("Unknown project skill")
                    self.s.set_project_skill(self.project,sid,enabled)
                else: self.s.set_skill(m[3],enabled)
                return f"{m[2]} {m[3]} {'enabled' if enabled else 'disabled'}. User choice saved."
            m=re.fullmatch(r"set ([a-z0-9-]+) (model|reasoning) ([a-z0-9._-]+)",lower)
            if m:
                aid, field, value=m.groups()
                if aid=="principal-engineer": raise ValueError("Use native Hermes /model and /reasoning for the principal.")
                if field=="reasoning":
                    agent=self.s.agents().get(aid)
                    if not agent: raise ValueError("Unknown agent.")
                    cat=self.s.catalog(); model=agent.get("model","auto")
                    checks=cat.get("models",[]) if model=="auto" else [model]
                    if value not in EFFORTS: raise ValueError("Invalid reasoning level.")
                    if value!="low":
                        if not checks or any(value not in (self.supported(cat.get("provider"),x) or ()) for x in checks):
                            raise ValueError("Reasoning support not confirmed for all possible routes. Pin a supported model first.")
                self.s.update_agent(aid,**{field:value})
                return f"{aid} {field}={value}; user override saved. Principal runtime controls remain /model and /reasoning."
            if lower.startswith("propose "):
                pid=self.s.propose(project,"user",self.redact(text[8:]))
                return f"Proposal #{pid} queued for Evolve EngOmar."
            if lower.startswith("remember "):
                self.s.remember(project,self.redact(text[9:]))
                return "Project note saved locally."
            return "No configuration changed. Use one of the explicit text commands.\n"+HELP
        except ValueError as e:
            return "No configuration changed: "+str(e)
