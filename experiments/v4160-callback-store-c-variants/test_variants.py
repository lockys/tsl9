#!/usr/bin/env python3
import contextlib
import io
import os
from pathlib import Path
import runpy
import subprocess
import sys
import unittest

HERE = Path(__file__).resolve().parent
v = runpy.run_path(str(HERE / 'variants.py'))

class Tests(unittest.TestCase):
    def test_diagnostic_negative_controls(self):
        src = Path('trial.c'); text = '\n' + v['DECL']; line = 2
        good = f'{src}:{line}:13: error: Stack pointer required, but has been reserved.\n  {line} | {v["DECL"]}\n'
        self.assertTrue(v['classify'](good, src, text, 'single-first'))
        ra = good.splitlines()[0].replace('Stack pointer', 'Return address register')
        helper = ra + '\n' + good.splitlines()[1] + '\n' + good.splitlines()[0] + '\n'
        self.assertTrue(v['classify'](helper, src, text, 'helper-call'))
        self.assertFalse(v['classify'](good, src, text, 'helper-call'))
        self.assertFalse(v['classify'](helper, src, text, 'single-first'))
        for bad in (good.replace('Stack pointer', 'Return address register'), good.replace(':2:13:', ':3:13:'), good.replace(v['DECL'], 'other'), good+'trial.c:1:1: error: extra\n', good.splitlines()[0]+'\nwrong excerpt\n'+good.splitlines()[1]+'\n'):
            self.assertFalse(v['classify'](bad, src, text, 'single-first'))
        self.assertFalse(v['classify'](helper.replace('Return address register', 'wrong'), src, text, 'helper-call'))
        self.assertFalse(v['classify'](helper.replace('Stack pointer', 'wrong'), src, text, 'helper-call'))

    def test_unexpected_compiler_failure_aborts(self):
        from unittest.mock import patch
        g = v['main'].__globals__
        real_run = subprocess.run
        def run(cmd, **kwargs):
            if any(str(x).endswith('single-first.c') for x in cmd):
                return subprocess.CompletedProcess(cmd, 1, '', 'bad.c:1:1: error: unexpected\n')
            return real_run(cmd, **kwargs)
        with patch.object(subprocess, 'run', side_effect=run), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, 'unexpected compiler failure'):
                g['main']()

    def test_real_success_and_mutant_pipeline(self):
        g = v['main'].__globals__
        variants = g['VARIANTS']
        old = dict(variants)
        variants.clear()
        variants.update({'surrogate': g['OLD'], 'mutant': g['OLD'].replace('sw zero, 8(s1)', 'sw a0, 8(s1)')})
        output = io.StringIO()
        try:
            with contextlib.redirect_stdout(output): g['main']()
        finally:
            variants.clear(); variants.update(old)
        out = output.getvalue()
        for mode in ('c', 'cpp'):
            for name, verdict in (('surrogate', 'ACCEPT'), ('mutant', 'REJECT')):
                start = out.index(f' {mode} {name} compile exit 0')
                end = out.find('\n\n ', start)
                part = out[start:end if end != -1 else None]
                self.assertIn('link exit 0', part)
                self.assertIn('all relocations equal: True', part)
                self.assertIn('linked layout valid: True', part)
                self.assertIn(verdict, part)
                if name == 'surrogate':
                    self.assertIn('selected executable sections changed: {}', part)
                    self.assertIn('BIN differences: []', part)
                else:
                    self.assertIn('.text.tsl9_callback_table_block_90e0', part)
                    self.assertIn('+0xaf:94>93', part)


    def test_comparison_mutations(self):
        base = ({'.text.a': b'abc'}, [('r',)], b'abc', True)
        self.assertEqual(v['compare'](base, base, b'abc'), ({}, True, [], True))
        for candidate in (({'.text.a': b'xbc'}, base[1], base[2], True),
                          ({**base[0], '.text.helper': b'x'}, base[1], base[2], True),
                          (base[0], [('other',)], base[2], True),
                          (base[0], base[1], b'abd', True),
                          (base[0], base[1], base[2], False)):
            changed, reloc, diff, layout = v['compare'](base, candidate, b'abc')
            self.assertTrue(changed or not reloc or diff or not layout)

    def test_real(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                p = subprocess.run([sys.executable, *flags, str(HERE/'variants.py')], capture_output=True, text=True, timeout=180, env=env)
                self.assertEqual(p.returncode, 0, p.stdout+p.stderr)
                for mode in ('c', 'cpp'):
                    self.assertIn(mode+' original: all 20 sections linked exactly', p.stdout)
                    self.assertIn(mode+' negative REJECT', p.stdout)
                    for name in v['VARIANTS']:
                        start = p.stdout.index(f' {mode} {name} compile exit ')
                        end = p.stdout.find('\n\n ', start)
                        part = p.stdout[start:end if end != -1 else None]
                        self.assertIn('compile exit 1', part)
                        self.assertIn('classification: '+('reserved-RA and reserved-SP exact' if name == 'helper-call' else 'reserved-SP exact'), part)
                        self.assertIn('Stack pointer required, but has been reserved.', part)
                        if name == 'helper-call': self.assertIn('Return address register required, but has been reserved.', part)

if __name__ == '__main__': unittest.main(verbosity=2)
