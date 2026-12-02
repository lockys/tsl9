import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import hashlib

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('tail', ROOT / 'scripts/verify-tx-tail-dataflow.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class TailTest(unittest.TestCase):
    def test_instruction_mutations_even_with_new_digest(self):
        m.check(m.EXPECTED)
        # Branch, copy load/store, checksum store, descriptor stores, pointer load,
        # indirect jump, address calculation and stack restore, on both sides.
        pcs = ((0x8b10, 0x8b56, 0x8b62, 0x8b16, 0x8b32, 0x8b36, 0x8b46, 0x8b50, 0x8b3a, 0x8b40),
               (0x8b10, 0x8b18, 0x8b24, 0x8b30, 0x8b4c, 0x8b50, 0x8b60, 0x8b6a, 0x8b54, 0x8b5a))
        for side in range(2):
            for pc in pcs[side]:
                pair = list(m.EXPECTED)
                altered = bytearray(pair[side]); altered[pc-m.LO] ^= 1
                pair[side] = bytes(altered)
                with self.subTest(side=side, pc=hex(pc)), self.assertRaises(ValueError):
                    m.check(pair)
            pair = list(m.EXPECTED); pair[side] = pair[side][:-1]
            with self.assertRaises(ValueError):
                m.check(pair)

    def test_image_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / str(i) for i in range(2)]
            images = []
            for p, window in zip(paths, m.EXPECTED):
                image = bytearray(m.SIZE)
                image[m.LO-m.BASE:m.HI-m.BASE] = window
                p.write_bytes(image); images.append(image)
            self.assertTrue(m.verify(paths)['passed'])
            for side in range(2):
                altered = bytearray(images[side]); altered[m.LO-m.BASE] ^= 1
                paths[side].write_bytes(altered)
                with self.assertRaises(ValueError): m.verify(paths)
                # A refreshed digest still cannot bypass the instruction checks.
                hashes = list(m.HASHES)
                hashes[side] = hashlib.sha256(altered[m.LO-m.BASE:m.HI-m.BASE]).hexdigest()
                with patch.object(m, 'HASHES', hashes), self.assertRaises(ValueError): m.verify(paths)
                paths[side].write_bytes(images[side][:-1])
                with self.assertRaises(ValueError): m.verify(paths)
                paths[side].write_bytes(images[side])


if __name__ == '__main__': unittest.main()
