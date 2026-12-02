import copy
import json
import unittest
from unittest.mock import patch
from pathlib import Path
import check


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = check.PINS['source'][0].read_bytes()
        cls.receipt = json.loads(check.PINS['receipt'][0].read_bytes())

    def test_transform_and_source_guards(self):
        derived = check.transform(self.source, self.source)
        self.assertEqual(check.digest(derived), '1d57b60a4504f2d3edf146929665558fafbf987821bced70639011e77cd16895')
        for mutant, reason in [(self.source.replace(check.ANCHOR, b'', 1), 'target count'),
                               (self.source + check.ANCHOR, 'target count'),
                               (self.source + b'/* altered */', 'source differs')]:
            with self.assertRaisesRegex(ValueError, reason):
                check.transform(mutant, self.source)
        with self.assertRaisesRegex(ValueError, 'alias'):
            check.transform(self.source + b'\n#define alias ' + check.NAME, self.source)

    def test_receipt_guards(self):
        check.audit_receipt(self.receipt)
        for mutate in ('flag', 'dependency'):
            r = copy.deepcopy(self.receipt)
            if mutate == 'flag':
                r['modes']['c']['commands'][0]['argv'][4] = '-O0'
            else:
                r['modes']['cpp']['dependencies'].clear()
            with self.assertRaises(ValueError):
                check.audit_receipt(r)

    def test_each_snapshot_mutation_fails_closed(self):
        snapshots = {path: path.read_bytes() for path, _ in check.PINS.values()}
        original_read = Path.read_bytes
        for name, (target, _) in check.PINS.items():
            with self.subTest(name=name):
                def read(path):
                    if path == target:
                        value = snapshots[path]
                        return bytes([value[0] ^ 1]) + value[1:]
                    if path in snapshots:
                        return snapshots[path]
                    return original_read(path)

                with patch.object(Path, 'read_bytes', read), patch('subprocess.Popen', side_effect=AssertionError('subprocess forbidden')):
                    result = check.run()
                self.assertFalse(result['snapshots'][name]['match'])
                self.assertFalse(result['local_checks_passed'])
                self.assertFalse(result['passed'])
                self.assertFalse(result['compiler_executed'])

    def test_fail_closed(self):
        result = check.run()
        self.assertFalse(result['passed'])
        self.assertFalse(result['compiler_executed'])
        self.assertTrue(result['local_checks_passed'], result.get('error'))


if __name__ == '__main__':
    unittest.main()
