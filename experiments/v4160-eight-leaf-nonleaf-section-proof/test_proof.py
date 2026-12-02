import importlib.util
import struct
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('proof', Path(__file__).with_name('proof.py'))
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Mutations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ELF, cls.objects = p.load()

    def test_all_pairs_and_exact_guards(self):
        for name in p.PINS['seven']:
            with self.subTest(pair=name):
                old, new = self.objects['seven', name], self.objects['eight', name]
                p.compare(old, new, self.ELF)
                class Memory:
                    def read_bytes(self): return new
                e = self.ELF(Memory())
                s = next(s for s in e.sections if s['flags'] & 6 == 6 and s['size'] and s['name'] != p.TARGET)
                target = next(s for s in e.sections if s['name'] == p.TARGET)
                shoff = struct.unpack_from('<I', new, 32)[0]
                for mutation in ('byte', 'flags', 'duplicate', 'missing', 'target', 'pin', 'bounds'):
                    with self.subTest(mutation=mutation):
                        data = bytearray(new)
                        if mutation == 'byte':
                            data[s['offset']] ^= 1
                            reason = 'nonleaf section mismatch: ' + s['name']
                        elif mutation == 'flags':
                            struct.pack_into('<I', data, shoff + s['index'] * 40 + 8, s['flags'] ^ 1)
                            reason = 'nonleaf section mismatch: ' + s['name']
                        elif mutation == 'duplicate':
                            struct.pack_into('<I', data, shoff + s['index'] * 40, target['name_offset'])
                            reason = 'duplicate section: ' + p.TARGET
                        elif mutation == 'missing':
                            struct.pack_into('<I', data, shoff + s['index'] * 40 + 8, s['flags'] & ~4)
                            reason = 'nonleaf section keys'
                        elif mutation == 'target':
                            data[target['offset']] ^= 1
                            reason = 'target eight policy'
                        elif mutation == 'bounds':
                            struct.pack_into('<I', data, shoff + s['index'] * 40 + 16, len(data))
                            reason = 'bounded section bytes'
                        else:
                            data[0] ^= 1
                            reason = 'pin: eight/' + name
                        with self.assertRaises(ValueError) as caught:
                            if mutation == 'pin':
                                p.pinned(data, p.PINS['eight'][name], 'eight/' + name)
                            else:
                                p.compare(old, bytes(data), self.ELF)
                        self.assertEqual(str(caught.exception), reason)


if __name__ == '__main__':
    unittest.main()
