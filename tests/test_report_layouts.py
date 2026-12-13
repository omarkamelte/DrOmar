import unittest

import test_performance


class ReportLayouts(unittest.TestCase):
    def setUp(self):
        self.fixture = test_performance.PerformanceTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.mission = self.fixture.mission()
        self.cmd = self.fixture.cmd

    def test_default_reports_and_details(self):
        self.cmd('good Reader')
        mission = self.cmd('usage')
        history = self.cmd('agent perf')
        self.assertIn('Mission usage', mission)
        self.assertIn('Total input: 150 (83.3%)', mission)
        self.assertIn('Cached input: 10 (observed 5.6%)', mission)
        self.assertIn('Uncached input: 90 (observed 50.0%)', mission)
        self.assertIn('effort low', mission)
        self.assertEqual(mission.count('Usage coverage:'), 1)
        self.assertNotIn('Task references', mission)
        self.assertIn('Task references', self.cmd(f'usage #{self.mission.ledger_id} calls'))
        self.assertIn('Historical agent performance', history)
        self.assertIn('Satisfaction: 100.0% | Feedback: 1/1', history)
        self.assertNotIn('Architect', history)
        self.assertNotIn('research', self.cmd('skill perf'))
        self.assertIn('research', self.cmd('skill perf details'))
        self.assertIn('Observed contributions', self.cmd('agent perf Reader details'))
        for output in (mission, history, self.cmd('usage all')):
            self.assertNotIn('🔹', output)
            print(output)

    def test_unlinked_agent_does_not_count_as_participation(self):
        from core.mission import Mission
        m = Mission('session', 'missing-child', 'requested')
        m.project = 'p'
        self.fixture.l.begin(m)
        m.expected.append({'step': {'role': 'architect'}, 'child': None, 'rejected': False})
        self.fixture.l.finish(m, 'partial')
        result = self.cmd(f'usage #{m.ledger_id}')
        self.assertNotIn('Architect', result)
        self.assertIn('Total: not reported', result)
        self.assertIn('Run state: partial', result)
        self.assertNotIn('requested', result)
        self.assertNotIn('Architect', self.cmd('agent perf'))
