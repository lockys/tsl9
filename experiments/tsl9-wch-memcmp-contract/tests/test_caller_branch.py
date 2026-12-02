"""Pure conditional model of the version-gate caller; no target execution."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VERIFIER = ROOT / 'experiments/tsl9-original-APP-library-binding/check-version-gate.py'
APP = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
LITERAL = b'CH32V20x_BLE_LIB_V1.3'


def caller_model(marker, literal):
    # Candidate mc_compare returns 1 for equality, 0 for mismatch, not memcmp.
    result = int(marker[:21] == literal[:21])
    return result, 0x19A0A if result != 0 else 0x19A08


class CallerBranchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reuse the source verifier for the fixed caller and comparator windows.
        subprocess.run([sys.executable, str(VERIFIER)], check=True)
        with APP.open('rb') as stream:
            stream.seek(0x1AB1C - 0x8000)
            cls.literal = stream.read(21)
        if cls.literal != LITERAL:
            raise AssertionError('Original 21-byte version literal changed')

    def test_equal_returns_one_and_branches_forward(self):
        self.assertEqual(caller_model(self.literal, self.literal), (1, 0x19A0A))

    def test_mismatch_returns_zero_and_branches_to_loop(self):
        marker = self.literal[:20] + b'4'
        self.assertEqual(caller_model(marker, self.literal), (0, 0x19A08))


if __name__ == '__main__':
    unittest.main()
