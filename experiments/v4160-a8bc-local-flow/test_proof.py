import importlib.util
from pathlib import Path
import sys
import unittest

spec = importlib.util.spec_from_file_location('proof', Path(__file__).with_name('proof.py'))
proof = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)
sys.modules['proof'] = proof
emulator_spec = importlib.util.spec_from_file_location('emulate', Path(__file__).with_name('emulate.py'))
emulate = importlib.util.module_from_spec(emulator_spec)
emulator_spec.loader.exec_module(emulate)

class FirmwareEvidence(unittest.TestCase):
    def test_original(self):
        self.assertEqual(proof.verify(proof.BIN.read_bytes()), 'firmware bytes, branch fields and addresses match; remaining path interpretation is manual')

    def test_decoded_addresses(self):
        data = proof.BIN.read_bytes()
        self.assertEqual(proof.effective_address(data, 0xa7da, False), 0x2000bed4)
        self.assertEqual(proof.effective_address(data, 0xa8aa, False), 0x2000bed5)
        self.assertEqual(proof.effective_address(data, 0xa8b8, True), 0x2000bed5)

    def test_mutated_firmware_rejected(self):
        data = bytearray(proof.BIN.read_bytes())
        data[0xa7e2 - 0x8000] ^= 1
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            proof.verify(data)

    def test_each_instruction_byte_is_checked(self):
        original = proof.BIN.read_bytes()
        for pc, raw in proof.SEGMENTS.items():
            for index in range(len(bytes.fromhex(raw))):
                with self.subTest(pc=hex(pc), index=index):
                    data = bytearray(original)
                    data[pc - 0x8000 + index] ^= 1
                    with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                        proof.check_segments(data)

    def test_branch_decoder_rejects_nonbranches(self):
        data = bytearray(proof.BIN.read_bytes())
        data[0xa84c - 0x8000] = 0
        with self.assertRaisesRegex(ValueError, 'not a branch'):
            proof.branch(data, 0xa84c)
        data[0xa7f0 - 0x8000 + 1] = 0
        with self.assertRaisesRegex(ValueError, 'not compressed beqz'):
            proof.compressed_zero_branch(data, 0xa7f0)

    def test_local_interpretation_exhaustive_byte_inputs(self):
        data = proof.BIN.read_bytes()
        for s0 in range(256):
            for s1 in range(256):
                for bed4 in (0, 1, 2):
                    for bed5 in (0, 1, 255):
                        observed = emulate.run(data, s0, s1, bed4, bed5)
                        expected = ((0x2000bed5, 1) if bed4 == 0 and s1 in (1, 2)
                                    and s0 not in (1, 2) and bed5 != 1 else None)
                        if observed != expected:
                            self.fail(f'{s0=}, {s1=}, {bed4=}, {bed5=}: {observed!r} != {expected!r}')

    def test_truncation_rejected(self):
        with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
            proof.check_segments(proof.BIN.read_bytes()[:0xa8bc - 0x8000])

if __name__ == '__main__':
    unittest.main()
