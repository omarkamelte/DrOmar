"""Provider receipt normalization and conservative aggregation; no host imports."""
def number(usage,*names):
    for n in names:
        v=usage.get(n) if isinstance(usage,dict) else getattr(usage,n,None)
        if isinstance(v,int) and not isinstance(v,bool) and 0<=v<=2**53-1:return v
    return None

def breakdown(usage):
    i=number(usage,"input_tokens","prompt_tokens");o=number(usage,"output_tokens","completion_tokens")
    t=number(usage,"total_tokens")
    def nested(*names):
        for name in names:
            x=usage.get(name) if isinstance(usage,dict) else getattr(usage,name,None)
            if x is not None:return x
        return None
    c=number(usage,"cached_tokens","cached_input_tokens","cache_read_input_tokens","cache_read_tokens")
    r=number(usage,"reasoning_tokens")
    if c is None:c=number(nested("input_tokens_details","prompt_tokens_details"),"cached_tokens")
    if r is None:r=number(nested("output_tokens_details","completion_tokens_details"),"reasoning_tokens")
    return i,o,c,r,t

def merge(old,new):
    """Fill missing fields only, reporting disagreement by field index."""
    conflicts=tuple(i for i,(a,b) in enumerate(zip(old,new)) if a is not None and b is not None and a!=b)
    return tuple(a if a is not None else b for a,b in zip(old,new)),conflicts

def amount(i,o,total):
    """Return known minimum, full total flag, and whether any value is known."""
    if total is not None:return total,True,True
    if i is not None and o is not None:return i+o,True,True
    return (i or 0)+(o or 0),False,i is not None or o is not None

def sql_total(alias="u"):
    # NULL means no known value. Cache and reasoning are never added again.
    return f"CASE WHEN {alias}.total_tokens IS NOT NULL THEN {alias}.total_tokens WHEN {alias}.input_tokens IS NOT NULL OR {alias}.output_tokens IS NOT NULL THEN COALESCE({alias}.input_tokens,0)+COALESCE({alias}.output_tokens,0) END"

def sql_full(alias="u"):
    return f"({alias}.total_tokens IS NOT NULL OR ({alias}.input_tokens IS NOT NULL AND {alias}.output_tokens IS NOT NULL))"
