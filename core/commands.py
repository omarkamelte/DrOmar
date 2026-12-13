"""Strict shortcuts, stable display references, and conservative typo recovery."""
import re
from difflib import get_close_matches
from .routing import family_rank, version_key, valid_model

def legacy_command(text):
    # Match command prefix only. Never rewrite proposal content or arbitrary user text.
    return re.sub(r"^((?:ask|close|config|evolve|evolve-plan|approve|reject|feedback) )engomar(?= |$)",r"\g<1>dromar",text)

PRODUCT_COMMANDS=("ask dromar","close dromar","config dromar","evolve dromar","evolve-plan dromar")
def product_command(raw):
    text=legacy_command(" ".join(raw.casefold().split()))
    if text in PRODUCT_COMMANDS: return text,None
    if text in {"config engomat","config dromat"}: return "config dromar",None
    if len(text.split())!=2: return None,None
    if get_close_matches(text.split()[-1],["engomar"],n=1,cutoff=.76): text=text.split()[0]+" dromar"
    if not get_close_matches(text.split()[-1],["dromar"],n=1,cutoff=.76): return None,None
    hits=get_close_matches(text,PRODUCT_COMMANDS,n=2,cutoff=.84)
    # Never autocorrect a mutating activation or evolution command.
    if len(hits)==1: return None,"Did you mean "+hits[0]+"? Type it exactly."
    return None,None

def agent_numbers(agents):
    return {f"agnt{i:02d}":aid for i,aid in enumerate(agents,1)}

def model_numbers(catalog):
    models=sorted(set(catalog.get("models",[])))
    return {f"{i:02d}":m for i,m in enumerate(models,1)}

def resolve_model(value,catalog):
    value=value.strip().casefold()
    choices=model_numbers(catalog)
    if value=="auto": return value
    m=re.fullmatch(r"(?:model\s*|m)?(\d{1,3})",value)
    if m:
        if int(m[1])==0: raise ValueError("Model 00 is not a listed model; use auto.")
        try: return choices[f"{int(m[1]):02d}"]
        except KeyError: raise ValueError("Unknown model number. Type show models.") from None
    if value in choices.values(): return value
    if value in {"luna","terra","sol","astra"}:
        models=[m for m in choices.values() if re.search(r"(?:^|[-.])"+value+r"(?:$|[-.])",m)]
        if models: return max(models,key=lambda m:(not bool(re.search(r"-\d+[km]$",m)),version_key(m)))
    raise ValueError("Unknown model. Type show models or use its exact ID.")

def normalize(raw):
    text=" ".join(raw.casefold().split())
    # Config is already explicit; strip a reference marker only in the target slot.
    text=re.sub(r"^((?:setmodel|setthink|change|set|enable agent|disable agent|enable|disable|show agent) )[-ـ](?=\S)",r"\g<1>",text)
    m=re.fullmatch(r"(?:change|set) (\S+) model (?:to )?(.+)",text)
    if m: return f"set {m[1]} model {m[2]}"
    m=re.fullmatch(r"setmodel (\S+) (?:model )?(.+)",text)
    if m: return f"set {m[1]} model {m[2]}"
    m=re.fullmatch(r"(?:change|set) (\S+) (?:thinking|reasoning) (?:to )?(\S+)",text)
    if m: return f"set {m[1]} reasoning {m[2]}"
    m=re.fullmatch(r"setthink (\S+) (\S+)",text)
    if m: return f"set {m[1]} reasoning {m[2]}"
    m=re.fullmatch(r"(enable|disable) (\S+)",text)
    if m: return f"{m[1]} agent {m[2]}"
    if text in {"agents","models","skills","scripts","all"}: return "show "+text
    if text in {"exit","quit","exit config"}: return "done"
    # Preserve exact free-form proposal/note text in Config.handle.
    return text
