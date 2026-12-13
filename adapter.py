"""Public Hermes delegation provider adapter. Native Hermes owns actual child execution."""
from agent.delegation_provider import DelegationProvider, DelegationRouteError
from .core.routing import roles, route

class EngOmarDelegation(DelegationProvider):
    @property
    def name(self):
        return "engomar"

    def task_parameters(self, config):
        return {
            "engomar_role": {"type": "string", "enum": [r["id"] for r in roles()],
                             "description": "EngOmar specialist role. Omit outside EngOmar."},
            "engomar_complexity": {"type": "string", "enum": ["quick", "standard", "complex"],
                                   "description": "Minimum appropriate model tier, not reasoning effort."}
        }

    def description(self, config):
        return "When EngOmar is active, choose an appropriate specialist and complexity per task. " + "; ".join(r["id"] + ": " + r["description"] for r in roles())

    def route_task(self, task, config):
        role_id = task.get("engomar_role")
        if not role_id:
            return dict(config)  # unchanged ordinary Hermes delegation
        role = next((r for r in roles() if r["id"] == role_id), None)
        if not role:
            raise DelegationRouteError("Unknown EngOmar agent.")
        cfg = self.settings(config)
        try:
            return route(role, task.get("engomar_complexity", role["tier"]),
                         cfg.get("provider"), cfg.get("models", []))
        except ValueError as exc:
            raise DelegationRouteError(str(exc)) from exc
