"""Dependency-free terminal display. No inference calls or terminal control escapes."""
from textwrap import wrap
from .routing import route, valid_model
from .session import VERSION
from .commands import agent_numbers, model_numbers
from .ui.icons import ICONS

def cell(value):
    return "".join(c if c.isprintable() else " " for c in str(value))

def table(headers,rows,widths):
    # ASCII grid is safe for Hermes CLI/TUI and redirected output.
    edge="+"+"+".join("-"*(n+2) for n in widths)+"+"
    def render(row):
        cols=[wrap(cell(v),width=n,break_long_words=True,break_on_hyphens=False) or [""] for v,n in zip(row,widths)]
        return ["| "+" | ".join((c[i] if i<len(c) else "").ljust(n) for c,n in zip(cols,widths))+" |" for i in range(max(map(len,cols)))]
    lines=[edge,*render(headers),edge]
    for row in rows:
        lines.extend(render(row))
    return "\n".join([*lines,edge])

class Dashboard:
    def __init__(self,capabilities,catalog,advertised,supported,principal_model=None,principal_effort=None):
        self.c=capabilities
        self.catalog=catalog
        self.advertised=advertised
        self.supported=supported
        self.principal_model=principal_model if isinstance(principal_model,str) else None
        self.principal_effort=principal_effort if isinstance(principal_effort,str) else None
    def agents(self,detail=False):
        rows=[]
        for number,aid in agent_numbers(self.c.agents).items():
            a=self.c.agents[aid]
            aid=a["id"]; enabled=a["enabled"]
            state="ON" if enabled else "OFF"
            effort=a["reasoning"]
            if aid=="principal-engineer":
                model=self.principal_model or "Hermes /model"
                effort=self.principal_effort or "Hermes"
                mode="host"
            elif not enabled:
                model="--";mode="disabled"
            else:
                mode="auto" if a.get("model","auto")=="auto" else "pinned"
                try:
                    r=route(a,a["tier"],self.catalog.get("provider"),self.catalog.get("models",[]))
                    model=r["model"]
                except ValueError:
                    model="not resolved"
            skills=self.c.for_role(aid)
            rows.append((number,a.get("name",aid),state,model,effort,mode,len(skills)))
        result=table(("ID","Agent","State","Model / default route","Think","Mode","Skills"),rows,(7,20,5,23,8,6,6))
        if detail:
            result+="\n\nSkill references (loaded only on demand):\n"+"\n".join(self.c.agents[a].get("name",a)+" ["+a+"]: "+(", ".join(self.c.for_role(a)) or "--") for a in self.c.agents)
        return result
    def skills(self):
        rows=[(x["id"],"ON" if x["enabled"] else "OFF",x["source"],len(x["roles"])) for x in self.c.skills()]
        return table(("Skill","State","Source","Roles"),rows,(38,5,25,5))
    def scripts(self):
        rows=[(x["id"],x["kind"],x["source"],("MANUAL" if x["kind"]=="maintenance" else "ON" if x["enabled"] else "OFF"),x["access"]) for x in self.c.scripts()]
        return table(("Script","Kind","Source","State","Access"),rows,(25,12,10,6,20))
    def models(self):
        confirmed=self.catalog.get("provider")
        rows=[]
        for p in sorted(set(self.advertised)|({confirmed} if confirmed else set())):
            selected=set(self.catalog.get("models",[])) if p==confirmed else set()
            numbers={m:n for n,m in model_numbers(self.catalog).items()}
            for m in sorted(selected|set(self.advertised.get(p,[]))):
                levels=self.supported(p,m)
                rows.append((numbers.get(m,"--") if p==confirmed else "--",p,m,("confirmed" if self.catalog.get("source")=="confirmed" else "auto candidate") if m in selected else "advertised",", ".join(levels) if levels else ("none" if levels==() else "not reported")))
        result=table(("#","Provider","Model","Availability","Thinking levels"),rows,(3,15,26,14,30)) if rows else "No confirmed or advertised OpenAI catalog. Use /model then confirm models."
        return result+"\nUse setmodel agnt03 model 05. Numbers refer to eligible models in this list. Not reported = Hermes/Codex did not expose exact levels; /model and /reasoning verify. Routes are predictions."
    def overview(self,pending,help_text,full=False):
        agents=list(self.c.agents.values());skills=self.c.skills();scripts=self.c.scripts()
        if not full:
            provider=self.catalog.get("provider") or "not available"
            lines=[ICONS["config"]+" DROMAR | CONFIG | v"+VERSION,
                   f"{sum(a['enabled'] for a in agents)}/{len(agents)} agents | {len(skills)} skills | {len(scripts)} scripts | {pending} proposals",
                   "Routing: "+provider+" / "+self.catalog.get("source","unknown"),
                   "", self.agents(),
                   "", "Details: show skills | show scripts | show models | show all",
                   "Change: setmodel agnt03 model 05 | change Reader model to terra",
                   "Auto = chooses by task; pinned = fixed; host = Hermes parent.",
                   "Skills = available references, not loaded. AI fallback: ask <request>.",
                   "📊 agent perf | 📘 skill perf | 💡 suggestions | 🪙 usage all",
                   "Evolution: Evolve-Plan DrOmar | show evolution | Exit: done"]
            if not self.catalog.get("models"): lines.append("Next: done, sign in with /model, then Ask DrOmar.")
            elif self.principal_model!="gpt-6.3-astra" and "gpt-6.3-astra" in self.catalog.get("models",[]): lines.append("Next: done, /model gpt-6.3-astra --reasoning low, then Ask DrOmar.")
            elif not valid_model(self.principal_model): lines.append("Next: done, choose OpenAI using /model, then Ask DrOmar.")
            else: lines.append("Next: done, Ask DrOmar. Backend setup: hermes config set delegation.backend dromar (shell; restart).")
            return "\n".join(lines)
        return "\n".join([
            "="*78,"  DROMAR  |  CONFIGURATION CENTER  |  v"+VERSION,"="*78,
            f"  Agents {sum(a['enabled'] for a in agents)}/{len(agents)} ON   |   Skills {sum(x['enabled'] for x in skills)}/{len(skills)} ON   |   Scripts {len(scripts)}   |   Pending {pending}",
            "  OpenAI only  |  on-demand skills  |  local configuration",
            "  Routing provider: "+str(self.catalog.get("provider") or "not confirmed"),"",
            "01  AGENTS & MODEL ROUTING",self.agents(),
            "", "02  SKILL LIBRARY",self.skills(),
            "", "03  SCRIPT LIBRARY",self.scripts(),
            "", "04  AVAILABLE MODELS",self.models(),
            "", "05  COMMANDS",help_text,"="*78
        ])
