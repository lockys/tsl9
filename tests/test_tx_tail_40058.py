import runpy
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
m = runpy.run_path(str(ROOT / 'scripts/verify-tx-tail-40058.py'))


class TailCandidateTest(unittest.TestCase):
    def test_pinned_inputs_and_mutations(self):
        inputs = [m[k].read_bytes() for k in ('APP', 'SDK', 'HEADER')]
        m['verify'](*inputs)
        for i, off, length in ((0, 0x17442-0x8000, len(m['RETRY'])),
                               (1, 0x58, 4), (1, 0x3728, len(m['BODY']))):
            for pos in range(off, off + length):
                altered = inputs.copy()
                data = bytearray(altered[i]); data[pos] ^= 1; altered[i] = bytes(data)
                with self.subTest(i=i, pos=pos), self.assertRaises(ValueError):
                    m['check_windows'](*altered)
        altered = inputs.copy(); altered[2] = altered[2].replace(m['DECL'], m['DECL'].replace(b'tmosTimer', b'tmosTimes'))
        with self.assertRaises(ValueError): m['check_windows'](*altered)
        for i in range(3):
            altered = inputs.copy(); data = bytearray(altered[i]); data[0] ^= 1; altered[i] = bytes(data)
            with self.assertRaises(ValueError): m['verify'](*altered)
            altered = inputs.copy(); altered[i] = altered[i][:-1]
            with self.assertRaises(ValueError): m['verify'](*altered)


if __name__ == '__main__': unittest.main()
