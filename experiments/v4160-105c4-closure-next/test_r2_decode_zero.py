import hashlib
import subprocess
import unittest
from unittest.mock import patch
import r2_decode_zero as d
import continuous_zero as c
import test_continuous_zero as continuous_test

# Independently enumerated from the two modeled success paths, not d.EXPECTED.
PATH_PREFIX = ((0x10944, 2), (0x10946, 2), (0x10948, 2), (0x1094a, 2),
               (0x1094c, 4), (0x10950, 4), (0x10954, 2), (0x10956, 4),
               (0x1083c, 2), (0x1083e, 2), (0x10840, 2), (0x10842, 2),
               (0x10844, 2), (0x10846, 2), (0x105c4, 4), (0x105c8, 2),
               (0x105ca, 4), (0x105ce, 2), (0x10848, 2), (0x1084a, 2))
ZERO_TAIL = ((0x10866, 2), (0x10868, 2), (0x1086a, 2),
             (0x1086c, 2), (0x1086e, 2), (0x1095a, 2))


class R2DecodeZero(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = d.BIN.read_bytes()

    def test_real_tool(self):
        rows = d.verify(self.raw)
        fixed = PATH_PREFIX + ZERO_TAIL
        self.assertEqual([(pc, len(bytes.fromhex(blob))) for pc, blob, _ in rows], list(fixed))
        state = continuous_test.ContinuousZero().state
        for byte, expected, endpoint in ((0, fixed, 0x109bc), (4, PATH_PREFIX, 0x1084c)):
            with self.subTest(byte=byte):
                result = c.run(self.raw, *state(byte))
                self.assertEqual(result['pc'], endpoint)
                self.assertEqual([step[0] for step in result['steps']],
                                 [pc for pc, _ in expected])

    def test_image_identity(self):
        bad = bytearray(self.raw)
        bad[0] ^= 1
        with self.assertRaisesRegex(d.DecodeError, 'image identity'):
            d.verify(bad)
        with self.assertRaisesRegex(d.DecodeError, 'image identity'):
            d.verify(self.raw[:-1])

    def test_each_selected_byte_window_guard_after_rehash(self):
        for pc, size in PATH_PREFIX + ZERO_TAIL:
            for i in range(size):
                with self.subTest(pc=pc, i=i):
                    bad = bytearray(self.raw)
                    bad[pc - 0x8000 + i] ^= 1
                    # Only the test substitutes the digest; production remains pinned.
                    with patch.object(d, 'SHA256', hashlib.sha256(bad).hexdigest()):
                        with self.assertRaisesRegex(d.DecodeError, 'window identity'):
                            d.verify(bad)

    def test_wrong_decoding_and_probe_fail(self):
        real_decode = d.decode
        for pc, _, _ in d.EXPECTED:
            # Preserve capability probes, alter only the subsequent instruction.
            count = [0]
            def altered(blob, address, tool):
                count[0] += 1
                text = real_decode(blob, address, tool)
                return text + ', 1' if count[0] > 4 and address == pc else text
            with self.subTest(pc=pc), patch.object(d, 'decode', side_effect=altered):
                with self.assertRaisesRegex(d.DecodeError, 'instruction mismatch'):
                    d.verify(self.raw)
        with patch.object(d, 'decode', return_value='invalid'):
            with self.assertRaisesRegex(d.DecodeError, 'capability probe'):
                d.verify(self.raw)

    def test_external_errors_fail_closed(self):
        cases = [OSError('missing'), subprocess.TimeoutExpired('rasm2', 10),
                 subprocess.CompletedProcess([], 1, 'ret\n', ''),
                 subprocess.CompletedProcess([], 0, 'ret\n', 'warning'),
                 subprocess.CompletedProcess([], 0, '', ''),
                 subprocess.CompletedProcess([], 0, 'ret\nret\n', '')]
        for result in cases:
            with self.subTest(result=result), patch.object(d.subprocess, 'run') as run:
                if isinstance(result, Exception):
                    run.side_effect = result
                else:
                    run.return_value = result
                with self.assertRaises(d.DecodeError):
                    d.verify(self.raw)


if __name__ == '__main__':
    unittest.main()
