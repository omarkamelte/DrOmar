import re
import unicodedata

def resolve_agent(agents,value):
    from ..commands import agent_numbers
    key=unicodedata.normalize("NFC",value.strip().lstrip("-ـ")).casefold()
    if key in agents: return key
    if key in agent_numbers(agents): return agent_numbers(agents)[key]
    if key in {"omar","engomar","dromar"}: return "principal-engineer"
    matches=[k for k,v in agents.items() if key in {v.get("name",k).casefold(),v.get("original_name",k).casefold()}]
    if len(matches)==1:return matches[0]
    raise ValueError("Unknown or ambiguous agent: "+value[:60])

def rename(store,aid,name=None):
    if aid=="principal-engineer": raise ValueError("DrOmar is the product identity; rename specialist agents only")
    agents=store.agents()
    if aid not in agents: raise ValueError("Unknown agent")
    if name is not None:
        name=unicodedata.normalize("NFC",name.strip())
        if not 1<=len(name)<=32 or not all(c.isalnum() or c in "_-" for c in name): raise ValueError("Use a single name (1–32 letters, digits, hyphens or underscores)")
        key=name.casefold()
        if key in {"omar","engomar","dromar","skill","agent","all","good","bad","vgood","vbad","mission","task","usage","suggest","suggestions","rename","resetname","perf","global"} or re.fullmatch(r"agnt\d+",key):raise ValueError("Reserved name")
        if any(k!=aid and key in {k.casefold(),v.get("name",k).casefold(),v.get("original_name",k).casefold()} for k,v in agents.items()):raise ValueError("Name already in use")
    with store.db() as db:
        db.execute("BEGIN IMMEDIATE")
        if name is None: db.execute("DELETE FROM eo_agent_aliases WHERE agent=?",(aid,))
        else: db.execute("INSERT INTO eo_agent_aliases VALUES (?,?,?) ON CONFLICT(agent) DO UPDATE SET name=excluded.name,folded=excluded.folded",(aid,name,name.casefold()))
        store.audit(db,"local agent display name changed: "+aid)

def references(agents,text):
    """Resolve explicit mentions, never infer a role from ordinary words."""
    if not isinstance(text,str):return []
    found=[]
    for m in re.finditer(r"(?<![\w-])[-ـ]([\w-]{1,32})(?![\w-])",text):
        try:aid=resolve_agent(agents,m[1])
        except ValueError:continue
        if aid not in found:found.append(aid)
    return found
