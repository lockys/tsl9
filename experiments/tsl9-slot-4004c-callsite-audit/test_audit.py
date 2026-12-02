import unittest
import audit


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = audit.IMAGE.read_bytes()

    def test_pinned_image(self):
        result = audit.audit(self.image)
        self.assertEqual(result['mapped_image'], ['0x8000', '0x1ac00'])
        self.assertEqual(result['reset_direct_jump']['target'], '0x40000')
        self.assertEqual(result['initializer']['initializer_source'], 0x1ab60)
        self.assertEqual(result['initializer']['initialized_bytes'], 128)
        self.assertEqual([x['indirect_load_address'] for x in result['callsites']], ['0x4004c'] * 2)

    def test_digest_rejects_mutation_and_truncation(self):
        mutated = bytearray(self.image)
        mutated[0x14b08 - audit.BASE] ^= 1
        for image in (mutated, self.image[:-1]):
            with self.assertRaisesRegex(ValueError, 'digest mismatch'):
                audit.audit(image)

    def test_witness_rejects_instruction_mutation_and_bounds(self):
        for pc, (expected, _) in audit.SITES.items():
            mutated = bytearray(self.image)
            mutated[pc - audit.BASE] ^= 1
            with self.assertRaisesRegex(ValueError, 'instruction witness mismatch'):
                audit.check_window(mutated, pc, expected)
            with self.assertRaisesRegex(ValueError, 'instruction witness mismatch'):
                audit.check_window(self.image[:pc - audit.BASE], pc, expected)


if __name__ == '__main__':
    unittest.main()
