import contextlib
import io
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
import probe

class TestProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.data = probe.BIN.read_bytes()

    def failure(self, message, fn, *args):
        with self.assertRaisesRegex(ValueError, r'\A' + re.escape(message) + r'\Z'): fn(*args)

    def test_windows_mutations(self):
        for pc, h in probe.WINDOWS.items():
            for i in range(len(bytes.fromhex(h))):
                data = bytearray(self.data); data[pc-probe.BASE+i] ^= 1
                self.failure('window: %#x' % pc, probe.analyze, data)

    def test_mapping_and_opcode(self):
        self.failure('mapping: address outside image', probe.read, self.data, probe.BASE-1, 2)
        self.failure('mapping: address outside image', probe.read, self.data, probe.BASE+len(self.data)-1, 2)
        self.failure('pair: auipc opcode', probe.pair, bytes(8), 0, 0)
        self.failure('jal: opcode', probe.jal, bytes(4), 0, 0)
        b = bytearray(probe.read(self.data, 0xd472, 8)); b[5] ^= 0x80
        self.failure('pair: base register', probe.pair, b, 0, 0)
        b = bytearray(probe.read(self.data, 0xd472, 8)); b[4] = (b[4] & 0x80) | 0x33
        self.failure('pair: consumer opcode', probe.pair, b, 0, 0)

    def test_pc_sign_wrap_and_target(self):
        b = probe.read(self.data, 0xd472, 8)
        self.assertEqual(probe.pair(b, 0xd472, 0xd472)[-1], 0x2000bf62)
        self.assertEqual(probe.pair(b, 0xd474, 0xd474)[-1], 0x2000bf64)
        # auipc x1,-4096; addi x1,x1,-1 at PC 0 wraps RV32.
        self.assertEqual(probe.pair(bytes.fromhex('97f0ffff9380f0ff'), 0, 0)[-1], 0xffffefff)
        j = probe.read(self.data, 0x13a54, 4)
        self.assertEqual(probe.jal(j, 0x13a54, 0x13a54), (1, 0xd472))
        self.assertEqual(probe.jal(j, 0x13a56, 0x13a56), (1, 0xd474))
        self.assertEqual(probe.jal(bytes.fromhex('eff0dfff'), 0, 0), (1, 0xfffffffc))

    def test_lui_halfword_bits(self):
        def encoded(upper, imm, store=False, rd=7, rs1=7, funct=None):
            u = (upper & 0xfffff) << 12 | rd << 7 | 0x37
            imm &= 0xfff
            if store:
                w = (imm >> 5) << 25 | 9 << 20 | rs1 << 15 | (1 if funct is None else funct) << 12 | (imm & 31) << 7 | 0x23
            else:
                w = imm << 20 | rs1 << 15 | (5 if funct is None else funct) << 12 | 8 << 7 | 3
            return u.to_bytes(4, 'little') + w.to_bytes(4, 'little')

        for upper, imm, expected in [(0x12345, 127, 0x1234507f), (0xfffff, -1, 0xffffefff), (0, -1, 0xffffffff), (0xfffff, 2047, 0xfffff7ff), (0x80000, -2048, 0x7ffff800)]:
            for store in (False, True):
                b = encoded(upper, imm, store)
                for pc in (0, 0x12345678):
                    self.assertEqual(probe.lui_halfword(b, pc, pc)[-1], expected)
        self.failure('lui pair: base register', probe.lui_halfword, encoded(1, 0, rs1=8), 0, 0)
        self.failure('lui pair: base register', probe.lui_halfword, encoded(1, 0, rd=0, rs1=0), 0, 0)
        for store in (False, True):
            self.failure('lui pair: consumer', probe.lui_halfword, encoded(1, 0, store, funct=0), 0, 0)
        self.failure('lui pair: opcode', probe.lui_halfword, bytes(8), 0, 0)
        for n in range(8):
            self.failure('mapping: address outside image', probe.lui_halfword, encoded(1, 0)[:n], 0, 0)

    def test_source_identity_exact_mutation(self):
        from unittest.mock import patch
        original = Path.read_bytes
        for name in probe.SOURCES:
            target = probe.ROOT / name
            def mutated(path):
                data = original(path)
                if path == target:
                    data = bytes([data[0] ^ 1]) + data[1:]
                return data
            with patch.object(Path, 'read_bytes', mutated):
                self.failure('identity: ' + name, probe.main)

    def test_scan_mutations(self):
        # Add real duplicate encoded hits at otherwise unguarded aligned sites.
        b = bytearray(self.data); off = 0x8000-probe.BASE
        # identical raw pair requires same PC; alter immediate to preserve target.
        u = 0x20004017 | (10 << 7)  # target 2000bf62 from PC 8000, low -158
        i = ((-158 & 4095) << 20) | (10 << 15) | (5 << 12) | (10 << 7) | 3
        b[off:off+8] = u.to_bytes(4,'little') + i.to_bytes(4,'little')
        self.failure('scan: xrefs', probe.analyze, b)
        # LUI x10,0x2000c; LHU x10,-158(x10) targets bf62 independent of PC.
        b = bytearray(self.data)
        u = (0x2000c << 12) | (10 << 7) | 0x37
        i = ((-158 & 4095) << 20) | (10 << 15) | (5 << 12) | (10 << 7) | 3
        b[0:8] = u.to_bytes(4, 'little') + i.to_bytes(4, 'little')
        self.failure('scan: lui xrefs', probe.analyze, b)
        b = bytearray(self.data); b[1:5] = probe.ADDRESS.to_bytes(4,'little')
        self.failure('scan: literal32', probe.analyze, b)
        b = bytearray(self.data); b[0:4] = (0x472050ef).to_bytes(4,'little') # jal ra, d472 from 8000
        self.failure('scan: callers', probe.analyze, b)

    def test_process_exit_normal_optimized(self):
        for opts in ([], ['-O']):
            with self.subTest(opts=opts):
                p = subprocess.run([sys.executable, *opts, probe.__file__], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1, p.stderr)
                result = json.loads(p.stdout)
                self.assertIs(result['passed'], False)
                self.assertIs(result['bounded_scan_checks_passed'], True)
                self.assertTrue(result['limitation'])
                self.assertIn('scan', result)

    def test_cli_failure_injection(self):
        from unittest.mock import patch
        for exc in (ValueError('injected scan failure'), OSError('injected read failure')):
            with self.subTest(exc=exc), patch.object(probe, 'main', side_effect=exc):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    status = probe.cli()
                self.assertEqual(status, 1)
                result = json.loads(output.getvalue())
                self.assertIs(result['passed'], False)
                self.assertIs(result['bounded_scan_checks_passed'], False)
                self.assertEqual(result['error'], str(exc))

if __name__ == '__main__': unittest.main()
