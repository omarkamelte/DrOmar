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
        return types.SimpleNamespace(provider=kw["provider"],model=kw["model"],parsed=result,usage={"input_tokens":550,"output_tokens":120,"total_tokens":670})

class ContractTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        root=Path(t.name); self.root=root; data=root/"plugin-data"/"dromar"
        class Provider:
            def settings(self,config): return config.get("backends",{}).get("dromar",{})
        class RouteError(ValueError): pass
        agent=types.ModuleType("agent"); agent.__path__=[]
        plugins=types.ModuleType("plugins"); plugins.__path__=[]
        d=types.ModuleType("agent.delegation_provider"); d.DelegationProvider=Provider; d.DelegationRouteError=RouteError
        p=types.ModuleType("plugins.plugin_storage"); p.plugin_data_dir=lambda _:data
        c=types.ModuleType("agent.runtime_cwd"); c.resolve_agent_cwd=lambda:root
        scope=patch.dict(sys.modules,{"agent":agent,"agent.delegation_provider":d,"agent.runtime_cwd":c,"plugins":plugins,"plugins.plugin_storage":p})
        scope.start(); self.addCleanup(scope.stop)
        name="dromar_contract_test"
        spec=importlib.util.spec_from_file_location(name,ROOT/"__init__.py",submodule_search_locations=[str(ROOT)])
        mod=importlib.util.module_from_spec(spec); sys.modules[name]=mod; spec.loader.exec_module(mod)
        self.host=Host(); mod.register(self.host)
    def turn(self,message,sid="s",**kw):
        return self.host.hooks["pre_llm_call"](session_id=sid,platform="cli",user_message=message,**kw)
    def call(self,name,args,sid="s"):
        return json.loads(self.host.tools[name](args,session_id=sid))
    def configured(self):
        self.turn("Config DrOmar")
        self.turn("confirm models openai-codex gpt-6.2-sol gpt-6.3-astra")
        self.turn("done"); self.turn("Ask DrOmar")
    def test_lifecycle(self):
        self.configured()
        self.assertEqual(self.turn("Ask DrOmar")["action"],"block")
        self.assertIn("Principal Engineer",self.turn("Implement a fix")["context"])
        self.assertIsNone(self.turn("ordinary request","other"))
        self.assertEqual(self.turn("ordinary",provider="anthropic")["action"],"block")
        self.assertEqual(self.turn("Close DrOmar")["action"],"block")
        self.assertIsNone(self.turn("ordinary request"))
    def test_config_and_delegation(self):
        self.configured()
        route=self.host.backend.route_task({"dromar_role":"backend","dromar_complexity":"standard"},{})
        self.assertEqual(route["model"],"gpt-6.2-sol"); self.assertEqual(route["reasoning_effort"],"low")
        self.assertEqual(route["provider"],"openai-codex")
        self.turn("Config DrOmar"); self.turn("disable agent backend"); self.turn("done")
        result=self.host.hooks["pre_tool_call"](tool_name="delegate_task",args={"tasks":[{"dromar_role":"backend"}]},session_id="s")
        self.assertEqual(result["action"],"block")
        self.assertEqual(self.host.hooks["pre_tool_call"](tool_name="delegate_task",args={"tasks":[{}]},session_id="s")["action"],"block")
    def test_bundled_skills_in_child_context(self):
        self.configured()
        ctx=self.turn("Design architecture")["context"]
        self.assertNotIn("architecture-governance",ctx)
        items=self.call("dromar_catalog",{"section":"skills","role":"architect"})["items"]
        self.assertIn("architecture-governance",[i["id"] for i in items])
        self.assertTrue(all("text" not in i and "body" not in i for i in items))
        hook=self.host.hooks["pre_tool_call"]
        task={"dromar_role":"architect","goal":"review","context":"base"}
        reply=hook(tool_name="delegate_task",args={"tasks":[task]},session_id="s")
        self.assertNotIn("architecture-governance",reply["args"]["tasks"][0]["context"])
        task["dromar_skills"]=["architecture-governance"]
        reply=hook(tool_name="delegate_task",args={"tasks":[task]},session_id="s")
        self.assertEqual(reply["action"],"modify")
        self.assertIn("architecture-governance",reply["args"]["tasks"][0]["context"])
        self.assertNotIn("solution-architect",reply["args"]["tasks"][0]["context"])
        self.turn("Config DrOmar"); self.turn("disable skill architecture-governance"); self.turn("done")
        self.assertEqual(hook(tool_name="delegate_task",args={"tasks":[task]},session_id="s")["action"],"block")
    def test_project_skills_child_context_and_no_raw_model_access(self):
        path=self.root/".agents"/"skills"/"solution-architect"
        path.mkdir(parents=True)
        (path/"SKILL.md").write_text("---\nname: solution-architect\n---\nPRIVATE BODY",encoding="utf-8")
        self.configured()
        context=self.turn("Design architecture")["context"]
        self.assertNotIn("project:solution-architect",context)
        self.assertNotIn("PRIVATE BODY",context)
        items=self.call("dromar_catalog",{"section":"skills","role":"architect"})["items"]
        self.assertIn("project:solution-architect",[i["id"] for i in items])
        task={"dromar_role":"architect","dromar_skills":["project:solution-architect"],"goal":"review","context":"base"}
        reply=self.host.hooks["pre_tool_call"](tool_name="delegate_task",args={"tasks":[task]},session_id="s")
        self.assertEqual(reply["action"],"modify")
        self.assertIn("project:solution-architect",reply["args"]["tasks"][0]["context"])
        self.assertIn("error",self.call("dromar_skill",{"id":"project:solution-architect"}))
        self.turn("Config DrOmar"); self.turn("disable skill project:solution-architect"); self.turn("done")
        self.assertEqual(self.host.hooks["pre_tool_call"](tool_name="delegate_task",args={"tasks":[task]},session_id="s")["action"],"block")
    def test_config_dashboard_no_model_calls(self):
        self.configured()
        r=self.turn("Config EngOmat",model="gpt-6.3-astra",reasoning_effort="low")
        self.assertEqual(r["action"],"block")
        for word in ("DROMAR | CONFIG","WebSearcher","ToolOperator","show skills","show scripts","show models","gpt-6.3-astra"):
            self.assertIn(word,r["message"])
        self.assertEqual(self.host.calls,[])
        self.turn("disable script independent-events")
        self.turn("done")
        self.assertIn("error",self.call("dromar_calculate",{"id":"independent-events","inputs":{"p":.5,"q":.4}}))
        self.assertNotIn("independent-events",[i["id"] for i in self.call("dromar_catalog",{"section":"scripts"})["items"]])
    def test_easy_config_and_guarded_ai_fallback(self):
        self.configured()
        self.assertIn("Did you mean",self.turn("confin dromar")["message"])
        self.turn("Config DrOmar")
        self.assertIn("saved",self.turn("setmodel agnt03 model 01")["message"])
        self.assertIn("saved",self.turn("change Reader model to sol")["message"])
        self.assertIn("CONFIG MODE",self.turn("ask switch Reader to the Astra model",model="gpt-6.3-astra")["context"])
        result=self.call("dromar_configure",{"command":"setmodel Reader astra"})
        self.assertIn("saved",result["result"])
        self.assertIn("error",self.call("dromar_configure",{"command":"disable Reader"}))
        hook=self.host.hooks["pre_tool_call"]
        self.assertEqual(hook(tool_name="terminal",args={},session_id="s")["action"],"block")
        self.turn("done")
    def test_mission_notice(self):
        self.configured()
        result=self.call("dromar_plan",{"steps":[{"role":"architect","skills":["solution-architect"],"goal":"Review design"}]})
        self.assertTrue(result["notice_posted"])
        self.assertNotIn("plan",result)
        self.assertNotIn("fallback",result)
        self.assertIn("Architect",self.host.notices[-1])
        self.assertIn("solution-architect",self.host.notices[-1])
        self.assertIn("Review design",self.host.notices[-1])
    def test_one_plan_then_real_async_summary(self):
        self.configured()
        h=self.host.hooks
        self.turn("Read README",turn_id="t1",model="gpt-6.3-astra")
        plan={"steps":[{"role":"reader","skills":[],"goal":"Read README in three lines"}]}
        self.assertTrue(self.call("dromar_plan",plan)["notice_posted"])
        self.assertTrue(self.call("dromar_plan",plan)["unchanged"])
        task={"dromar_role":"reader","goal":"Read README in exactly three lines","context":"base"}
        h["pre_tool_call"](tool_name="delegate_task",args={"tasks":[task]},session_id="s",turn_id="t1",tool_call_id="call1")
        self.assertEqual(len(self.host.notices),1)
        h["post_tool_call"](tool_name="delegate_task",args={"tasks":[task]},result=json.dumps({"status":"dispatched","delegation_id":"deleg_1"}),status="ok",session_id="s",turn_id="t1",tool_call_id="call1")
        h["post_api_request"](session_id="s",turn_id="t1",api_request_id="p1",model="gpt-6.3-astra",usage={"input_tokens":100,"output_tokens":20})
        h["subagent_start"](parent_session_id="s",parent_turn_id="t1",child_session_id="child1",child_role="leaf",child_goal=task["goal"])
        h["post_api_request"](session_id="child1",turn_id="ct",api_request_id="c1",model="gpt-6.2-sol",usage={"input_tokens":200,"output_tokens":30})
        h["post_api_request"](session_id="child1",turn_id="ct",api_request_id="c1",model="gpt-6.2-sol",usage={"input_tokens":200,"output_tokens":30})
        h["post_llm_call"](session_id="s",turn_id="t1")
        self.assertEqual(len(self.host.notices),1)
        self.turn("Unrelated question",turn_id="t2",model="gpt-6.3-astra")
        h["post_api_request"](session_id="s",turn_id="t2",api_request_id="p2",model="gpt-6.3-astra",usage={"total_tokens":900})
        h["post_llm_call"](session_id="s",turn_id="t2")
        self.assertIn("900 tokens",self.host.notices[-1])
        h["subagent_stop"](parent_session_id="s",parent_turn_id="t1",child_session_id="child1",child_status="completed")
        self.turn("Native completion",turn_id="t3",turn_origin="delegation_result",parent_turn_id="t1",delegation_id="deleg_1",model="gpt-6.3-astra")
        h["post_api_request"](session_id="s",turn_id="t3",api_request_id="p3",model="gpt-6.3-astra",usage={"total_tokens":60})
        h["post_llm_call"](session_id="s",turn_id="t3")
        summary=self.host.notices[-1]
        self.assertIn("Execution Summary",summary)
        self.assertIn("DrOmar | gpt-6.3-astra | 180 tokens",summary)
        self.assertIn("Reader | gpt-6.2-sol | 230 tokens",summary)
        self.assertIn("Total observed: 410 tokens",summary)
        self.assertNotIn("900",summary)
        self.assertEqual(len(self.host.notices),3)
        h["post_llm_call"](session_id="s",turn_id="t3")
        self.assertEqual(len(self.host.notices),3)
        self.assertEqual(self.host.calls,[])
    def test_real_change_only_and_missing_metrics(self):
        self.configured()
        self.turn("Review",turn_id="t",model="gpt-6.3-astra")
        self.call("dromar_plan",{"steps":[{"role":"reader","skills":[],"goal":"Read"}]})
        self.call("dromar_plan",{"steps":[{"role":"reader","skills":[],"goal":"Read again in other words"}]})
        self.assertEqual(len(self.host.notices),1)
        self.call("dromar_plan",{"steps":[{"role":"reader","skills":[],"goal":"Read"},{"role":"reviewer","skills":["architecture-reviewer"],"goal":"Verify"}]})
        self.assertEqual(len(self.host.notices),2)
        self.assertIn("Plan Update",self.host.notices[-1])
        self.assertIn("Reviewer",self.host.notices[-1])
        self.assertNotIn("Reader",self.host.notices[-1])
        h=self.host.hooks
        h["post_tool_call"](tool_name="skill_view",args={"name":"github"},result=json.dumps({"content":"skill"}),status="ok",session_id="s",turn_id="t")
        h["post_tool_call"](tool_name="skill_view",args={"name":"github"},result=json.dumps({"content":"skill"}),status="ok",session_id="s",turn_id="t")
        self.assertEqual(len(self.host.notices),3)
        self.assertIn("+ Skill: github",self.host.notices[-1])
        h["post_llm_call"](session_id="s",turn_id="t")
        self.assertIn("Total observed: not reported",self.host.notices[-1])
        self.assertIn("partial / missing data",self.host.notices[-1])
    def test_plan_read_only(self):
        self.configured()
        self.turn("Config DrOmar"); self.turn("propose add sum formula"); self.turn("done")
        reply=self.turn("Evolve-Plan DrOmar")
        self.assertEqual(reply["action"],"block")
        self.assertIn("add sum formula",reply["message"])
        self.assertIn("PENDING",reply["message"])
        self.assertEqual(self.host.calls,[])
        self.assertIn("error",self.call("dromar_evolve",{}))
    def test_evolution_authorization_and_reuse(self):
        self.configured()
        self.turn("Config DrOmar"); self.turn("propose add a sum formula"); self.turn("done")
        self.assertIn("error",self.call("dromar_evolve",{}))
        self.assertEqual(self.turn("Evolve DrOmar")["action"],"block")
        self.assertEqual(self.host.calls,[])
        command=self.host.commands["dromar"]
        no=command("evolve P01 budget 5000",session_id="s",platform="cli")
        self.assertIn("No calls made",no)
        self.assertEqual(self.host.calls,[])
        result=command("evolve P01 budget 5000 allow-soft",session_id="s",platform="cli")
        self.assertIn("DRAFT",result)
        self.assertEqual(len(self.host.calls),2)
        self.assertIn("1,340",result)
        self.assertIn("error",self.call("dromar_calculate",{"id":"sum-pair","inputs":{"a":3,"b":4}}))
        self.assertIn("published locally",self.turn("Approve DrOmar P01")["message"])
        self.assertEqual(self.call("dromar_calculate",{"id":"sum-pair","inputs":{"a":3,"b":4}})["result"],7)
        self.assertIn("error",self.call("dromar_evolve",{}))
        self.turn("Close DrOmar")
        self.assertIn("error",self.call("dromar_calculate",{"id":"sum-pair","inputs":{"a":3,"b":4}}))
    def test_passive_failure_proposal_no_model_calls(self):
        self.configured();h=self.host.hooks
        for i in range(3):
            turn="failed"+str(i)
            context=self.turn("Check project",turn_id=turn,model="gpt-6.3-astra")["context"]
            self.assertNotIn("may record at most one",context)
            self.assertIn("error",self.call("dromar_propose",{"proposal":"unrequested"}))
            h["post_tool_call"](tool_name="terminal",session_id="s",turn_id=turn,tool_call_id=turn,status="error")
            h["post_llm_call"](session_id="s",turn_id=turn)
        self.assertIn("1 improvement opportunities",self.host.notices[-1])
        self.assertIn("Evidence: 3 observations",self.turn("Evolve-Plan DrOmar")["message"])
        self.assertEqual(self.host.calls,[])
        self.turn("Reject DrOmar P01")
        self.turn("Check again",turn_id="again",model="gpt-6.3-astra")
        h["post_tool_call"](tool_name="terminal",session_id="s",turn_id="again",tool_call_id="again",status="error")
        h["post_llm_call"](session_id="s",turn_id="again")
        self.assertNotIn("improvement opportunities",self.host.notices[-1])
    def test_assisted_opt_in_and_off(self):
        self.configured();self.turn("Config DrOmar")
        self.turn("set evolution mode assisted");self.turn("done")
        self.assertIn("may record at most one",self.turn("Task",turn_id="a",model="gpt-6.3-astra")["context"])
        self.assertTrue(self.call("dromar_propose",{"proposal":"Reusable arithmetic skill"})["new"])
        self.assertIn("error",self.call("dromar_propose",{"proposal":"Second suggestion"}))
        self.host.hooks["post_llm_call"](session_id="s",turn_id="a")
        self.assertIn("1 improvement opportunities",self.host.notices[-1])
        self.turn("Config DrOmar");self.turn("set evolution mode off");self.turn("done")
        self.turn("Task",turn_id="b",model="gpt-6.3-astra")
        self.assertIn("error",self.call("dromar_propose",{"proposal":"No"}))
        self.assertEqual(self.host.calls,[])

    def test_performance_commands_persist_no_extra_calls(self):
        self.configured()
        h=self.host.hooks
        self.turn("Read",turn_id="perf1",model="gpt-6.3-astra")
        h["post_api_request"](session_id="s",turn_id="perf1",api_request_id="req",provider="openai-codex",model="gpt-6.3-astra",usage={"input_tokens":100,"output_tokens":20,"cached_tokens":50})
        h["post_llm_call"](session_id="s",turn_id="perf1")
        self.assertIn("Mission #",self.host.notices[-1])
        self.assertIn("Vote saved",self.turn("good -DrOmar")["message"])
        self.assertIn("120 tokens",self.turn("usage all")["message"])
        self.assertIn("history preserved",self.turn("rename -Reader Ali")["message"])
        self.assertIn("Ali (Reader)",self.turn("agent perf -Ali")["message"])
        self.assertIn("saved",self.turn("suggest -Ali check sources")["message"])
        self.assertIn("check sources",self.turn("suggestions -Ali")["message"])
        self.turn("Config DrOmar")
        self.assertIn("saved",self.turn("setmodel Ali sol")["message"])
        self.turn("done")
        self.assertEqual(self.host.calls,[])

    def test_marked_commands_and_late_api_hook(self):
        self.configured();h=self.host.hooks
        self.turn("Good morning, please read README",turn_id="late",model="gpt-6.3-astra")
        h["post_api_request"](session_id="s",turn_id="late",api_request_id="late-api",model="gpt-6.3-astra",usage={"input_tokens":70})
        h["post_llm_call"](session_id="s",turn_id="late")
        self.assertIn("70 tokens",self.turn("usage")["message"])
        h["post_api_request"](session_id="s",turn_id="late",api_request_id="late-api",model="gpt-6.3-astra",usage={"output_tokens":5})
        self.assertIn("75 tokens",self.turn("usage")["message"])
        self.assertIn("Vote saved",self.turn("good -DrOmar")["message"])
        self.assertEqual(self.host.calls,[])

    def test_info_toggle_no_notices_no_lost_usage(self):
        self.configured();h=self.host.hooks
        self.assertIn("OFF",self.turn("InfoOff")["message"])
        self.assertIn("OFF",self.turn("info")["message"])
        self.assertIn("Information display is OFF",self.turn("Read README",turn_id="quiet",model="gpt-6.2-sol")["context"])
        result=self.call("dromar_plan",{"steps":[{"role":"principal-engineer","goal":"Read README"}]})
        self.assertTrue(result["notice_posted"])
        h["post_api_request"](session_id="s",turn_id="quiet",api_request_id="q",model="gpt-6.2-sol",usage={"input_tokens":20,"output_tokens":5})
        h["post_llm_call"](session_id="s",turn_id="quiet")
        self.assertEqual(getattr(self.host,"notices",[]),[])
        self.assertIn("25 tokens",self.turn("usage")["message"])
        self.assertIn("Vote saved",self.turn("good -DrOmar")["message"])
        self.assertIn("ON",self.turn("InfoOn")["message"])
        self.turn("Read README again",turn_id="visible",model="gpt-6.2-sol")
        self.call("dromar_plan",{"steps":[{"role":"principal-engineer","goal":"Read README"}]})
        h["post_api_request"](session_id="s",turn_id="visible",api_request_id="v",model="gpt-6.2-sol",usage={"total_tokens":10})
        h["post_llm_call"](session_id="s",turn_id="visible")
        self.assertEqual(len(self.host.notices),2)
        self.assertIn("Mission Plan",self.host.notices[0])
        self.assertIn("Execution Summary",self.host.notices[1])
        self.assertIn("35 tokens",self.turn("usage all")["message"])
        self.assertEqual(self.host.calls,[])
