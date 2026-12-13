"""Hermes contract doubles; this is not a live Hermes compatibility test."""
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

class Host:
    def __init__(self):
        self.hooks={}; self.tools={}; self.commands={}; self.calls=[]
        self.llm=types.SimpleNamespace(complete_structured=self.complete)
    def post_message(self,message):
        self.notices=getattr(self,"notices",[])+[message]
        return types.SimpleNamespace(ok=True)
    def register_hook(self,name,fn): self.hooks[name]=fn
    def register_command(self,name,fn,**kw): self.commands[name]=fn
    def register_tool(self,**kw): self.tools[kw["name"]]=kw["handler"]
    def register_delegation_provider(self,provider): self.backend=provider
    def register_skill(self,*args): pass
    def register_auxiliary_task(self,*args,**kwargs): pass
    def redact_text(self,text,**kw): return text
    def has_capability(self,name): return True
    def complete(self,**kw):
        self.calls.append(kw)
        if kw["purpose"].endswith("reviewer"):
            result={"approved":True,"reason":"Checked two independent cases"}
        else:
            result={"kind":"formula","id":"sum-pair","description":"Sum two numbers","tier":"standard","skills":[],"text":"","variables":["a","b"],"expression":"a+b","tests":[{"inputs":{"a":1,"b":2},"expected":3},{"inputs":{"a":0,"b":0},"expected":0}],"model":"auto","reasoning":"low"}
        return types.SimpleNamespace(provider=kw["provider"],parsed=result)

class ContractTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        root=Path(t.name); self.root=root; data=root/"plugin-data"/"engomar"
        class Provider:
            def settings(self,config): return config.get("backends",{}).get("engomar",{})
        class RouteError(ValueError): pass
        agent=types.ModuleType("agent"); agent.__path__=[]
        plugins=types.ModuleType("plugins"); plugins.__path__=[]
        d=types.ModuleType("agent.delegation_provider"); d.DelegationProvider=Provider; d.DelegationRouteError=RouteError
        p=types.ModuleType("plugins.plugin_storage"); p.plugin_data_dir=lambda _:data
        c=types.ModuleType("agent.runtime_cwd"); c.resolve_agent_cwd=lambda:root
        scope=patch.dict(sys.modules,{"agent":agent,"agent.delegation_provider":d,"agent.runtime_cwd":c,"plugins":plugins,"plugins.plugin_storage":p})
        scope.start(); self.addCleanup(scope.stop)
        name="engomar_contract_test"
        spec=importlib.util.spec_from_file_location(name,ROOT/"__init__.py",submodule_search_locations=[str(ROOT)])
        mod=importlib.util.module_from_spec(spec); sys.modules[name]=mod; spec.loader.exec_module(mod)
        self.host=Host(); mod.register(self.host)
    def turn(self,message,sid="s",**kw):
        return self.host.hooks["pre_llm_call"](session_id=sid,platform="cli",user_message=message,**kw)
    def call(self,name,args,sid="s"):
        return json.loads(self.host.tools[name](args,session_id=sid))
    def configured(self):
        self.turn("Config EngOmar")
        self.turn("confirm models openai-codex gpt-6.2-sol gpt-6.3-astra")
        self.turn("done"); self.turn("Ask EngOmar")
    def test_lifecycle(self):
        self.configured()
        self.assertEqual(self.turn("Ask EngOmar")["action"],"block")
        self.assertIn("Principal Engineer",self.turn("Implement a fix")["context"])
        self.assertIsNone(self.turn("ordinary request","other"))
        self.assertEqual(self.turn("ordinary",provider="anthropic")["action"],"block")
        self.assertEqual(self.turn("Close EngOmar")["action"],"block")
        self.assertIsNone(self.turn("ordinary request"))
    def test_config_and_delegation(self):
        self.configured()
        route=self.host.backend.route_task({"engomar_role":"backend","engomar_complexity":"standard"},{})
        self.assertEqual(route["model"],"gpt-6.2-sol"); self.assertEqual(route["reasoning_effort"],"low")
        self.assertEqual(route["provider"],"openai-codex")
        self.turn("Config EngOmar"); self.turn("disable agent backend"); self.turn("done")
        result=self.host.hooks["pre_tool_call"](tool_name="delegate_task",args={"tasks":[{"engomar_role":"backend"}]},session_id="s")
        self.assertEqual(result["action"],"block")
        self.assertEqual(self.host.hooks["pre_tool_call"](tool_name="delegate_task",args={"tasks":[{}]},session_id="s")["action"],"block")
    def test_bundled_skills_in_child_context(self):
        self.configured()
        ctx=self.turn("Design architecture")["context"]
        self.assertNotIn("architecture-governance",ctx)
        items=self.call("engomar_catalog",{"section":"skills","role":"architect"})["items"]
        self.assertIn("architecture-governance",[i["id"] for i in items])
        self.assertTrue(all("text" not in i and "body" not in i for i in items))
        hook=self.host.hooks["pre_tool_call"]
        task={"engomar_role":"architect","goal":"review","context":"base"}
        reply=hook(tool_name="delegate_task",args={"tasks":[task]},session_id="s")
        self.assertNotIn("architecture-governance",reply["args"]["tasks"][0]["context"])
        task["engomar_skills"]=["architecture-governance"]
        reply=hook(tool_name="delegate_task",args={"tasks":[task]},session_id="s")
        self.assertEqual(reply["action"],"modify")
        self.assertIn("architecture-governance",reply["args"]["tasks"][0]["context"])
        self.assertNotIn("solution-architect",reply["args"]["tasks"][0]["context"])
        self.turn("Config EngOmar"); self.turn("disable skill architecture-governance"); self.turn("done")
        self.assertEqual(hook(tool_name="delegate_task",args={"tasks":[task]},session_id="s")["action"],"block")
    def test_project_skills_child_context_and_no_raw_model_access(self):
        path=self.root/".agents"/"skills"/"solution-architect"
        path.mkdir(parents=True)
        (path/"SKILL.md").write_text("---\nname: solution-architect\n---\nPRIVATE BODY",encoding="utf-8")
        self.configured()
        context=self.turn("Design architecture")["context"]
        self.assertNotIn("project:solution-architect",context)
        self.assertNotIn("PRIVATE BODY",context)
        items=self.call("engomar_catalog",{"section":"skills","role":"architect"})["items"]
        self.assertIn("project:solution-architect",[i["id"] for i in items])
        task={"engomar_role":"architect","engomar_skills":["project:solution-architect"],"goal":"review","context":"base"}
        reply=self.host.hooks["pre_tool_call"](tool_name="delegate_task",args={"tasks":[task]},session_id="s")
        self.assertEqual(reply["action"],"modify")
        self.assertIn("project:solution-architect",reply["args"]["tasks"][0]["context"])
        self.assertIn("error",self.call("engomar_skill",{"id":"project:solution-architect"}))
        self.turn("Config EngOmar"); self.turn("disable skill project:solution-architect"); self.turn("done")
        self.assertEqual(self.host.hooks["pre_tool_call"](tool_name="delegate_task",args={"tasks":[task]},session_id="s")["action"],"block")
    def test_config_dashboard_no_model_calls(self):
        self.configured()
        r=self.turn("Config EngOmat",model="gpt-6.3-astra",reasoning_effort="low")
        self.assertEqual(r["action"],"block")
        for word in ("ENGOMAR | CONFIG","WebSearcher","ToolOperator","show skills","show scripts","show models","gpt-6.3-astra"):
            self.assertIn(word,r["message"])
        self.assertEqual(self.host.calls,[])
        self.turn("disable script independent-events")
        self.turn("done")
        self.assertIn("error",self.call("engomar_calculate",{"id":"independent-events","inputs":{"p":.5,"q":.4}}))
        self.assertNotIn("independent-events",[i["id"] for i in self.call("engomar_catalog",{"section":"scripts"})["items"]])
    def test_easy_config_and_guarded_ai_fallback(self):
        self.configured()
        self.assertIn("Did you mean",self.turn("confin engomar")["message"])
        self.turn("Config EngOmar")
        self.assertIn("saved",self.turn("setmodel agnt03 model 01")["message"])
        self.assertIn("saved",self.turn("change Reader model to sol")["message"])
        self.assertIn("CONFIG MODE",self.turn("ask switch Reader to the Astra model",model="gpt-6.3-astra")["context"])
        result=self.call("engomar_configure",{"command":"setmodel Reader astra"})
        self.assertIn("saved",result["result"])
        self.assertIn("error",self.call("engomar_configure",{"command":"disable Reader"}))
        hook=self.host.hooks["pre_tool_call"]
        self.assertEqual(hook(tool_name="terminal",args={},session_id="s")["action"],"block")
        self.turn("done")
    def test_mission_notice(self):
        self.configured()
        result=self.call("engomar_plan",{"steps":[{"role":"architect","skills":["solution-architect"],"goal":"Review design"}]})
        self.assertTrue(result["notice_posted"])
        self.assertIn("Architect",result["plan"])
        self.assertIn("solution-architect",result["plan"])
        self.assertIn("Review design",self.host.notices[-1])
    def test_plan_read_only(self):
        self.configured()
        self.turn("Config EngOmar"); self.turn("propose add sum formula"); self.turn("done")
        reply=self.turn("Evolve-Plan EngOmar")
        self.assertEqual(reply["action"],"block")
        self.assertIn("add sum formula",reply["message"])
        self.assertIn("PENDING",reply["message"])
        self.assertEqual(self.host.calls,[])
        self.assertIn("error",self.call("engomar_evolve",{}))
    def test_evolution_authorization_and_reuse(self):
        self.configured()
        self.turn("Config EngOmar"); self.turn("propose add a sum formula"); self.turn("done")
        self.assertIn("error",self.call("engomar_evolve",{}))
        self.assertIn("engomar_evolve",self.turn("Evolve EngOmar")["context"])
        result=self.call("engomar_evolve",{})
        self.assertEqual(result["results"][0]["state"],"applied")
        self.assertEqual(len(self.host.calls),2)
        self.assertEqual(self.call("engomar_calculate",{"id":"sum-pair","inputs":{"a":3,"b":4}})["result"],7)
        self.assertIn("error",self.call("engomar_evolve",{}))
        self.turn("Close EngOmar")
        self.assertIn("error",self.call("engomar_calculate",{"id":"sum-pair","inputs":{"a":3,"b":4}}))
