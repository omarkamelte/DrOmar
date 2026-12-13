"""Native execution contracts: no custom lifecycle or presentation replacement."""
import json
import unittest

import test_adapter_contract as contracts


class NativeExecutionTests(unittest.TestCase):
    def setUp(self):
        self.fixture = contracts.ContractTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.configured()
        self.host = self.fixture.host

    def test_tester_gets_execution_and_evidence_contract_without_tool_override(self):
        self.fixture.turn('Review repository tests', turn_id='t')
        task = {'dromar_role': 'qa', 'goal': 'Review test coverage', 'context': 'Read-only review'}
        reply = self.host.hooks['pre_tool_call'](
            tool_name='delegate_task', args={'tasks': [task]}, session_id='s', turn_id='t')
        child = reply['args']['tasks'][0]
        for phrase in ('documented test commands', 'exit code', 'duration', 'environment',
                       'coverage', 'Do not install', 'native Hermes tools', 'static-only'):
            self.assertIn(phrase, child['context'])
        self.assertNotIn('toolsets', child)
        self.assertEqual(child['dromar_role'], 'qa')
        self.assertIsNone(self.host.hooks['pre_tool_call'](
            tool_name='terminal', args={'command': 'python -m unittest discover -s tests -v'},
            session_id='tester-child'))

    def test_principal_integrates_tester_evidence_without_duplicate_execution(self):
        context = self.fixture.turn('Review repository', turn_id='t')['context']
        self.assertIn('Tester', context)
        self.assertIn('do not rerun', context)
        self.assertNotIn('For multi-step missions use dromar_plan', context)

    def test_task_effort_and_native_specialist_label(self):
        route = self.host.backend.route_task(
            {'dromar_role': 'qa', 'dromar_complexity': 'complex', 'dromar_effort': 'medium'}, {})
        self.assertEqual(route['reasoning_effort'], 'medium')
        self.assertEqual(route['label'], 'Tester')
        with self.assertRaises(ValueError):
            self.host.backend.route_task({'dromar_role': 'qa', 'dromar_effort': 'invented'}, {})
        # CI has no user's Hermes/Codex model cache. Supply the exact
        # capability metadata that the real configuration path requires.
        (self.fixture.root / 'provider_models_cache.json').write_text(json.dumps({
            'openai-codex': {'models': [
                {'id': model, 'supported_reasoning_levels': ['low', 'medium', 'high']}
                for model in ('gpt-6.2-sol', 'gpt-6.3-astra')
            ]}
        }), encoding='utf-8')
        self.fixture.turn('Config DrOmar')
        saved = self.fixture.turn('setthink Tester high')
        self.assertIn('saved', saved['message'])
        self.fixture.turn('done')
        pinned = self.host.backend.route_task({'dromar_role': 'qa', 'dromar_effort': 'low'}, {})
        self.assertEqual(pinned['reasoning_effort'], 'high')

    def test_no_plugin_notices_during_native_execution_or_finalization(self):
        self.fixture.turn('Review repository', turn_id='t')
        h = self.host.hooks
        self.fixture.call('dromar_plan', {'steps': [
            {'role': 'qa', 'skills': [], 'goal': 'Review tests'}]})
        task = {'dromar_role': 'qa', 'goal': 'Review tests'}
        h['pre_tool_call'](tool_name='delegate_task', args={'tasks': [task]},
                           session_id='s', turn_id='t', tool_call_id='dispatch')
        h['pre_tool_call'](tool_name='read_file', args={'path': 'README.md'}, session_id='s', turn_id='t')
        h['post_tool_call'](tool_name='skill_view', args={'name': 'validation'},
                            result={'success': True}, status='ok', session_id='s', turn_id='t')
        h['subagent_start'](parent_session_id='s', parent_turn_id='t', child_session_id='child',
                            child_role='leaf', child_goal='Review tests')
        h['subagent_stop'](parent_session_id='s', parent_turn_id='t', child_session_id='child',
                           child_status='completed')
        h['post_llm_call'](session_id='s', turn_id='t')
        self.assertEqual(getattr(self.host, 'notices', []), [])
        self.assertEqual(self.host.calls, [])
        self.assertIn('usage', self.fixture.turn('usage')['message'].lower())
