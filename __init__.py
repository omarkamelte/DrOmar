"""Hermes adapter; authentication and execution remain owned by Hermes."""
from pathlib import Path
from .core.session import SessionController
from .core.routing import discover_cached_models, roles
from .adapter import EngOmarDelegation
from plugins.plugin_storage import plugin_data_dir

def register(ctx):
    def controller():
        return SessionController(plugin_data_dir("engomar") / "state.sqlite3")

    def pre_llm_call(session_id="", user_message=None, platform="", parent_session_id=None, **kwargs):
        if parent_session_id or platform not in {"cli", "tui", "local", "desktop"}:
            return None
        result = controller().before_turn(session_id, user_message)
        if result and "context" in result:
            result["context"] += "\nUse delegate_task with engomar_role and engomar_complexity only when useful. Start with one child; parallelize independent tasks only. Load named EngOmar skills only when needed. If backend is unavailable, report it; never pretend delegation occurred."
        return result

    def command(raw_args, *, session_id="", platform="", **kwargs):
        if platform not in {"cli", "tui", "local", "desktop"}:
            return "EngOmar supports local Hermes sessions only."
        if raw_args.strip().casefold() == "models":
            catalog = discover_cached_models(plugin_data_dir("engomar").parent.parent)
            return "Advertised in Hermes cache (not entitlement): " + repr(catalog) + "\nConfirm via /model. Use delegation.backends.engomar.models in Hermes config."
        if raw_args.strip().casefold() == "agents":
            return "\n".join(f"{r['id']} | {r['reasoning']} | {r['tier']} | {r['description']}" for r in roles())
        return controller().command(session_id, raw_args)

    ctx.register_hook("pre_llm_call", pre_llm_call)
    ctx.register_command("engomar", command, description="EngOmar: ask, close, status, models, agents")
    ctx.register_delegation_provider(EngOmarDelegation())
    for child in sorted((Path(__file__).parent / "skills").iterdir()):
        if child.is_dir() and (child / "SKILL.md").is_file():
            ctx.register_skill(child.name, child / "SKILL.md")
