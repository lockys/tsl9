import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import probe


class Tests(unittest.TestCase):
    def test_pins_and_decode(self):
        r = probe.run()
        self.assertTrue(r['static_checks_passed'], r['errors'])
        self.assertFalse(r['passed'])
        self.assertEqual(len(r['evidence']), 11)
        self.assertEqual(len(r['sha256']), 3)
        for hashes in r['sha256'].values():
            self.assertEqual(hashes['pre'], hashes['post'])

    def test_actual_semantic_bit_mutations(self):
        data = probe.BIN.read_bytes()
        # Immediate, store source/offset, load source/destination/immediate,
        # and both register fields of each move, all on actual BIN bytes.
        bits = [(0x8a5e, 2), (0x8a60, 2), (0x8a60, 9),
                (0x8a62, 2), (0x8a64, 2), (0x8a66, 2), (0x8a68, 2),
                (0x8a6a, 7), (0x8a6a, 15), (0x8a6a, 20)]
        for pc in (0x8a6e, 0x8a70, 0x8a72, 0x8a74):
            bits.extend([(pc, 2), (pc, 7)])
        for pc, bit in bits:
            with self.subTest(pc=hex(pc), bit=bit):
                mutated = bytearray(data)
                mutated[pc - 0x8000 + bit // 8] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError):
                    probe.validate(mutated)

    def test_independent_pre_post_guards_even_on_error(self):
        original = Path.read_bytes
        for changed in (probe.BIN, probe.SOURCE, probe.CANDIDATE):
            for when in (1, 2):
                calls = {}
                def read(path):
                    calls[path] = calls.get(path, 0) + 1
                    raw = original(path)
                    return raw + b'X' if path == changed and calls[path] == when else raw
                with self.subTest(changed=changed.name, when=when), patch.object(Path, 'read_bytes', read):
                    r = probe.run(('bad argument',))
                    self.assertFalse(r['static_checks_passed'])
                    self.assertIsNone(r['evidence'])
                    self.assertTrue(any('pin' in e for e in r['errors']))
                    self.assertEqual([calls[p] for p in probe.PINS], [2, 2, 2])

    def test_cli_false_exit(self):
        for args in ([], ['bad']):
            p = subprocess.run([sys.executable, '-B', str(probe.HERE / 'probe.py'), *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            self.assertFalse(json.loads(p.stdout)['passed'])


if __name__ == '__main__':
    unittest.main()
