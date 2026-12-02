import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock
from pathlib import Path

import scan


def jal(imm, rd=1):
    u = imm & 0x1fffff
    return (0x6f | rd << 7 | ((u >> 20) & 1) << 31 |
            ((u >> 1) & 0x3ff) << 21 | ((u >> 11) & 1) << 20 |
            ((u >> 12) & 0xff) << 12).to_bytes(4, 'little')


def cj(imm, link=False):
    u = imm & 0xfff
    return ((0x2001 if link else 0xa001) | ((u >> 11) & 1) << 12 |
            ((u >> 4) & 1) << 11 | ((u >> 8) & 3) << 9 |
            ((u >> 10) & 1) << 8 | ((u >> 6) & 1) << 7 |
            ((u >> 7) & 1) << 6 | ((u >> 1) & 7) << 3 |
            ((u >> 5) & 1) << 2).to_bytes(2, 'little')


class Tests(unittest.TestCase):
    def test_extremes_and_wrap(self):
        for encode, limits in ((jal, (-1048576, 1048574)), (cj, (-2048, 2046)),
                               (lambda n: cj(n, True), (-2048, 2046))):
            for displacement in (*limits, -2, 0, 2):
                for pc in (0, 0xfffffffe, 0x12345678):
                    result = scan.decode(encode(displacement), pc)
                    self.assertEqual(result['displacement'], displacement)
                    self.assertEqual(result['target'], (pc + displacement) & 0xffffffff)

    def test_individual_encoded_operand_bits(self):
        for bit in range(1, 21):
            expected = -(1 << 20) if bit == 20 else 1 << bit
            self.assertEqual(scan.decode(jal(0, 0), 0)['displacement'], 0)
            self.assertEqual(scan.decode(jal(1 << bit, 0), 0)['displacement'], expected)
        for link in (False, True):
            for bit in range(1, 12):
                expected = -(1 << 11) if bit == 11 else 1 << bit
                self.assertEqual(scan.decode(cj(1 << bit, link), 0)['displacement'], expected)
        # Direct instruction-bit mutations with independently specified immediate weights.
        for insn_bit, weight in [(31, -1048576), (20, 2048)] + [(b, 1 << (b - 20)) for b in range(21, 31)] + [(b, 1 << b) for b in range(12, 20)]:
            raw = (0x6f | (1 << insn_bit)).to_bytes(4, 'little')
            self.assertEqual(scan.decode(raw, 0)['displacement'], weight)
        for insn_bit, weight in [(12, -2048), (11, 16), (10, 512), (9, 256), (8, 1024), (7, 64), (6, 128), (5, 8), (4, 4), (3, 2), (2, 32)]:
            for opcode in (0x2001, 0xa001):
                self.assertEqual(scan.decode((opcode | (1 << insn_bit)).to_bytes(2, 'little'), 0)['displacement'], weight)
        for rd in range(32):
            result = scan.decode(jal(-2, rd), 10)
            self.assertEqual((result['rd'], result['target']), (rd, 8))
        self.assertIsNone(scan.decode(b'\x00\x00', 0))
        self.assertIsNone(scan.decode(b'\x6f\x00', 0))

    def test_range_edges_and_overlaps(self):
        data = bytearray(scan.END - scan.BASE)
        data[:4] = jal(scan.TARGET_START - scan.BASE)
        data[4:6] = cj(2)
        data[-2:] = b'\x6f\x00'  # incomplete JAL at last halfword
        result = scan.scan(data)
        self.assertIn({'src': scan.BASE, 'target': scan.TARGET_START, 'kind': 'JAL',
                       'rd': 1, 'displacement': scan.TARGET_START - scan.BASE,
                       'bytes': data[:4].hex()}, result)
        self.assertFalse(any(x['src'] == scan.END - 2 for x in result))
        data[:4] = jal(scan.TARGET_END - scan.BASE)
        self.assertFalse(any(x['src'] == scan.BASE for x in scan.scan(data)))

    def test_target_bounds_and_pc_cross_prefix(self):
        pc = 0xfffe
        for target, included in ((scan.TARGET_START - 2, False), (scan.TARGET_START, True),
                                 (scan.TARGET_END - 2, True), (scan.TARGET_END, False)):
            data = bytearray(scan.END - scan.BASE)
            offset = pc - scan.BASE
            data[offset:offset + 4] = jal(target - pc)
            matches = [x for x in scan.scan(data) if x['src'] == pc]
            self.assertEqual(bool(matches), included)
            if included:
                self.assertEqual(matches[0]['target'], target)

    def test_pinned_and_full_file_drift_exit_normal_and_optimized(self):
        original = scan.BIN.read_bytes()
        result = scan.run(scan.BIN)
        self.assertIs(result['passed'], False)
        self.assertIs(result['bounded_scan_checks_passed'], True)
        self.assertEqual(result['counts'], {'JAL': 2, 'C.J': 2, 'C.JAL': 0})
        self.assertEqual(result['total'], 4)
        self.assertEqual(result['total'], sum(result['counts'].values()))
        self.assertEqual(result['sha256'], scan.SHA256)
        self.assertEqual(result['post_sha256'], scan.SHA256)
        self.assertEqual([(x['src'], x['target'], x['bytes']) for x in result['candidates']],
                         [(0x8a48, 0x14056, 'efb0e060'), (0x13cd2, 0x14482, '45af'),
                          (0x15248, 0x14c68, '05b4'), (0x16098, 0x141a6, 'efe5ef90')])
        self.assertTrue(result['candidates'][0]['instruction_boundary'].startswith('confirmed conditional'))
        self.assertTrue(all(x['instruction_boundary'] == 'unresolved' for x in result['candidates'][1:]))
        with tempfile.TemporaryDirectory() as temp:
            altered = bytearray(original)
            altered[-1] ^= 1  # outside the scanned range, still covered by the hash
            path = Path(temp) / 'drift.bin'
            path.write_bytes(altered)
            for flags in ([], ['-O']):
                command = [sys.executable, '-B', *flags, str(Path(scan.__file__)), '--bin', str(path)]
                proc = subprocess.run(command, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 1)
                self.assertIs(json.loads(proc.stdout)['passed'], False)
                proc = subprocess.run(command[:-1] + [str(scan.BIN)], capture_output=True, text=True)
                self.assertEqual(proc.returncode, 1, proc.stderr)
                self.assertEqual(json.loads(proc.stdout), result)

    def test_post_scan_full_file_guard(self):
        original = scan.BIN.read_bytes()
        altered = bytearray(original)
        altered[-1] ^= 1  # outside the scanned range
        path = Mock()
        path.read_bytes.side_effect = [original, bytes(altered)]
        result = scan.run(path)
        self.assertEqual(result, {'passed': False, 'bounded_scan_checks_passed': False,
                                  'error': 'post-scan full BIN bytes or SHA-256 mismatch'})
        self.assertEqual(path.read_bytes.call_count, 2)

        path.read_bytes.side_effect = [original, OSError('unavailable')]
        result = scan.run(path)
        self.assertEqual(result, {'passed': False, 'bounded_scan_checks_passed': False,
                                  'error': 'post-scan full BIN read failed: unavailable'})


if __name__ == '__main__':
    unittest.main()
