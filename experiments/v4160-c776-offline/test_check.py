import hashlib
import unittest
from unittest.mock import patch
import check


class StaticCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = check.IMAGE.read_bytes()

    def test_original(self):
        self.assertEqual(check.inspect(self.image), (0x2000c290, 0xc6a8))

    def test_full_identity_rejects_mutation_outside_window(self):
        image = bytearray(self.image)
        image[0] ^= 1
        with self.assertRaisesRegex(ValueError, 'image identity mismatch'):
            check.inspect(image)

    def test_window_rejects_all_single_byte_changes_even_with_new_digest(self):
        for i in range(len(check.WINDOW)):
            image = bytearray(self.image)
            image[check.START - 0x8000 + i] ^= 1
            with self.subTest(i=i), patch.object(check, 'DIGEST', hashlib.sha256(image).hexdigest()):
                with self.assertRaisesRegex(ValueError, 'instruction window mismatch'):
                    check.inspect(image)

    def test_handoff_immediates_change_decoded_values(self):
        for offset, mask, expected in ((28, 0x10, (0x2000c291, 0xc6a8)), (32, 4, (0x2000c290, 0xc6c8))):
            image = bytearray(self.image)
            image[check.START - 0x8000 + offset] ^= mask
            changed_window = bytes(image[check.START - 0x8000:check.START - 0x8000 + len(check.WINDOW)])
            with self.subTest(offset=offset), patch.object(check, 'DIGEST', hashlib.sha256(image).hexdigest()), patch.object(check, 'WINDOW', changed_window):
                self.assertEqual(check.inspect(image), expected)


if __name__ == '__main__':
    unittest.main()
