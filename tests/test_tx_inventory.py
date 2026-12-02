import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('inventory', ROOT / 'scripts/inventory-tx.py')
inv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inv)


class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = inv.attr.window(inv.REFERENCE)
        cls.native = inv.attr.window(inv.NATIVE)

    def test_input_mutation_and_truncation(self):
        for ref, native in ((self.ref[:-1], self.native), (self.ref, self.native[:-1]),
                            (bytes([self.ref[0] ^ 1]) + self.ref[1:], self.native),
                            (self.ref, bytes([self.native[0] ^ 1]) + self.native[1:])):
            with self.assertRaises(ValueError):
                inv.inventory(ref, native, ROOT / 'missing-objdump')

    def test_missing_tool(self):
        with self.assertRaisesRegex(ValueError, 'objdump'):
            inv.inventory(self.ref, self.native, ROOT / 'missing-objdump')

    def test_coverage_fail_closed(self):
        code = bytes.fromhex('01000100')
        with patch.object(inv.attr, 'LO', 0x100), patch.object(inv.attr, 'HI', 0x104):
            good = '100: 01 00 nop\n102: 01 00 nop\n'
            self.assertEqual(len(inv.parse(good, code, True)), 2)
            for text in (good.splitlines()[0], good + '102: 01 00 nop\n',
                         '100: 02 00 nop\n102: 01 00 nop\n',
                         '100: 01 00 <unknown>\n102: 01 00 nop\n'):
                with self.subTest(text=text), self.assertRaises(ValueError):
                    inv.parse(text, code, True)

    def test_corpus_and_trace_validation(self):
        for code in (self.ref, self.native):
            cases = inv.corpus(code)
            self.assertEqual(len(cases), 24)
            oversize = [c for c in cases if c['length'] == 1040]
            self.assertTrue(all(c['fetches'] == [0x8a56, 0x8a5a, 0x8b6c] and
                                c['boundary'] == 'opaque_return' for c in oversize))
            self.assertTrue(all(0x8b6c not in c['fetches'] for c in cases if c['length'] == 1039))
            pcs = sorted({pc for case in cases for pc in case['fetches']})
            rows = [{'pc': pc} for pc in pcs]
            counts = inv.label_traces(rows, cases)
            self.assertEqual(sum(counts.values()), len(rows))
            self.assertGreater(counts['opaque'], 0)
            for bad in ([inv.attr.LO, inv.attr.HI], [inv.attr.LO, inv.attr.LO + 1], [inv.attr.LO]):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    inv.label_traces(rows, [{'fetches': bad}])

    def test_opaque_witnesses_and_instruction_mutations(self):
        for native, code in ((False, self.ref), (True, self.native)):
            cases = inv.corpus(code)
            witnesses = inv.opaque_witnesses(code, cases, native)
            self.assertEqual(len(witnesses), 5)
            for w in witnesses:
                self.assertEqual(w['live_target'], 'unresolved')
                reg = {'call': 15, 'tail': 6, 'return': 1}[w['kind']]
                for example in w['examples']:
                    self.assertEqual(example['synthetic_target'], example['registers_before'][reg] & ~1)
                mutated = bytearray(code)
                mutated[w['pc'] - inv.attr.LO] ^= 1
                with self.subTest(native=native, pc=w['pc']):
                    with self.assertRaises(ValueError):
                        inv.opaque_witnesses(bytes(mutated), cases, native)
                    with self.assertRaises(ValueError):
                        inv.corpus(bytes(mutated))

    def test_second_pass_disagreement(self):
        class Result:
            def __init__(self, stdout): self.stdout = stdout
        first = [{'pc': inv.attr.LO, 'instruction': 'nop', 'bytes': '0100'}]
        second = [{'pc': inv.attr.LO, 'instruction': 'ret', 'bytes': None}]
        with patch('subprocess.run', return_value=Result('')), patch.object(inv, 'parse', side_effect=[first, second]):
            with self.assertRaisesRegex(ValueError, 'second disassembly'):
                inv.inventory(self.ref, self.native, Path(__file__).resolve())


if __name__ == '__main__':
    unittest.main()
