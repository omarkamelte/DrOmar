"""Strict local commands. All operations avoid model calls."""
import re
import sqlite3
from .ledger import Ledger
from .aliases import resolve_agent,rename
from .metrics import RATINGS,agent_report,skill_report,usage_report,suggestions
from .analyzer import analyze
from ..ui.panels import frame
from ..ui.icons import ICONS

def handle(store,project,session,raw,redact=lambda x:x,project_skills=(),explicit=False):
    text=raw.strip()
    legacy=re.fullmatch(r"feedback (?:dromar|engomar) (good|bad)",text,re.I)
    if legacy:text=legacy[1]
    words=text.split()
    if not words:return None
    cmd=words[0].casefold()
    # Match command forms before opening the ledger.
    if not (cmd in RATINGS or cmd in {"rename","resetname","suggest","suggestions","usage"} or len(words)>=2 and cmd in {"agent","agents","skill","skills"} and words[1].casefold()=="perf"):return None
    # Bare chat commands have a deliberately narrow grammar. Explicit slash
    # commands retain the old forms, so errors can be explained locally.
    def marked(value):return len(value)>1 and value[0] in "-ـ"
    if not explicit:
        if cmd in RATINGS:
            tail=[w for w in words[1:] if not re.fullmatch(r"#\d+",w)]
            if tail and not marked(tail[0]) and tail[0].casefold() not in {"mission","task","skill"}:return None
            if tail and tail[0].casefold()=="skill" and (len(tail)<2 or not marked(tail[1])):return None
            if tail and tail[0].casefold()=="task" and (len(tail)<2 or not tail[1].isdigit()):return None
        elif cmd in {"rename","resetname","suggest"}:
            if len(words)<2:return None
            idx=2 if cmd=="suggest" and words[1].casefold()=="skill" else 1
            if len(words)<=idx or not marked(words[idx]):return None
        elif cmd=="suggestions":
            if len(words)>1:
                idx=2 if words[1].casefold()=="skill" else 1
                if len(words)<=idx or not marked(words[idx]):return None
        elif cmd=="usage":
            if len(words)>1 and words[1].casefold()!="all" and not re.fullmatch(r"#\d+",words[1]):return None
        elif len(words)>2 and not marked(words[2]):return None
    ledger=Ledger(store);agents=store.agents()
    project_skills=project_skills() if callable(project_skills) else project_skills
    ids=set(store.skill_ids())|ledger.skill_ids(project)|{"project:"+s for s in project_skills}
    def aid(x):return resolve_agent(agents,x.lstrip("-ـ"))
    def skill(x):
        x=x.lstrip("-ـ").casefold().removeprefix("dromar:").removeprefix("engomar:")
        if x not in ids and "project:"+x in ids:x="project:"+x
        if x not in ids:raise ValueError("Unknown skill")
        return x
    try:
        if cmd in RATINGS:
            tail=words[1:];mid=None
            refs=[x for x in tail if re.fullmatch(r"#\d+",x)]
            if len(refs)>1:raise ValueError("Specify one mission ID")
            if refs:mid=int(refs[0][1:]);tail.remove(refs[0])
            kind,target="mission","mission"
            if tail:
                if tail[0].casefold()=="skill":
                    if len(tail)<2:raise ValueError("Use bad skill -NAME")
                    kind,target="skill",skill(tail[1]);tail=tail[2:]
                elif tail[0].casefold()=="task":
                    if len(tail)<2 or not tail[1].isdigit():raise ValueError("Use good task 123")
                    kind,target="task",str(int(tail[1]));tail=tail[2:]
                elif tail[0].casefold()=="mission":tail=tail[1:]
                else:kind,target="agent",aid(tail[0]);tail=tail[1:]
            mid=ledger.vote(project,session,kind,target,RATINGS[cmd],redact(" ".join(tail)),mid)
            n=analyze(store,project)
            return frame("Feedback",[f"{ICONS[cmd]} {cmd} | {kind} {target} | Mission #{mid}","Vote saved (one per target per mission)."+(f" 💡 {n} new suggestions" if n else "")])
        if cmd=="rename":
            if len(words) not in {3,4} or len(words)==4 and words[2].casefold()!="to":raise ValueError("Use rename -Reader Ali")
            k=aid(words[1]);rename(store,k,words[-1]);return f"✅ {k} → {words[-1]} | history preserved"
        if cmd=="resetname":
            if len(words)!=2:raise ValueError("Use resetname -Ali")
            k=aid(words[1]);rename(store,k);return f"✅ Original name restored: {k}"
        if cmd=="suggest":
            if len(words)<3:raise ValueError("Use suggest -NAME description or suggest skill -NAME description")
            if words[1].casefold()=="skill":
                if len(words)<4:raise ValueError("Use suggest skill -NAME description")
                kind,target,start="skill",skill(words[2]),3
            else:kind,target,start="agent",aid(words[1]),2
            p,_=ledger.suggest(project,kind,target,redact(" ".join(words[start:])))
            return f"💡 P{p:02d} saved | {kind} {target} | Evolve-Plan DrOmar"
        if cmd=="suggestions":
            kind=target=None
            if len(words)==3 and words[1].casefold()=="skill":kind,target="skill",skill(words[2])
            elif len(words)==2:kind,target="agent",aid(words[1])
            elif len(words)!=1:raise ValueError("Use suggestions [-NAME] or suggestions skill -NAME")
            return frame("Suggestions",suggestions(store,project,kind,target) or ["No linked suggestions."])
        if cmd=="usage":
            if len(words) in {2,3} and words[1].casefold()=="all" and (len(words)==2 or words[2].casefold()=="detail"):return usage_report(store,project,verbose=len(words)==3)
            show_calls=len(words)==3 and words[2].casefold()=="calls"
            if len(words)>2 and not show_calls:raise ValueError("Use usage, usage #ID calls or usage all")
            mid=int(words[1][1:]) if len(words)>=2 and re.fullmatch(r"#\d+",words[1]) else None
            if len(words)>=2 and mid is None:raise ValueError("Use usage #ID or usage all")
            selected=ledger.find(project,mid) if mid is not None else ledger.latest(project,session)
            return usage_report(store,project,selected["id"],show_calls)
        detailed=len(words)==4 and words[3].casefold()=="detail" and cmd in {"agent","agents"}
        if len(words)>3 and not detailed:raise ValueError("Use agent perf [-NAME] [detail] or skill perf [-NAME]")
        return agent_report(store,project,aid(words[2]) if len(words)>=3 else None,verbose=detailed) if cmd in {"agent","agents"} else skill_report(store,project,ids,skill(words[2]) if len(words)==3 else None)
    except (ValueError,KeyError) as exc:return "⚠ "+str(exc)
    except sqlite3.IntegrityError:return "⚠ Name already in use or conflicting local data"
