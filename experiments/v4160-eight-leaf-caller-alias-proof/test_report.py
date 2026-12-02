#!/usr/bin/env python3
"""Check the emitted evidence against the eight real ELF objects in both modes."""
import hashlib
import json
import struct
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class ReportTest(unittest.TestCase):
    def test_reports(self):
        for flags in ([], ['-O']):
            with self.subTest(flags=flags):
                run = subprocess.run([sys.executable, *flags, str(HERE / 'proof.py')], capture_output=True, text=True)
                self.assertEqual(run.returncode, 1, run.stderr)
                report = json.loads(run.stdout)
                self.assertFalse(report['passed'])
                self.assertTrue(report['bounded_checks_passed'], report.get('error'))
                self.assertEqual(report['python_optimize'], bool(flags))
                cases = {f'{version}/{variant}-{lang}' for version in ('seven', 'eight')
                         for variant in ('unplaced', 'candidate-aliases') for lang in ('c', 'cpp')}
                labels = ('instruction', 'offset', 'addend', 'type', 'binding', 'section',
                          'source_section_type', 'duplicate_table')
                self.assertEqual(set(report['cases']), cases)
                self.assertEqual(set(report['mutations']), {f'{case}/{label}' for case in cases for label in labels})
                for case in report['cases'].values():
                    data = (ROOT / case['object']['source']).read_bytes()
                    self.assertEqual(hashlib.sha256(data).hexdigest(), case['object']['sha256'])
                    header = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
                    shoff, shentsize, shnum = header[6], header[11], header[12]
                    self.assertEqual(shentsize, 40)
                    self.assertLessEqual(shoff + shentsize * shnum, len(data))
                    sections = [struct.unpack_from('<10I', data, shoff + i * shentsize) for i in range(shnum)]
                    ti, ri = case['symtab_index'], case['relocation_section_index']
                    self.assertLess(ti, shnum)
                    self.assertLess(ri, shnum)
                    tab, rel = sections[ti], sections[ri]
                    self.assertEqual(tab[1], 2)
                    self.assertEqual(rel[1], case['relocation_section_type'])
                    self.assertIn(rel[1], (4, 9))  # SHT_RELA / SHT_REL
                    size = 12 if rel[1] == 4 else 8
                    self.assertEqual(rel[9], size)
                    self.assertEqual(rel[6], ti)
                    self.assertLessEqual(tab[4] + tab[5], len(data))
                    self.assertLessEqual(rel[4] + rel[5], len(data))
                    target = case['target']
                    self.assertEqual(tab[9], 16)
                    self.assertLessEqual((target['symbol_index'] + 1) * 16, tab[5])
                    sym = struct.unpack_from('<IIIBBH', data, tab[4] + target['symbol_index'] * 16)
                    self.assertEqual(target['st_info'], sym[3])
                    self.assertEqual(target['shndx'], sym[5])
                    self.assertEqual(target['st_info'], (target['binding'] << 4) | target['type'])
                    entry = case['relocation_entry_index']
                    self.assertLessEqual((entry + 1) * size, rel[5])
                    offset = rel[4] + entry * size
                    self.assertEqual(case['relocation_entry_file_offset'], offset)
                    off, info = struct.unpack_from('<II', data, offset)
                    self.assertEqual(off, case['offset'])
                    self.assertEqual(info, case['r_info'])
                    self.assertEqual(info >> 8, case['r_sym'])
                    self.assertEqual(case['r_sym'], target['symbol_index'])
                    self.assertEqual(info & 255, case['type'])
                    if size == 12:
                        self.assertEqual(struct.unpack_from('<i', data, offset + 8)[0], case['addend'])
                    else:
                        self.assertIsNone(case['addend'])


if __name__ == '__main__':
    unittest.main()
