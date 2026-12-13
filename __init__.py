"""Hermes native entrypoint; no provider credentials or private Hermes imports."""
from .core.session import SessionController
from plugins.plugin_storage import plugin_data_dir

def register(ctx):
    def controller():
        return SessionController(plugin_data_dir("engomar") / "state.sqlite3")

    def pre_llm_call(session_id="", user_message=None, platform="", parent_session_id=None, **kwargs):
        if parent_session_id or platform not in {"cli", "tui", "local", "desktop"}:
            return None
        return controller().before_turn(session_id, user_message)

    def command(raw_args, *, session_id="", platform="", **kwargs):
        if platform not in {"cli", "tui", "local", "desktop"}:
            return "EngOmar v0.1 supports local Hermes sessions only."
        return controller().command(session_id, raw_args)

    ctx.register_hook("pre_llm_call", pre_llm_call)
    ctx.register_command("engomar", command, description="EngOmar: ask, close, status")
