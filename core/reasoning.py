"""Read exact cached model metadata; never invent supported efforts or read credentials."""
import json
import os
from pathlib import Path
from .routing import EFFORTS

def levels_from_entry(entry):
    for key in ("supported_reasoning_efforts","supported_reasoning_levels","reasoning_levels","reasoning_efforts"):
        if key not in entry: continue
        raw=entry[key]
        if not isinstance(raw,(list,tuple)): continue
        out=[]
        for item in raw:
            v=item if isinstance(item,str) else item.get("effort",item.get("reasoning_effort")) if isinstance(item,dict) else None
            if isinstance(v,str) and v in EFFORTS|{"ultra"} and v not in out: out.append(v)
        if out or not raw: return tuple(out)
    return None

def cached_efforts(home,provider,model):
    paths=[Path(home)/"provider_models_cache.json"]
    if provider=="openai-codex":
        paths.append(Path(os.environ.get("CODEX_HOME") or Path.home()/".codex")/"models_cache.json")
    for path in paths:
        try:
            if path.stat().st_size>8_000_000: continue
            payload=json.loads(path.read_text(encoding="utf-8"))
        except (OSError,ValueError): continue
        if not isinstance(payload,dict): continue
        section=payload.get(provider,payload) if path.name=="provider_models_cache.json" else payload
        if not isinstance(section,dict): continue
        models=section.get("models",[])
        if isinstance(models,dict):
            models=[{"id":k,**v} for k,v in models.items() if isinstance(v,dict)]
        if not isinstance(models,list): continue
        for entry in models:
            if isinstance(entry,dict) and model in (entry.get("id"),entry.get("slug"),entry.get("model")):
                levels=levels_from_entry(entry)
                if levels is not None: return levels
    return None
