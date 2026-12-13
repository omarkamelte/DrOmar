"""Native Hermes role delegation; official defaults plus local user overrides."""
from agent.delegation_provider import DelegationProvider, DelegationRouteError
from plugins.plugin_storage import plugin_data_dir
from .core.routing import route, effective_catalog, discover_cached_models
from .core.store import UserStore

class EngOmarDelegation(DelegationProvider):
    @property
    def name(self): return "engomar"
    def task_parameters(self, config):
        # Keep schema stable while the local roster evolves; validate on dispatch.
        return {"engomar_role":{"type":"string","description":"Enabled EngOmar role ID from session guidance."},
                "engomar_complexity":{"type":"string","enum":["quick","standard","complex"],"description":"Minimum adequate model tier."},
                "engomar_skills":{"type":"array","items":{"type":"string"},"description":"Optional relevant enabled skill IDs discovered via engomar_catalog."},
                "engomar_scripts":{"type":"array","items":{"type":"string"},"description":"Optional relevant enabled formula IDs discovered via engomar_catalog."}}
    def description(self, config):
        return "For EngOmar tasks use an enabled role ID and minimum adequate complexity; omit role for ordinary Hermes tasks."
    def route_task(self, task, config):
        role_id=task.get("engomar_role")
        if not role_id: return dict(config)
        store=UserStore(plugin_data_dir("engomar")/"state.sqlite3")
        role=store.agents().get(role_id)
        if not role: raise DelegationRouteError("Unknown EngOmar agent.")
        cfg=effective_catalog(store.catalog(),discover_cached_models(plugin_data_dir('engomar').parent.parent),self.settings(config))
        try:
            return route(role,task.get("engomar_complexity",role["tier"]),cfg.get("provider"),cfg.get("models",[]))
        except ValueError as exc:
            raise DelegationRouteError(str(exc)) from exc
