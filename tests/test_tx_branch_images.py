import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / 'scripts/verify-tx-branch-images.py'
spec = importlib.util.spec_from_file_location('tx_branch_images', PATH)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class BranchImagesTest(unittest.TestCase):
    def test_decode_and_mutations(self):
        m.check_branches(m.REF_BYTES, m.CAND_BYTES)
        for side in (0, 1):
            # Both register fields, opcode, condition and branch displacement.
            for bit in (15, 20, 2, 12, 8, 31):
                pair = [m.REF_BYTES, m.CAND_BYTES]
                pair[side] = (int.from_bytes(pair[side], 'little') ^ (1 << bit)).to_bytes(4, 'little')
                with self.subTest(side=side, bit=bit), self.assertRaises(ValueError):
                    m.check_branches(*pair)
        # Negative B-type displacement sign extension.
        self.assertEqual(m.decode(bytes.fromhex('e36e85fe'))[3], m.PC - 4)

    def test_image_hash_and_bytes(self):
        images = []
        for branch in (m.REF_BYTES, m.CAND_BYTES):
            data = bytearray(m.SIZE)
            data[m.PC-m.BASE:m.PC-m.BASE+4] = branch
            images.append(data)
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / str(i) for i in range(2)]
            for p, data in zip(paths, images):
                p.write_bytes(data)
            hashes = [hashlib.sha256(data).hexdigest() for data in images]
            with patch.object(m, 'REF_SHA', hashes[0]), patch.object(m, 'CAND_SHA', hashes[1]):
                self.assertTrue(m.verify(*paths)['passed'])
                for i in range(2):
                    changed = bytearray(images[i]); changed[0] ^= 1
                    paths[i].write_bytes(changed)
                    with self.assertRaises(ValueError):
                        m.verify(*paths)
                    paths[i].write_bytes(images[i])


if __name__ == '__main__':
    unittest.main()
