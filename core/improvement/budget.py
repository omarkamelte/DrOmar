"""Explicit soft token budget; host max_tokens limits output, not total input."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Selection:
    ids:tuple
    budget:int
    allow_soft:bool=False

def parse_selection(raw):
    m=re.fullmatch(r"evolve engomar ((?:p?\d+\s+){1,5})budget (\d+)( allow-soft)?",raw.strip().casefold())
    if not m: raise ValueError("Use Evolve EngOmar P01 budget 5000 allow-soft (see plan for IDs)")
    ids=tuple(int(x.removeprefix("p")) for x in m[1].split())
    if len(set(ids))!=len(ids) or any(i<1 for i in ids): raise ValueError("Select distinct positive proposal IDs")
    return Selection(ids,int(m[2]),bool(m[3]))

def usage_total(usage):
    def val(name):
        v=usage.get(name) if isinstance(usage,dict) else getattr(usage,name,None)
        return v if isinstance(v,int) and not isinstance(v,bool) and v>=0 else None
    t=val("total_tokens")
    if t is not None and t>0:return t
    i,o=val("input_tokens"),val("output_tokens")
    return i+o if i is not None and o is not None and i+o>0 else None

class Budget:
    def __init__(self,limit,max_calls):
        self.limit=limit;self.max_calls=max_calls;self.calls=0;self.observed=0;self.stopped=False;self.reason=""
    def reserve(self,instructions,payload,max_output):
        if self.stopped: raise ValueError(self.reason)
        if self.calls>=self.max_calls: raise ValueError("Authorized call count exhausted")
        # Conservative local byte estimate + envelope margin, not a provider guarantee.
        estimate=len(instructions.encode("utf-8"))+len(payload.encode("utf-8"))+128
        remaining=self.limit-self.observed-estimate
        if remaining<128: raise ValueError("Remaining soft budget insufficient for next call")
        cap=min(max_output,remaining)
        self.calls+=1
        return cap
    def settle(self,usage):
        t=usage_total(usage)
        if t is None:
            self.stopped=True;self.reason="Provider did not report total usage; further calls stopped"
            raise ValueError(self.reason)
        self.observed+=t
        if self.observed>self.limit:
            self.stopped=True;self.reason="Soft budget exceeded by provider-reported usage; further calls stopped"
            raise ValueError(self.reason)
    def abort(self):
        self.stopped=True;self.reason="Call failed or usage unavailable; further calls stopped"
