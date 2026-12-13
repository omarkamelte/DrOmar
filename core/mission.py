"""Compact mission preview; validates role/capability references, no inference."""
from .dashboard import cell
from .routing import route

def mission_preview(tasks,caps,catalog):
    if not isinstance(tasks,list) or not 1<=len(tasks)<=12: raise ValueError("Plan requires 1–12 steps")
    lines=["🔷 ENGOMAR | MISSION PLAN"]
    allowed_scripts={x["id"] for x in caps.query("scripts")}
    for i,t in enumerate(tasks,1):
        aid=t.get("role",t.get("engomar_role"))
        a=caps.agents.get(aid)
        if not a or not a["enabled"]: raise ValueError("Unknown or disabled role")
        skills=t.get("skills",t.get("engomar_skills",[]));scripts=t.get("scripts",t.get("engomar_scripts",[]))
        if not isinstance(skills,list) or not isinstance(scripts,list) or any(x not in caps.for_role(aid) for x in skills) or any(x not in allowed_scripts for x in scripts): raise ValueError("Unknown or disabled capability")
        goal=cell(t.get("goal","")).strip()
        if not goal: raise ValueError("Provide a one-line goal")
        model=route(a,t.get("engomar_complexity",a["tier"]),catalog.get("provider"),catalog.get("models",[]))["model"]
        lines.append(f"🟦 {i:02d} {a.get('name',aid)} · {model} · {a['reasoning']}")
        lines.append("   Skills: "+(", ".join(skills) or "none")+(" | Scripts: "+", ".join(scripts) if scripts else ""))
        lines.append("   Do: "+goal[:160])
    lines.append("▶ Execute only the necessary steps; update plan if scope changes.")
    return "\n".join(lines)
