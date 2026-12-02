import contextlib
import io
import json
import unittest
from unittest.mock import patch
import check as c


class Tests(unittest.TestCase):
    def test_exact_records(self):
        b, s = c.BIN.read_bytes(), c.SOURCE.read_bytes()
        self.assertEqual(c.digest(b), c.PINS[c.BIN])
        self.assertEqual(c.digest(s), c.PINS[c.SOURCE])
        self.assertEqual(c.analyze(b, s), {
            'passed': False, 'analysis_completed': True, 'base': 0x8000,
            'assumed_entry': 0x13a96,
            'entry_basis': 'reconstructed source function label; not an independently proven original entry',
            'instructions_before_candidate': [{'pc': 0x13a96, 'bytes': 'a304a102', 'op': 'sb a0,41(sp)', 'size': 4}],
            'candidate': {'pc': 0x13a9a, 'bytes': 'ef901fa5', 'op': 'jal', 'rd': 1, 'immediate': -26032, 'target': 0xd4ea},
            'boundary': 'conditional on assumed entry; unresolved as an independently proven original boundary',
            'reachability': 'unresolved'})

    def test_pinned_input_snapshots(self):
        for path, pin in c.PINS.items():
            with self.subTest(path=path):
                self.assertEqual(c.snapshot(path), pin)
                self.assertEqual(c.digest(path.read_bytes()), pin)

    def test_candidate_bit_mutations_fail_closed(self):
        binary, source = c.BIN.read_bytes(), c.SOURCE.read_bytes()
        self.assertEqual(c.digest(binary), c.PINS[c.BIN])
        self.assertEqual(c.digest(source), c.PINS[c.SOURCE])
        offset = c.CANDIDATE - c.BASE
        for field, bits, error in (
                ('opcode', range(7), 'not JAL'),
                ('rd', range(7, 12), 'unexpected call'),
                ('displacement', range(12, 32), 'unexpected call')):
            for bit in bits:
                with self.subTest(field=field, bit=bit):
                    mutated = bytearray(binary)
                    mutated[offset + bit // 8] ^= 1 << (bit % 8)
                    with self.assertRaisesRegex(ValueError, '^' + error + '$'):
                        c.analyze(bytes(mutated), source)

    def test_source_evidence_mutations_fail_closed(self):
        binary, source = c.BIN.read_bytes(), c.SOURCE.read_bytes()
        self.assertEqual(c.digest(binary), c.PINS[c.BIN])
        self.assertEqual(c.digest(source), c.PINS[c.SOURCE])
        for evidence in (c.SOURCE_EVIDENCE, b'.Levent_control_13a9a:'):
            with self.subTest(evidence=evidence):
                self.assertIn(evidence, source)
                mutated = source.replace(evidence, b'')
                with self.assertRaisesRegex(ValueError, '^source evidence missing$'):
                    c.analyze(binary, mutated)

    def test_false_boundary_and_closed(self):
        sb = bytes.fromhex('a304a102')
        with self.assertRaises(ValueError):
            c.walk(sb + bytes.fromhex('ef901fa5'), 0x1000, 0x1000, 0x1002)
        for raw in ('ef000000', '63000000', '0100', '1f000000', 'a304', 'ffffffff'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                c.walk(bytes.fromhex(raw), 0x1000, 0x1000, 0x1004)
        with self.assertRaises(ValueError):
            c.jal(b'\xef\x90', 0x13a9a)

    def test_pre_post_and_analysis_fail_closed(self):
        paths = list(c.PINS)
        def run(side, analysis=None):
            out, err = io.StringIO(), io.StringIO()
            with patch.object(c, 'snapshot', side_effect=side), patch.object(c, 'analyze', side_effect=analysis or c.analyze), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = c.main()
            return code, out.getvalue(), err.getvalue()
        pins = [c.PINS[p] for p in paths]
        code, out, err = run(pins + pins)
        self.assertEqual((code, err), (1, ''))
        self.assertFalse(json.loads(out)['passed'])
        for seq in (["bad"] + pins, [pins[0], 'bad'] + pins,
                    pins + ['bad', pins[1]], pins + [pins[0], 'bad'],
                    [OSError('secret')] + pins, pins + [OSError('secret'), pins[1]]):
            self.assertEqual(run(seq), (1, '', 'input or analysis failed\n'))
        self.assertEqual(run(pins + pins, ValueError('secret')), (1, '', 'input or analysis failed\n'))
        with patch.object(c, 'digest', return_value='bad'):
            self.assertEqual(run(pins + pins), (1, '', 'input or analysis failed\n'))


if __name__ == '__main__':
    unittest.main()
