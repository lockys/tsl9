import json
import subprocess
import sys
import unittest
from unittest.mock import patch

import check


class StaticTests(unittest.TestCase):
    def test_bounded(self):
        result = check.run()
        self.assertFalse(result['passed'])
        self.assertTrue(result['bounded_passed'], result['errors'])
        self.assertEqual(result['pre'], result['post'])

    def test_direct_candidate_mutations(self):
        raw = check.PINS['candidate'][0].read_bytes()
        mutations = [(b'r.x1 & UINT32_C(0xfffffffe)', b'r.x1 | UINT32_C(0xfffffffe)'),
                     (b'frame + 188', b'frame + 184'),
                     (b'sp + 192', b'sp + 191'),
                     (b'<< 24', b'<< 16'),
                     (b'return r;', b'return r; return r;')]
        for old, new in mutations:
            self.assertEqual(raw.count(old), 1)
            with self.subTest(old=old), self.assertRaises(ValueError):
                check.candidate(raw.replace(old, new))

    def test_actual_binary_bit_mutations(self):
        raw = check.PINS['binary'][0].read_bytes()
        for start, end, validate in [(0xc738, 0xc73e, check.incoming), (0xc098, 0xc0a6, check.epilogue)]:
            window = raw[start:end]
            validate(window)
            for bit in range(len(window) * 8):
                changed = bytearray(window)
                changed[bit // 8] ^= 1 << (bit % 8)
                with self.subTest(start=start, bit=bit), self.assertRaises(ValueError):
                    validate(changed)

    def test_sources_mutated(self):
        a = check.PINS['incoming_source'][0].read_bytes()
        b = check.PINS['epilogue_source'][0].read_bytes()
        check.sources(a, b)
        with self.assertRaises(ValueError):
            check.sources(a.replace(b'.Ldispatch23-0x682', b'.Ldispatch23-0x683'), b)
        with self.assertRaises(ValueError):
            check.sources(a, b.replace(b'lw ra, 188(sp)', b'lw ra, 184(sp)'))

    def test_snapshot_after_exception(self):
        with patch.object(check, 'incoming', side_effect=RuntimeError('injected')), patch.object(check, 'snapshot', wraps=check.snapshot) as snap:
            result = check.run()
            self.assertEqual(snap.call_count, 2)
            self.assertFalse(result['bounded_passed'])
            self.assertEqual(result['pre'], result['post'])

    def test_cli_fails_closed(self):
        for args in ([], ['--help'], ['x', 'y']):
            p = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            self.assertFalse(json.loads(p.stdout)['passed'])
            if args:
                self.assertFalse(json.loads(p.stdout)['bounded_passed'])


if __name__ == '__main__':
    unittest.main()
