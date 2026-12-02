import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

import contract as c

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, errors = c.snapshots()
        if errors: raise RuntimeError(errors)

    def test_production_cli(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                run = subprocess.run(
                    [sys.executable, *flags, str(c.Path(c.__file__).resolve())],
                    capture_output=True, text=True, cwd=c.ROOT,
                )
                self.assertEqual(run.returncode, 1, run.stderr)
                result = json.loads(run.stdout)
                self.assertIs(result['bounded_passed'], True)
                self.assertIs(result['passed'], False)
                self.assertEqual(result['prepost'], {
                    'before': c.hashes(self.data), 'before_errors': {},
                    'after': c.hashes(self.data), 'after_errors': {},
                    'identical': True,
                })

    def test_post_snapshot_failures(self):
        paths = list(c.PINS)
        for scenario in ('unreadable', 'mutated'):
            with self.subTest(scenario=scenario):
                reads = []
                disk = dict(self.data)
                target = paths[0]
                def read_bytes(path):
                    name = path.relative_to(c.ROOT).as_posix()
                    reads.append(name)
                    if len(reads) > len(paths) and name == target:
                        if scenario == 'unreadable':
                            raise OSError('post read failed')
                    return disk[name]

                def analyze(data):
                    c_analyze(data)
                    if scenario == 'mutated':
                        disk[target] += b'changed'

                c_analyze = c.analyze
                output = io.StringIO()
                with mock.patch.object(c.Path, 'read_bytes', read_bytes), \
                     mock.patch.object(c, 'analyze', side_effect=analyze), \
                     mock.patch.object(sys, 'argv', ['contract.py']), \
                     contextlib.redirect_stdout(output):
                    self.assertEqual(c.main(), 1)
                result = json.loads(output.getvalue())
                self.assertEqual(reads, paths + paths)
                self.assertIs(result['passed'], False)
                self.assertIs(result['bounded_passed'], False)
                self.assertEqual(result['error'], 'input missing or changed during analysis')
                after = dict(self.data)
                errors = {}
                if scenario == 'unreadable':
                    del after[target]
                    errors[target] = 'post read failed'
                else:
                    after[target] += b'changed'
                self.assertEqual(result['prepost'], {
                    'before': c.hashes(self.data), 'before_errors': {},
                    'after': c.hashes(after), 'after_errors': errors,
                    'identical': False,
                })
                for key in ('stages', 'seams', 'edges'):
                    self.assertNotIn(key, result)

    def test_pins_and_edges(self):
        c.analyze(self.data)

    def test_every_edge_operand_bit(self):
        image = self.data[c.BIN]
        for pc, raw, op, rd, dest in c.EDGES:
            for bit in range(len(bytes.fromhex(raw))*8):
                changed = bytearray(image)
                changed[pc-0x8000+bit//8] ^= 1 << (bit%8)
                with self.subTest(pc=hex(pc), bit=bit):
                    with self.assertRaises(ValueError): c.check_edges(changed)

    def test_each_full_input_pin_and_missing(self):
        for path in c.PINS:
            with self.subTest(path=path):
                changed = dict(self.data)
                changed[path] = changed[path] + b'\x00'
                with self.assertRaises(ValueError): c.analyze(changed)
                del changed[path]
                with self.assertRaises(ValueError): c.analyze(changed)

    def test_seam_order_missing_alias(self):
        with self.assertRaises(ValueError): c.check_wiring(c.STAGES[::-1], c.SEAMS, c.ASSUMPTIONS)
        with self.assertRaises(ValueError): c.check_wiring(c.STAGES, c.SEAMS[::-1], c.ASSUMPTIONS)
        with self.assertRaises(ValueError): c.check_wiring(c.STAGES, c.SEAMS[:-1], c.ASSUMPTIONS)
        for key in c.ASSUMPTIONS:
            bad = dict(c.ASSUMPTIONS); bad[key] = False
            with self.assertRaises(ValueError): c.check_wiring(c.STAGES, c.SEAMS, bad)

if __name__ == '__main__': unittest.main()
