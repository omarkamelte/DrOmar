import unittest

from core.progress import activity


class ProgressTests(unittest.TestCase):
    def test_normal_never_exposes_arguments(self):
        self.assertEqual(activity('read_file', {'path': 'private.txt'}, 'normal'),
                         'Inspecting source material — DrOmar')
        self.assertIsNone(activity('terminal', {'command': 'secret'}, 'normal'))

    def test_detailed_displays_tool_but_not_command(self):
        self.assertEqual(activity('terminal', {'command': 'secret'}, 'detailed'),
                         'Running a local operation — DrOmar (terminal)')

    def test_debug_does_not_echo_arbitrary_payloads(self):
        self.assertEqual(activity('terminal', {'command': 'secret'}, 'debug'),
                         'Running a local operation — DrOmar (terminal)')
