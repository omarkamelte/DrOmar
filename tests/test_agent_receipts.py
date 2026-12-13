import unittest
from unittest.mock import patch

from core.mission import Mission
from core.ui.reports import execution


class AgentReceipts(unittest.TestCase):
    def test_live_agent_metrics_are_deduplicated_and_observed(self):
        m = Mission('parent', 'turn', 'requested-model', 'high')
        with patch('core.mission.monotonic', return_value=10):
            m.child_start('child', 'work', 'reader')
        m.children['child']['name'] = 'Reader'
        m.record('child', 'one', 'actual', {'prompt_tokens': 100, 'completion_tokens': 20,
                 'prompt_tokens_details': {'cached_tokens': 40}}, effort='low')
        m.record('child', 'one', 'duplicate', None)
        m.record('child', 'two', None, None)
        with patch('core.mission.monotonic', return_value=13.5):
            m.child_stop('child', 'completed')
        text = m.summary()
        line = next(line for line in text.splitlines() if line.startswith('Reader:'))
        for expected in ('actual (effort low)', 'not reported (effort not reported)',
                         'Model calls: 2', 'Total input: 100', 'Cached input: 40',
                         'Uncached input: 60', 'Output: 20', 'Total: 120 tokens',
                         'Duration: 3.50s', '1/2 calls measured'):
            self.assertIn(expected, line)
        self.assertNotIn('requested-model', text)
        self.assertNotIn('duplicate', text)

    def test_persisted_agent_metrics_use_task_duration_not_api_duration(self):
        import test_performance
        from core.performance.metrics import usage_report, agent_report
        fixture = test_performance.PerformanceTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        m = fixture.mission()
        with fixture.s.db() as db:
            db.execute("UPDATE eo_task_runs SET started=10,finished=17 WHERE mission=? AND agent='reader'", (m.ledger_id,))
            db.execute("UPDATE eo_api_usage SET model=NULL,effort=NULL WHERE mission=? AND task IN (SELECT task FROM eo_task_runs WHERE mission=? AND agent='reader')", (m.ledger_id,m.ledger_id))
        for text in (usage_report(fixture.s, 'p', m.ledger_id), agent_report(fixture.s, 'p')):
            line = next(line for line in text.splitlines() if line.startswith('Reader:'))
            for expected in ('Model calls: 1', 'Total input: 100', 'Cached input: 10',
                             'Uncached input: 90', 'Output: 20', 'Total: 120 tokens',
                             'Duration: 7.00s', 'not reported (effort not reported)'):
                self.assertIn(expected, line)
            self.assertNotIn('gpt-6.1-terra', line)

    def test_legacy_participant_tuple_still_renders(self):
        text = execution('Usage', [], [('Reader', [('actual', None)], None)], None)
        self.assertIn('Reader: actual (effort not reported)', text)
