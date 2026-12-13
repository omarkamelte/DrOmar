"""Native Hermes role delegation; official defaults plus local user overrides."""
from agent.delegation_provider import DelegationProvider, DelegationRouteError
from plugins.plugin_storage import plugin_data_dir
from .core.routing import route, effective_catalog, discover_cached_models
from .core.store import UserStore
from .core.identity import PLUGIN_ID

class DrOmarDelegation(DelegationProvider):
    def __init__(self,legacy=False):
        super().__init__()
        self._legacy=legacy
    @property
    def name(self): return "engomar" if self._legacy else "dromar"
    def task_parameters(self, config):
        # Keep schema stable while the local roster evolves; validate on dispatch.
        return {"dromar_role":{"type":"string","description":"Enabled DrOmar role ID from session guidance."},
                "dromar_complexity":{"type":"string","enum":["quick","standard","complex"],"description":"Minimum adequate model tier."},
                "dromar_skills":{"type":"array","items":{"type":"string"},"description":"Optional relevant enabled skill IDs discovered via dromar_catalog."},
                "dromar_scripts":{"type":"array","items":{"type":"string"},"description":"Optional relevant enabled formula IDs discovered via dromar_catalog."}}
    def description(self, config):
        return "For DrOmar tasks use an enabled role ID and minimum adequate complexity; omit role for ordinary Hermes tasks."
    def route_task(self, task, config):
        role_id=task.get("dromar_role") or task.get("engomar_role")
        if not role_id: return dict(config)
        store=UserStore(plugin_data_dir(PLUGIN_ID)/"state.sqlite3")
        role=store.agents().get(role_id)
        if not role: raise DelegationRouteError("Unknown DrOmar agent.")
        cfg=effective_catalog(store.catalog(),discover_cached_models(plugin_data_dir(PLUGIN_ID).parent.parent),self.settings(config))
        try:
            return route(role,task.get("dromar_complexity",task.get("engomar_complexity",role["tier"])),cfg.get("provider"),cfg.get("models",[]))
        except ValueError as exc:
            raise DelegationRouteError(str(exc)) from exc

# Import compatibility for external adapters.
EngOmarDelegation = DrOmarDelegation
