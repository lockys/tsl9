import importlib.util
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('preflight', Path(__file__).with_name('preflight.py'))
preflight = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preflight)


class PreflightTest(unittest.TestCase):
    def test_real_inputs_never_claim_comparison(self):
        result = preflight.audit()
        self.assertFalse(result['passed'])
        self.assertFalse(result['fresh_split_comparison_performed'])
        self.assertFalse(result['compiler_or_linker_executed'])

    def test_missing_and_changed_inputs_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for relative, _ in preflight.PINS.values():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'changed')
            result = preflight.audit(root)
            self.assertFalse(result['identity_checks_passed'])
            self.assertFalse(result['passed'])
            (root / preflight.PINS['candidate'][0]).unlink()
            result = preflight.audit(root)
            self.assertFalse(result['snapshots']['candidate']['match'])
            self.assertFalse(result['passed'])


if __name__ == '__main__':
    unittest.main()
