#!/usr/bin/env python3
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('eight', HERE / 'probe.py')
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


class Preparation(unittest.TestCase):
    def test_source_guards(self):
        raw = (p.BASE / p.SOURCE).read_bytes()
        self.assertEqual(raw.count(p.OLD), 1)
        self.assertEqual(p.transform(raw), raw.replace(p.OLD, p.NEW, 1))
        with self.assertRaisesRegex(ValueError, '^source hash$'):
            p.transform(raw + b' ')
        for altered in (raw.replace(p.OLD, b''), raw + p.OLD):
            with mock.patch.object(p, 'SOURCE_PIN', p.sha(altered)):
                with self.assertRaisesRegex(ValueError, '^unique exact asm block$'):
                    p.transform(altered)

    def test_fresh_fail_closed(self):
        with tempfile.TemporaryDirectory(dir=HERE, prefix='test-') as tmp:
            # The actual output must be a new direct child, not the temporary directory itself.
            out = HERE / (Path(tmp).name + '-out')
            try:
                # Explicitly omit -B and PYTHONDONTWRITEBYTECODE: the imported old
                # module must not create or rewrite its bytecode cache.
                import os
                env = os.environ.copy()
                env.pop('PYTHONDONTWRITEBYTECODE', None)
                cache = p.PREVIOUS / '__pycache__'
                def cache_snapshot():
                    return {x.name: (x.read_bytes(), x.stat().st_mtime_ns) for x in cache.iterdir() if x.is_file()} if cache.exists() else None
                before = cache_snapshot()
                cmd = [sys.executable] + ['-O'] * sys.flags.optimize + [str(HERE / 'probe.py'), '--out', str(out)]
                run = subprocess.run(cmd, capture_output=True, text=True, env=env)
                self.assertEqual(before, cache_snapshot())
                self.assertEqual(run.returncode, 1, run.stderr)
                report = json.loads(run.stdout)
                self.assertFalse(report['passed'])
                self.assertEqual(report, json.loads((out / 'failure.json').read_text(encoding='utf-8')))
                self.assertEqual(report['python_optimize'], sys.flags.optimize)
                self.assertEqual((out / 'tree' / p.SOURCE).read_bytes(), p.transform((p.BASE / p.SOURCE).read_bytes()))
                self.assertEqual((out / 'tree' / p.LEAF_PATH).read_bytes(), p.LEAF)
                with self.assertRaisesRegex(ValueError, '^new direct-child output required$'):
                    p.prepare(out)
            finally:
                if out.exists():
                    import shutil
                    shutil.rmtree(out)


if __name__ == '__main__':
    unittest.main()
