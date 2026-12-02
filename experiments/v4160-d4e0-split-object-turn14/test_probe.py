import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('probe', HERE / 'probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class Tests(unittest.TestCase):
    def test_cli(self):
        for opt in ([], ['-O']):
            for extra in ([], ['--foreign-dependency']):
                with self.subTest(opt=opt, extra=extra):
                    p = subprocess.run([sys.executable, *opt, '-B', str(HERE / 'probe.py'), *extra], capture_output=True, text=True, timeout=180)
                    self.assertEqual(p.returncode, 1, p.stderr)
                    r = json.loads(p.stdout)
                    self.assertFalse(r['passed'])
                    if extra:
                        self.assertEqual(r.get('error'), 'c unexpected dependencies')
                        self.assertFalse(r['local_checks_passed'])
                    else:
                        self.assertTrue(r['local_checks_passed'], r.get('error'))
                        for mode in ('c', 'cpp'):
                            m = r['modes'][mode]
                            self.assertIn(probe.SECTION, m['original_allocated'])
                            self.assertNotIn(probe.SECTION, m['split_allocated'])
                            self.assertEqual(set(m['negative_controls']), {'byte', 'flags', 'missing', 'added', 'duplicate'})
                            self.assertEqual(m['negative_controls']['duplicate'], 'duplicate section name')
                        for pin in r['inputs'].values():
                            self.assertEqual(pin['before'], pin['after'])
                            self.assertEqual(pin['before'], pin['pin'])

    def test_source_and_envelope_guards(self):
        raw = probe.PATHS['source'].read_bytes()
        self.assertNotIn(probe.OLD, probe.split_source(raw))
        with self.assertRaisesRegex(ValueError, '^source pin mismatch$'):
            probe.split_source(raw + b'\n')
        for bad in (b'', b'\x7fELF\x01\x01\x01' + bytes(45)):
            with self.assertRaises(ValueError):
                probe.allocated(bad)


if __name__ == '__main__':
    unittest.main()
