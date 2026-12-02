"""Offline finite-domain consequences of the pinned original SPI windows; no hardware."""
import hashlib
import unittest
from pathlib import Path

IMAGE = Path(__file__).resolve().parents[2] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
WINDOWS = {
    (0x16896, 72): '654d0f600794c1548c617d0f476ca4f0fa5aaf780f49be7c328b3df69e8878dc',
    (0x16994, 72): '0949ef0357f5c7543bc480b214103d78880ccba36a0551e0cb8cfb1edab2d538',
    (0x16e0c, 124): '25f275f34ebedf790263a15965d0ffbcaaf025ffc8360dfa710b7f06d63daca9',
}


def check_window(data, digest):
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError('instruction window mismatch')


def returned(value, timeout):
    return 0 if timeout else value


def accepts(third):
    return third & 0xe0 == 0x80


class Checks(unittest.TestCase):
    def test_windows_and_negative_controls(self):
        with IMAGE.open('rb') as f:
            for (address, size), digest in WINDOWS.items():
                f.seek(address - 0x8000)
                data = f.read(size)
                check_window(data, digest)
                for bad in (data[:-1], bytes([data[0] ^ 1]) + data[1:]):
                    with self.subTest(address=hex(address)), self.assertRaises(ValueError):
                        check_window(bad, digest)

    def test_exhaustive_third_byte(self):
        accepted = [x for x in range(256) if accepts(x)]
        self.assertEqual(accepted, list(range(0x80, 0xa0)))
        self.assertFalse(accepts(returned(0x80, True)))
        self.assertEqual(returned(0, False), returned(0x80, True))

    def test_earlier_timeout_not_observable_in_return_value_model(self):
        # Wrapper exposes only the third transfer's byte. This is not an SPI simulation.
        for first_timeout in (False, True):
            for second_timeout in (False, True):
                for third in range(256):
                    result = (returned(3, first_timeout), returned(0x12, second_timeout), returned(third, False))[2]
                    self.assertEqual(accepts(result), 0x80 <= third <= 0x9f)


if __name__ == '__main__':
    unittest.main(verbosity=2)
