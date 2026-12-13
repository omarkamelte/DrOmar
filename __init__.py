"""Hermes adapter. Only local, user-initiated sessions may configure EngOmar."""
import json
from pathlib import Path
from .core.session import SessionController
from .core.store import UserStore, project_id
from .core.config import Config
from .core.routing import discover_cached_models
from .adapter import EngOmarDelegation
from plugins.plugin_storage import plugin_data_dir
from agent.runtime_cwd import resolve_agent_cwd

LOCAL={"cli","tui","local","desktop"}

def register(ctx):
    def services():
        path=plugin_data_dir("engomar")/"state.sqlite3"
        return SessionController(path),UserStore(path)
    def scope():
        return project_id(resolve_agent_cwd())
    def redact(text):
        return ctx.redact_text(text,force=True)
    def supported(provider,model):
        try:
            from providers import get_provider_profile
            profile=get_provider_profile(provider)
            return profile.supported_reasoning_efforts(model) if profile else None
        except (ImportError,AttributeError,TypeError,ValueError):
            return None
    def config(store):
        return Config(store,discover_cached_models(plugin_data_dir("engomar").parent.parent),supported,redact)
    def command(raw_args,*,session_id="",platform="",**kwargs):
        if platform not in LOCAL: return "EngOmar supports local Hermes sessions only."
        c,s=services()
        action=raw_args.strip().casefold()
        if not session_id: return "Start a normal Hermes session first (session ID unavailable)."
        project=scope()
        if action=="ask":
            s.session(session_id,project)
            return c.command(session_id,"ask")
        if action=="close":
            s.session(session_id,project)
            return c.command(session_id,"close")
        if action=="config":
            s.session(session_id,project,True)
            return config(s).overview()
        if action=="evolve":
            return c.command(session_id,"evolve")
        if action=="models": return config(s).models()
        if action=="agents": return config(s).roster()
        if action=="status" or not action: return c.command(session_id,"status")
        if action.startswith("config "): return config(s).handle(project,raw_args.strip()[7:])
        return "Usage: /engomar ask|close|config|evolve|status|models|agents"
    def pre_llm_call(session_id="",user_message=None,platform="",parent_session_id=None,**kwargs):
        if parent_session_id or platform not in LOCAL or not session_id: return None
        c,s=services()
        p=scope()
        info=s.session_info(session_id)
        if info and info["project"]!=p:
            c.set_active(session_id,False);s.session(session_id,p)
        if isinstance(user_message,str):
            normalized=" ".join(user_message.casefold().split())
            commands={"ask engomar":"ask","close engomar":"close","config engomar":"config","evolve engomar":"evolve"}
            if normalized in commands:
                return {"action":"block","message":command(commands[normalized],session_id=session_id,platform=platform)}
            if s.session_info(session_id).get("configuring"):
                if normalized in {"done","exit config"}:
                    s.session(session_id,p)
                    return {"action":"block","message":"Config closed. Prior activation state preserved."}
                return {"action":"block","message":config(s).handle(p,user_message)}
        if not c.active(session_id): return None
        result=c.before_turn(session_id,user_message)
        enabled=[r for r in s.agents().values() if r["enabled"]]
        disabled=s.disabled_skills()
        descriptions="; ".join(r["id"]+": "+r["description"]+" (skills "+", ".join(x for x in r["skills"] if x not in disabled)+")" for r in enabled)
        result["context"]+="\nAvailable roles: "+descriptions+"\nUse native delegate_task with engomar_role and engomar_complexity only when justified; show actual route receipts. Use engomar:skill via skill_view on demand. For reusable improvements call engomar_propose; do not change your own installation. Only the user can apply proposals using Evolve."
        return result
    def pre_tool_call(tool_name="",args=None,session_id="",**kwargs):
        args=args or {}
        if tool_name not in {"delegate_task","skill_view","engomar_propose"}: return None
        c,s=services()
        if tool_name=="engomar_propose" and not c.active(session_id):
            return {"action":"block","message":"Activate EngOmar first; parent may submit child proposals."}
        if tool_name=="skill_view":
            name=args.get("name",args.get("skill_name",""))
            if isinstance(name,str) and name.startswith("engomar:") and name.split(":",1)[1] in s.disabled_skills():
                return {"action":"block","message":"This EngOmar skill is disabled by the user."}
        if tool_name=="delegate_task":
            tasks=args.get("tasks") or [args]
            if not isinstance(tasks,list): return None
            selected=[x for x in tasks if isinstance(x,dict) and x.get("engomar_role")]
            if selected and not c.active(session_id):
                return {"action":"block","message":"EngOmar role routing requires activation."}
            if len(selected)>3:
                return {"action":"block","message":"EngOmar preview supports at most three children per call."}
            for t in selected:
                if not s.agents().get(t["engomar_role"],{}).get("enabled"):
                    return {"action":"block","message":"Unknown or disabled EngOmar role."}
        return None
    def propose(args,session_id="",**kwargs):
        c,s=services()
        if not c.active(session_id): return json.dumps({"error":"EngOmar inactive"})
        project=s.session_info(session_id).get("project")
        try:
            pid=s.propose(project,"agent",redact(str(args["proposal"])))
            return json.dumps({"proposal_id":pid,"state":"pending"})
        except (ValueError,KeyError) as exc:
            return json.dumps({"error":str(exc)})
    def post_api_request(session_id="",api_request_id="",provider="",model="",usage=None,api_duration=None,**kwargs):
        c,s=services()
        if c.active(session_id):
            s.record(s.session_info(session_id).get("project"),api_request_id,provider,model,usage,api_duration)
    ctx.register_hook("pre_llm_call",pre_llm_call)
    ctx.register_hook("pre_tool_call",pre_tool_call)
    ctx.register_hook("post_api_request",post_api_request)
    ctx.register_command("engomar",command,description="EngOmar: ask, close, config, evolve, status, models, agents")
    ctx.register_delegation_provider(EngOmarDelegation())
    ctx.register_tool(name="engomar_propose",toolset="engomar",schema={"name":"engomar_propose","description":"Queue a reusable capability improvement during an active EngOmar task. Does not execute it.","parameters":{"type":"object","properties":{"proposal":{"type":"string","description":"Generic improvement, rationale and expected validation. No project secrets."}},"required":["proposal"],"additionalProperties":False}},handler=propose)
    for child in sorted((Path(__file__).parent/"skills").iterdir()):
        if child.is_dir() and (child/"SKILL.md").is_file():
            ctx.register_skill(child.name,child/"SKILL.md")
