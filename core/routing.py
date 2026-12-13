"""Pure OpenAI routing policy. No auth access and no inference calls."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = {"openai", "openai-codex"}
POLICY = json.loads((ROOT / "registry" / "model-policy.json").read_text(encoding="utf-8"))
TIERS = POLICY["complexity_min_rank"]
EFFORTS = {"low", "medium", "high", "xhigh", "max", "minimal", "none"}
MODEL_ID = re.compile(r"^(?:gpt-[0-9][a-zA-Z0-9._-]*|o[134][a-zA-Z0-9._-]*)$")

def roles():
    agents = json.loads((ROOT / "registry" / "agents.json").read_text(encoding="utf-8"))
    bindings = json.loads((ROOT / "registry" / "skill-bindings.json").read_text(encoding="utf-8"))
    # Compatibility view for runtime callers; registry files remain independent.
    return [{**a, **POLICY["roles"][a["id"]], "skills": list(bindings.get(a["id"], []))} for a in agents]

def family_rank(model):
    name = model.casefold()
    for i, family in enumerate(POLICY["family_order"]):
        if re.search(r"(?:^|[-.])" + family + r"(?:$|[-.])", name):
            return i
    return None

def valid_model(model):
    return isinstance(model, str) and bool(MODEL_ID.fullmatch(model))

def discover_cached_models(home):
    """Read the documented Hermes picker cache, not auth.json or .env.
    Cache entries are advertised, not proof of current entitlement."""
    path = Path(home) / "provider_models_cache.json"
    try:
        if path.stat().st_size > 4_000_000:
            return {}
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(payload, dict):
        return {}
    found = {}
    for provider in sorted(PROVIDERS):
        entry = payload.get(provider)
        if not isinstance(entry, dict):
            continue
        models = entry.get("models", [])
        if not isinstance(models, list):
            continue
        ids = [m if isinstance(m, str) else m.get("id") if isinstance(m, dict) else None for m in models]
        found[provider] = sorted({m for m in ids if valid_model(m)})
    return found

def effective_catalog(confirmed, advertised, backend_settings=None):
    """User choices win; discovery is provisional and never changes auth or billing."""
    for config,source in ((confirmed,"confirmed"),(backend_settings,"configured")):
        if config and config.get("provider") in PROVIDERS and config.get("models"):
            return {**config,"source":source}
    # Auto-discovery must not silently switch to metered API billing.
    models=sorted({m for m in advertised.get("openai-codex",[]) if valid_model(m)})
    if models:
        normal=[m for m in models if not re.search(r"-\d+[km]$",m,re.I) or re.sub(r"-\d+[km]$","",m,flags=re.I) not in models]
        return {"provider":"openai-codex","models":normal,"source":"auto (cached)"}
    return {"source":"unavailable","models":[]}

def route(role, complexity, provider, models, override=None, reasoning=None):
    if provider not in PROVIDERS:
        raise ValueError("Choose openai or openai-codex explicitly; no cross-provider fallback.")
    if complexity not in TIERS:
        raise ValueError("Invalid task complexity.")
    allowed = sorted({m for m in models if valid_model(m)})
    if not allowed:
        raise ValueError("No OpenAI catalog. Sign in with Hermes /model or confirm models explicitly.")
    if not role.get("enabled", False):
        raise ValueError("Agent disabled.")
    effort = reasoning or role.get("reasoning", "low")
    if effort not in EFFORTS:
        raise ValueError("Unsupported reasoning request.")
    pinned = override or role.get("model", "auto")
    if pinned != "auto":
        if pinned not in allowed:
            raise ValueError("Pinned model is not in the confirmed catalog.")
        model = pinned
    else:
        min_rank = max(TIERS[complexity], TIERS[role["tier"]])
        ranked = [(family_rank(m), m) for m in allowed if family_rank(m) is not None]
        adequate = sorted((r, m) for r, m in ranked if r >= min_rank)
        if adequate:
            rank = adequate[0][0]
            model = sorted((m for r, m in adequate if r == rank), key=version_key, reverse=True)[0]
        elif len(allowed) == 1:
            model = allowed[0]  # explicit single-model configuration
        else:
            raise ValueError("No adequate known model tier. Pin an available model explicitly.")
    return {"provider": provider, "model": model, "reasoning_effort": effort,
            "fallback_providers": [], "label": role["id"]}

def version_key(model):
    numbers = tuple(int(x) for x in re.findall(r"\d+", model)[:3])
    return numbers, model
