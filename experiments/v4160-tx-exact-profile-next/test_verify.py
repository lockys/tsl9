import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('tx_profile', Path(__file__).with_name('verify.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class Controls(unittest.TestCase):
    def test_compare_rejects_changed_byte(self):
        with self.assertRaisesRegex(ValueError, '^TX bytes differ from pinned original$'):
            m.compare(b'\x01', b'\x00')

    def test_negative_control_rejects_wrong_reason(self):
        def fail():
            raise ValueError('other reason')
        with self.assertRaisesRegex(ValueError, '^wrong negative-control failure$'):
            m.expected_failure(fail, 'expected reason')

    def test_negative_control_rejects_success(self):
        with self.assertRaisesRegex(ValueError, '^negative control accepted$'):
            m.expected_failure(lambda: None, 'expected reason')

    def test_equal_comparison(self):
        m.compare(b'abc', b'abc')

if __name__ == '__main__':
    unittest.main()
