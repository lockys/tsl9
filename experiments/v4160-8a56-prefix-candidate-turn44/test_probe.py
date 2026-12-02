import json
import subprocess
import sys
import unittest
from unittest import mock
import probe

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = (probe.ROOT / probe.BIN).read_bytes()
        cls.source = (probe.ROOT / probe.SRC).read_bytes()

    def test_real(self):
        self.assertTrue(probe.run()['static_checks_passed'])
        evidence = probe.validate(self.data, self.source)
        self.assertEqual(evidence['prefix']['fields'], ('addi', 15, 0, 1039))
        self.assertEqual(evidence['excluded_branch']['fields'], ('bltu', 15, 13, 274, 0x8b6c))

    def test_semantic_bits(self):
        # destination, source, immediate; branch comparison registers, funct3, displacement
        for offset, bit in [(0, 7), (0, 15), (0, 20), (4, 15), (4, 20), (4, 12), (4, 8)]:
            with self.subTest(offset=offset, bit=bit):
                data = bytearray(self.data)
                index = 0x8a56 - 0x8000 + offset + bit // 8
                data[index] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError):
                    probe.validate(data, self.source)

    def test_branch_funct3_6_to_7(self):
        data = bytearray(self.data)
        branch = 0x8a5a - 0x8000
        word = int.from_bytes(data[branch:branch + 4], 'little')
        self.assertEqual((word >> 12) & 7, 6)
        word ^= 1 << 12
        self.assertEqual((word >> 12) & 7, 7)
        data[branch:branch + 4] = word.to_bytes(4, 'little')
        with self.assertRaises(ValueError):
            probe.validate(data, self.source)

    def test_source_mutation(self):
        altered = self.source.replace(b'bltu a5, a3', b'bgeu a5, a3')
        self.assertNotEqual(altered, self.source)
        with self.assertRaises(ValueError):
            probe.validate(self.data, altered)

    def test_post_check_on_validation_failure(self):
        with mock.patch.object(probe, 'validate', side_effect=ValueError('failure')):
            result = probe.run()
        self.assertFalse(result['static_checks_passed'])
        self.assertEqual(result['pre'], result['post'])
        self.assertIn('failure', result['errors'])

    def test_cli(self):
        for args in ([], ['--unknown']):
            p = subprocess.run([sys.executable, '-B', str(probe.ROOT / 'experiments/v4160-8a56-prefix-candidate-turn44/probe.py'), *args], capture_output=True, text=True)
            self.assertEqual(p.returncode, 1)
            output = json.loads(p.stdout)
            self.assertFalse(output['passed'])
            self.assertEqual(output['static_checks_passed'], not args)
            self.assertEqual(output['pre'], output['post'])

if __name__ == '__main__':
    unittest.main()
