"""Read-only, project-scoped skill discovery. Never install or copy project content."""
import re
from pathlib import Path

NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
MAX_BYTES = 128 * 1024
# Generic name-based defaults; no private repository contents are bundled.
RULES = (
    (r"architecture-governance|principal-engineering", ("principal-engineer","architect","developer","backend","frontend","reviewer","security")),
    (r"architecture-reviewer", ("principal-engineer","architect","reviewer","security")),
    (r"codebase-architecture|solution-architect", ("principal-engineer","architect","developer","backend","reviewer")),
    (r"motion-designer|ui-ux|accessibility", ("frontend","ux","reviewer","qa")),
    (r"seo", ("frontend","ux","researcher","reviewer")),
    (r"security", ("security","reviewer","backend")),
    (r"testing|test-automation", ("qa","developer","reviewer")),
    (r"devops|deployment", ("devops","backend")),
)

def root_for(cwd):
    path = Path(cwd).resolve()
    return next((p for p in (path,*path.parents) if (p/".git").exists()),path)

def safe_path(path,root):
    try:
        return path.resolve().is_relative_to(root.resolve()) and not any(p.is_symlink() for p in (path,*[x for x in path.parents if x!=root and x.is_relative_to(root)]))
    except (OSError,RuntimeError): return False

def catalog(cwd):
    root=root_for(cwd)
    directory=root/".agents"/"skills"
    if not directory.is_dir() or not safe_path(directory,root): return {}
    out={}
    try:
        children=sorted(directory.iterdir())
    except OSError: return {}
    for child in children[:256]:
        f=child/"SKILL.md"
        if not NAME.fullmatch(child.name) or not safe_path(f,root) or not f.is_file(): continue
        try:
            if f.stat().st_size>MAX_BYTES: continue
            # Bounded metadata only; no skill body is added to the per-turn context.
            with f.open("r",encoding="utf-8-sig") as h:
                header=h.read(4096)
        except (OSError,UnicodeError): continue
        if not header.startswith("---"): continue
        parts=header.split("---",2)
        if len(parts)!=3: continue
        match=re.search(r"(?m)^name:\s*['\"]?([a-z0-9-]+)['\"]?\s*$",parts[1])
        if not match or match.group(1)!=child.name: continue
        roles=set()
        for pattern, ids in RULES:
            if re.search(pattern,child.name): roles.update(ids)
        if not roles: roles.add("principal-engineer")
        out[child.name]={"roles":sorted(roles),"path":f}
    return out

def read_skill(cwd,name):
    if not isinstance(name,str) or not NAME.fullmatch(name): raise ValueError("Invalid project skill ID")
    entry=catalog(cwd).get(name)
    if not entry: raise ValueError("Project skill not found")
    path=entry["path"]
    if not safe_path(path,root_for(cwd)) or path.stat().st_size>MAX_BYTES: raise ValueError("Unsafe or oversized project skill")
    with path.open("r",encoding="utf-8-sig") as h:
        data=h.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES: raise ValueError("Project skill too large")
    return data

def role_skills(entries,role,disabled=()):
    return sorted(name for name,e in entries.items() if role in e["roles"] and name not in disabled)
