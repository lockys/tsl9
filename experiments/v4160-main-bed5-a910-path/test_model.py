import unittest
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location('model', Path(__file__).with_name('model.py'))
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)

class TestModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = model.IMAGE.read_bytes()

    def test_identity_and_windows(self):
        self.assertTrue(model.check(self.data))
        bad = bytearray(self.data); bad[0] ^= 1
        with self.assertRaises(ValueError): model.check(bad)
        with self.assertRaises(ValueError): model.check(self.data[:-1])

    def test_every_window_bit(self):
        for pc, window in model.WINDOWS.items():
            for i in range(len(window)):
                for bit in range(8):
                    bad = bytearray(self.data); bad[pc-model.BASE+i] ^= 1 << bit
                    with self.assertRaises(ValueError, msg=f'{pc+i:x} bit {bit}'):
                        model.check(bad, identity=False)

    def test_field_decoders(self):
        with self.assertRaises(ValueError): model.branch(0, 0)
        with self.assertRaises(ValueError): model.cb(0, 0)
        pc = 0xa8f4; off = pc-model.BASE
        w = int.from_bytes(self.data[off:off+4], 'little')
        baseline = model.branch(w, pc)
        for bit in (7,8,12,15,20,25,31):
            self.assertNotEqual(model.branch(w ^ (1 << bit), pc), baseline)

    def test_predicate_boundaries(self):
        p = model.selected_path
        for x in (1, 7):
            for a3 in (0, 1, 0x101):
                for a4 in (0, 1, 0xffffff01):
                    for old in (0, 2, 4, 255):
                        self.assertTrue(p(0,a3,a4,x,old))
        for args in ((1,0,0,1,0),(2,0,0,1,0),(0,2,0,1,0),
                     (0,0,2,1,0),(0,0,0,0,0),(0,0,0,2,0),
                     (0,0,0,6,0),(0,0,0,8,0),(0,0,0,1,3)):
            self.assertFalse(p(*args), args)
        for args in ((-1,0,0,1,0),(0,0,0,256,0),(0,0,0,1,-1)):
            with self.assertRaises(ValueError): p(*args)

if __name__ == '__main__': unittest.main()
