#!/usr/bin/env python3
import os
from pathlib import Path
import runpy
import subprocess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
trial = runpy.run_path(str(HERE / 'trial.py'))

class TrialTest(unittest.TestCase):
    def test_source_integrity_negative_control(self):
        data = trial['SOURCE'].read_bytes()
        trial['check_source'](data)
        with self.assertRaisesRegex(ValueError, 'source checksum mismatch'):
            trial['check_source'](data + b'\n')

    def test_trial_diagnostic_injection(self):
        text = trial['SOURCE'].read_text(encoding='utf-8').replace(trial['OLD'], trial['NEW'])
        declaration = 'REGION void tsl9_callback_table_block_90e0(void)'
        line = text[:text.index(declaration)].count('\n') + 1
        src = Path('trial.c')
        expected = f'{src}:{line}:13: error: Stack pointer required, but has been reserved.\n  {line} | {declaration}\n'
        cases = [
            ('unrelated', 'trial.c:1:1: error: syntax error\n', False),
            ('wrong function', expected.replace(declaration, 'REGION void other(void)'), False),
            ('wrong location', expected.replace(f':{line}:13:', f':{line+1}:13:'), False),
            ('extra error', expected+'trial.c:1:1: error: syntax error\n', False),
            ('expected', expected, True),
        ]
        for name, diagnostic, accepted in cases:
            with self.subTest(name=name):
                result = subprocess.CompletedProcess(['clang'], 1, '', diagnostic)
                with patch.object(subprocess, 'run', return_value=result):
                    if accepted:
                        self.assertFalse(trial['compile_trial'](['clang'], HERE, src, text))
                    else:
                        with self.assertRaisesRegex(RuntimeError, 'unexpected trial compiler failure'):
                            trial['compile_trial'](['clang'], HERE, src, text)
        with patch.object(subprocess, 'run', return_value=subprocess.CompletedProcess(['clang'], 0, '', '')):
            self.assertTrue(trial['compile_trial'](['clang'], HERE, src, text))

    def test_mutant_specific_bytes_and_relocations(self):
        section = '.text.tsl9_callback_table_block_90e0'
        original = bytes(0x22)+bytes.fromhex('23a40400')+bytes(4)
        changed = original[:0x22]+bytes.fromhex('88c4')+original[0x26:]
        reference = bytearray(0x110); reference[0xaf] = 0x94; reference[0xe8:0xec] = bytes.fromhex('23a40400')
        linked = bytearray(reference); linked[0xaf] = 0x93; linked[0xe8:0xec] = bytes.fromhex('88c40000')
        base = ({section: original}, [('reloc',)], bytes(reference), True)
        mutant = ({section: changed}, [('reloc',)], bytes(linked), True)
        trial['check_mutant'](base, mutant, bytes(reference))
        for altered in [({section: changed[:0x22]+b'xx'+changed[0x24:]}, mutant[1], mutant[2], True),
                        (mutant[0], [('different',)], mutant[2], True),
                        ({**mutant[0], '.unexpected': b'x'}, mutant[1], mutant[2], True)]:
            with self.assertRaises(ValueError): trial['check_mutant'](base, altered, bytes(reference))

    def test_real_compilation_both_python_modes(self):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                p = subprocess.run([sys.executable, *flags, str(HERE/'trial.py')], env=env, capture_output=True, text=True, timeout=120)
                self.assertEqual(p.returncode, 0, p.stdout+p.stderr)
                for lang in ('c', 'cpp'):
                    self.assertIn(lang+' original: all 20 sections linked exactly', p.stdout)
                    self.assertIn(lang+' negative REJECT', p.stdout)
                    self.assertTrue(lang+' trial REJECT' in p.stdout or lang+' trial ACCEPT' in p.stdout, p.stdout)

if __name__ == '__main__': unittest.main(verbosity=2)
