import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('tx_loop_add', Path(__file__).resolve().parents[1] / 'scripts/verify-tx-loop-add.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class LoopAddTest(unittest.TestCase):
    def test_actual_encodings_and_mutations(self):
        m.check(*m.BYTES)
        for side in range(2):
            for bit in (2, 12, 25, 7, 15, 20):
                pair = list(m.BYTES)
                pair[side] = (int.from_bytes(pair[side], 'little') ^ (1 << bit)).to_bytes(4, 'little')
                with self.subTest(side=side, bit=bit), self.assertRaises(ValueError):
                    m.check(*pair)
            pair = list(m.BYTES)
            pair[side] = pair[side][:3]
            with self.assertRaises(ValueError):
                m.check(*pair)

    def test_window_and_size_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / str(i) for i in range(2)]
            images = []
            for pc, raw in zip(m.PCS, m.BYTES):
                data = bytearray(m.SIZE)
                data[pc-m.BASE:pc-m.BASE+4] = raw
                images.append(data)
            for p, data in zip(paths, images):
                p.write_bytes(data)
            hashes = tuple(hashlib.sha256(d[m.LO-m.BASE:m.HI-m.BASE]).hexdigest() for d in images)
            with patch.object(m, 'HASHES', hashes):
                self.assertTrue(m.verify(paths)['passed'])
                for i in range(2):
                    changed = bytearray(images[i]); changed[m.LO-m.BASE] ^= 1
                    paths[i].write_bytes(changed)
                    with self.assertRaises(ValueError):
                        m.verify(paths)
                    paths[i].write_bytes(images[i][:-1])
                    with self.assertRaises(ValueError):
                        m.verify(paths)
                    paths[i].write_bytes(images[i])


if __name__ == '__main__':
    unittest.main()
