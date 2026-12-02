import contextlib
import io
import json
import unittest
from unittest.mock import patch
import verify as v

class Tests(unittest.TestCase):
    def test_actual(self):
        self.assertEqual(v.verify(), [])
        self.assertEqual(v.decode(v.RAW), v.EXPECTED)

    def test_all_real_code_bits_guard(self):
        code = v.PATHS[0].read_bytes()[0x146c6-0x8000:0x146e4-0x8000]
        for i in range(len(code)*8):
            with self.subTest(bit=i):
                changed = bytearray(code); changed[i//8] ^= 1 << (i%8)
                with self.assertRaises(ValueError): v.guard_raw(bytes(changed))

    def test_source_and_candidate_negatives(self):
        source = v.PATHS[1].read_bytes()
        for old, new in [(b'c.lwsp a5, 68(sp)', b'c.lwsp a5, 64(sp)'), (b'c.swsp a0, 72(sp)', b'c.swsp a0, 68(sp)'), (b'jal ra, tsl9_dispatch21_leaf_d322', b'jal ra, wrong')]:
            with self.subTest(old=old):
                self.assertIn(old, source)
                with self.assertRaises(ValueError): v.guard_source(source.replace(old,new,1))
                with self.assertRaises(ValueError): v.pin(source.replace(old,new,1),1)
        candidate = v.PATHS[2].read_bytes()
        for old,new in [(b'0xffffff80',b'0xffffff81'), (b'frame[75]', b'frame[74]'), (b'x10, x14, x15', b'x10, x14, x14')]:
            with self.subTest(old=old):
                self.assertIn(old,candidate)
                with self.assertRaises(ValueError): v.pin(candidate.replace(old,new,1),2)

    def test_pre_post_each_independently(self):
        class Input:
            def __init__(self, data, bad): self.data, self.bad, self.calls = data, bad, 0
            def read_bytes(self):
                self.calls += 1
                if self.calls == self.bad: return self.data + b'X'
                return self.data
        for index in range(3):
            for when in (1,2):
                with self.subTest(index=index, when=when):
                    paths = [Input(p.read_bytes(), when if i == index else 0) for i,p in enumerate(v.PATHS)]
                    errors = v.verify(paths)
                    self.assertTrue(any(e.startswith(('pre ' if when == 1 else 'post ') + str(index)) for e in errors))
                    self.assertEqual([p.calls for p in paths], [2,2,2])
        paths = [Input(p.read_bytes(), 0) for p in v.PATHS]
        self.assertTrue(v.verify(paths, True)); self.assertEqual([p.calls for p in paths], [2,2,2])

    def test_cli(self):
        for args in ([], ['--force'], ['--force-false'], ['--nonsense'], ['--force','--force']):
            with self.subTest(args=args):
                out = io.StringIO()
                with contextlib.redirect_stdout(out): self.assertEqual(v.main(args), 1)
                self.assertFalse(json.loads(out.getvalue())['passed'])
        with patch.object(v,'verify',return_value=['failure']):
            out = io.StringIO()
            with contextlib.redirect_stdout(out): self.assertEqual(v.main([]),1)
            self.assertFalse(json.loads(out.getvalue())['static_checks_passed'])

if __name__ == '__main__': unittest.main()
