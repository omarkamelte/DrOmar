"""Native Hermes role delegation; official defaults plus local user overrides."""
from agent.delegation_provider import DelegationProvider, DelegationRouteError
from plugins.plugin_storage import plugin_data_dir
from .core.routing import route, effective_catalog, discover_cached_models, EFFORTS
from .core.store import UserStore
from .core.identity import PLUGIN_ID, state_path

class DrOmarDelegation(DelegationProvider):
    @property
    def name(self): return PLUGIN_ID
    def task_parameters(self, config):
        # Keep schema stable while the local roster evolves; validate on dispatch.
        return {"dromar_role":{"type":"string","description":"Enabled DrOmar role ID from session guidance."},
                "dromar_complexity":{"type":"string","enum":["quick","standard","complex"],"description":"Minimum adequate model tier."},
                "dromar_effort":{"type":"string","enum":sorted(EFFORTS),"description":"Minimum adequate reasoning effort for this task; explicit user role settings take precedence."},
                "dromar_skills":{"type":"array","items":{"type":"string"},"description":"Optional relevant enabled skill IDs discovered via dromar_catalog."},
                "dromar_scripts":{"type":"array","items":{"type":"string"},"description":"Optional relevant enabled formula IDs discovered via dromar_catalog."}}
    def description(self, config):
        return "For DrOmar tasks use an enabled role ID and minimum adequate complexity; omit role for ordinary Hermes tasks."
    def route_task(self, task, config):
        role_id=task.get("dromar_role") or task.get("engomar_role")
        if not role_id: return dict(config)
        try: store=UserStore(state_path(plugin_data_dir))
        except RuntimeError as exc: raise DelegationRouteError(str(exc)) from exc
        role=store.agents().get(role_id)
        if not role: raise DelegationRouteError("Unknown DrOmar agent.")
        cfg=effective_catalog(store.catalog(),discover_cached_models(plugin_data_dir(PLUGIN_ID).parent.parent),self.settings(config))
        requested_effort=task.get("dromar_effort")
        if requested_effort is not None and (not isinstance(requested_effort,str) or requested_effort not in EFFORTS):
            raise DelegationRouteError("Unsupported task reasoning effort.")
        effort=store.overrides().get(role_id,{}).get("reasoning",requested_effort)
        try:
            chosen=route(role,task.get("dromar_complexity",task.get("engomar_complexity",role["tier"])),cfg.get("provider"),cfg.get("models",[]),reasoning=effort)
            # Public provider label; Hermes owns rendering and actual model display.
            chosen["label"]=role.get("name",role_id)
            return chosen
        except ValueError as exc:
            raise DelegationRouteError(str(exc)) from exc

# Import compatibility for external adapters.
EngOmarDelegation = DrOmarDelegation
