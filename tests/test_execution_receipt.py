import unittest

from core.mission import Missions


class ExecutionReceiptTests(unittest.TestCase):
    def test_openai_details_are_subsets_and_summary_is_once(self):
        missions = Missions()
        mission = missions.begin('parent', 'turn', 'requested', effort='low')
        mission.record('parent', '1', 'actual', {
            'prompt_tokens': 100, 'completion_tokens': 40,
            'prompt_tokens_details': {'cached_tokens': 60},
            'completion_tokens_details': {'reasoning_tokens': 20},
        })
        mission.record('parent', '1', 'actual', None)
        receipt = missions.finish('parent', 'turn')
        for text in ('Input: 100', 'Cached: 60', 'Uncached: 40', 'Output: 40',
                     'Reasoning tokens: 20', 'Total observed: 140', 'Model calls: 1',
                     'Duration:', 'actual', 'Requested model: requested'):
            self.assertIn(text, receipt)
        self.assertIsNone(missions.finish('parent', 'turn'))

    def test_hermes_canonical_input_excludes_cache_before_normalization(self):
        from core.usage import breakdown
        self.assertEqual(breakdown({
            'request_count': 1, 'input_tokens': 40, 'output_tokens': 20,
            'cache_read_tokens': 60, 'cache_write_tokens': 0,
            'reasoning_tokens': 0, 'prompt_tokens': 100, 'total_tokens': 120,
        }), (100, 20, 60, None, 120))

    def test_missing_cache_is_not_uncached(self):
        missions = Missions()
        mission = missions.begin('parent', 'turn', 'requested')
        mission.record('parent', '1', None, {'input_tokens': 100, 'output_tokens': 20})
        self.assertIn('Uncached: not reported', mission.summary())
