import unittest
from core.mission import Mission, Missions

def step(role="reader",name="Reader",goal="Read",skills=None):
    return {"role":role,"name":name,"model":"gpt-6.1-terra","effort":"low","skills":skills or [],"scripts":[],"goal":goal}

class MissionTests(unittest.TestCase):
    def test_missing_child_receipt_is_not_a_zero_or_infinite_wait(self):
        ms=Missions();m=ms.begin("p","t","gpt-6.3-astra")
        m.dispatch([step()],"call")
        m.record("p","r","gpt-6.3-astra",{"input_tokens":100})
        summary=ms.finish("p","t")
        self.assertIn("without linked child receipt",summary)
        self.assertIn("100 tokens (partial)",summary)
        self.assertIn("Total observed: 100 tokens",summary)
    def test_duplicate_goal_and_real_second_execution(self):
        m=Mission("p","t","gpt-6.3-astra")
        self.assertIn("Mission Plan",m.preview([step()]))
        self.assertIsNone(m.preview([step(goal="Read precisely")]))
        self.assertIsNone(m.dispatch([step(goal="Read exactly")],"a"))
        self.assertIn("Plan Update",m.dispatch([step(goal="Second task")],"b"))
    def test_ambiguous_child_never_guessed(self):
        m=Mission("p","t","gpt-6.3-astra")
        m.dispatch([step(),step("reviewer","Reviewer")],"a")
        m.child_start("c","Read","leaf")
        self.assertEqual(m.children["c"]["name"],"Unattributed subagent")
        m.record("c","r","gpt-6.1-terra",{"total_tokens":25})
        self.assertIn("Unattributed subagent",m.summary())
    def test_rejected_dispatch_not_counted_as_executed(self):
        ms=Missions();m=ms.begin("p","t","gpt-6.3-astra")
        m.dispatch([step()],"a");m.receipt("a",{"error":"blocked"},"blocked")
        summary=ms.finish("p","t")
        self.assertNotIn("Reader |",summary)
        self.assertNotIn("without linked child",summary)
    def test_async_missions_are_not_merged_without_correlation(self):
        ms=Missions()
        a=ms.begin("p","a","gpt-6.3-astra")
        a.dispatch([step()],"ca");a.receipt("ca",{"status":"dispatched","delegation_id":"da"},"ok")
        b=ms.begin("p","b","gpt-6.3-astra")
        b.dispatch([step()],"cb");b.receipt("cb",{"status":"dispatched","delegation_id":"db"},"ok")
        c=ms.begin("p","c","gpt-6.3-astra",continuation=True)
        self.assertIsNot(c,a);self.assertIsNot(c,b);self.assertTrue(c.uncorrelated)
        self.assertIs(ms.begin("p","d","gpt-6.3-astra",continuation=True,delegation_id="db"),b)
