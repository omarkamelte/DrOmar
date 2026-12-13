"""User-owned policy. No automatic inference or publication."""
from dataclasses import dataclass,asdict
import json

@dataclass(frozen=True)
class Policy:
    mode:str="passive"
    budget:int=5000
    max_proposals:int=3
    approval:str="required"

def policy(store):
    raw=store.setting("improvement_policy",{})
    return Policy(**{k:v for k,v in raw.items() if k in Policy.__dataclass_fields__})

def change_policy(store,key,value):
    p=asdict(policy(store))
    if key=="mode":
        if value not in {"off","passive","assisted","budgeted"}:
            raise ValueError("Choose off, passive, assisted or budgeted. Automatic unattended evolution is not enabled.")
    elif key=="budget":
        value=int(value)
        if not 0<=value<=100000: raise ValueError("Budget must be 0–100000 tokens")
    elif key=="max-proposals":
        key="max_proposals";value=int(value)
        if not 1<=value<=5: raise ValueError("Choose 1–5 proposals")
    elif key=="approval":
        if value!="required": raise ValueError("Publication approval is mandatory in this release")
    else: raise ValueError("Unknown evolution setting")
    p[key]=value
    with store.db() as db:
        db.execute("INSERT INTO eo_settings VALUES ('improvement_policy',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(json.dumps(p),))
        store.audit(db,"user improvement policy changed")
    return Policy(**p)
