"""Metadata and selection only. Skill bodies and scripts have independent lifecycles."""
import json
from pathlib import Path
from .project_skills import catalog, role_skills
from .evolution import Evolution
from .formula import BUILTIN

ROOT=Path(__file__).resolve().parents[1]

class Capabilities:
    def __init__(self,store,cwd=None,project=None):
        self.store=store
        self.agents=store.agents()
        self.official_disabled=store.disabled_skills()
        self.project_entries=catalog(cwd) if cwd is not None else {}
        self.project_disabled=store.disabled_project_skills(project) if project else set()
    def for_role(self,role):
        agent=self.agents.get(role)
        if not agent or not agent["enabled"]:
            return []
        valid=set(self.store.skill_ids())
        return [x for x in agent["skills"] if x in valid and x not in self.official_disabled]+["project:"+x for x in role_skills(self.project_entries,role,self.project_disabled)]
    def skills(self):
        rows=[]
        official={p.name for p in (ROOT/"skills").iterdir() if p.is_dir() and (p/"SKILL.md").is_file()}
        for sid in self.store.skill_ids():
            rows.append({"id":sid,"source":"bundled" if sid in official else "learned","enabled":sid not in self.official_disabled,"roles":[a["id"] for a in self.agents.values() if sid in a["skills"]]})
        for sid,entry in self.project_entries.items():
            rows.append({"id":"project:"+sid,"source":"project (trust required)","enabled":sid not in self.project_disabled,"roles":entry["roles"]})
        return rows
    def scripts(self):
        rows=[{"id":sid,"source":"bundled" if sid in BUILTIN else "learned","kind":"formula","description":v["description"],"access":"engomar_calculate","enabled":sid not in self.store.disabled_scripts(),"variables":v["variables"]} for sid,v in Evolution(self.store).scripts().items()]
        for entry in json.loads((ROOT/"registry"/"scripts.json").read_text(encoding="utf-8")):
            rows.append({**entry,"source":"bundled","enabled":True,"access":"manual only"})
        return sorted(rows,key=lambda x:x["id"])
    def query(self,section,role=None):
        if section=="skills":
            if role is not None and role not in self.agents: raise ValueError("Unknown role")
            rows=[x for x in self.skills() if x["enabled"]]
            if role is not None:
                allowed=set(self.for_role(role));rows=[x for x in rows if x["id"] in allowed]
            return rows
        if section=="scripts":
            return [x for x in self.scripts() if x["kind"]=="formula" and x["enabled"]]
        if section=="agents":
            return [{"id":a["id"],"name":a.get("name",a["id"]),"description":a["description"],"tier":a["tier"]} for a in self.agents.values() if a["enabled"]]
        raise ValueError("Unknown catalog section")
