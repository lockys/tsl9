import importlib.util
import pathlib
import sys
import tempfile
import time
import unittest

spec = importlib.util.spec_from_file_location('diagnostic', pathlib.Path(__file__).with_name('diagnostic.py'))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)

class DiagnosticTests(unittest.TestCase):
    def test_comparison_failures(self):
        a={'target':(1,), 'one':(2,), 'two':(3,)}
        b={'one':(2,), 'two':(3,)}
        self.assertEqual(len(d.compare(a,b,'target',2)),2)
        for changed, message in [({'one':(9,), 'two':(3,)}, 'changed'),
                                 ({'one':(2,)}, 'count'),
                                 ({'one':(2,), 'other':(3,)}, 'missing or unexpected'),
                                 ({}, 'count')]:
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError,message):
                d.compare(a,changed,'target',2)
        with self.assertRaisesRegex(ValueError,'count'):
            d.compare({'target':(1,)},{},'target')
    def test_hash_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'split.c'; p.write_bytes(b'first'); h=d.sha(p)
            d.check_hash(p,h); p.write_bytes(b'second')
            with self.assertRaisesRegex(ValueError,'input changed'): d.check_hash(p,h)
    def test_pinned_helper_and_split(self):
        prior=d.load()
        source=d.owner.read_bytes()
        d.check_hash(d.owner,d.pins[d.owner])
        split=prior.transform(source,source).replace(b'extern "C"\n#endif\nextern uint32_t', b'extern "C"\n#else\nextern\n#endif\nuint32_t')
        with tempfile.TemporaryDirectory() as tmp:
            helper=pathlib.Path(tmp)/'helper.py'
            helper.write_bytes(d.helper.read_bytes()+b'\nraise RuntimeError("executed")\n')
            with self.assertRaisesRegex(ValueError,'helper changed'): d.load(helper)
            output=pathlib.Path(tmp)/'split.c'; output.write_bytes(split)
            d.check_hash(output,d.split_hash)
            output.write_bytes(split+b'\n')
            with self.assertRaisesRegex(ValueError,'input changed'): d.check_hash(output,d.split_hash)
    def test_stdin_eof(self):
        d.bounded_run([sys.executable,'-c','import sys; sys.exit(0 if sys.stdin.buffer.read()==b"" else 1)'],timeout=5)
    def test_output_bounds_and_timeout(self):
        for stream in ('stdout','stderr'):
            with self.subTest(stream=stream), self.assertRaisesRegex(ValueError,'output limit'):
                d.bounded_run([sys.executable,'-c',f'import sys; sys.{stream}.write("x"*100000); sys.{stream}.flush()'],timeout=5,limit=1000)
        for stream in ('stdout','stderr'):
            start=time.monotonic()
            with self.subTest(stream=stream), self.assertRaisesRegex(ValueError,'output limit'):
                d.bounded_run([sys.executable,'-c',f'import sys,time; sys.{stream}.buffer.write(b"x"*1001); sys.{stream}.flush(); time.sleep(10)'],timeout=6,limit=1000)
            self.assertLess(time.monotonic()-start,4)
        start=time.monotonic()
        with self.assertRaisesRegex(ValueError,'timeout'):
            d.bounded_run([sys.executable,'-c','import time; time.sleep(10)'],timeout=0.2)
        self.assertLess(time.monotonic()-start,4)

if __name__=='__main__': unittest.main()
