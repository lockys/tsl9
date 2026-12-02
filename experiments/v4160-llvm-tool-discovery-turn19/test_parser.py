import json
from pathlib import Path
import subprocess
import sys
import unittest

from readelf_parser import matches_expected, parse_relocations

# Fixed regression fixture reconstructed from the historical recorded fields;
# the original stdout was not preserved in this directory.
FIXTURE = """\
Relocation section '.rela.data.probe' at offset 0x94 contains 1 entries:
 Offset     Info    Type                Symbol Value  Symbol Name + Addend
00000000  00000101 R_RISCV_32             00000000   external_symbol + 7
"""


class ParserTests(unittest.TestCase):
    def test_expected(self):
        self.assertTrue(matches_expected(FIXTURE))

    def test_cross_line_type_mismatch(self):
        text = FIXTURE.replace('contains 1 entries:', 'contains 2 entries:').replace(
            'R_RISCV_32             00000000   external_symbol + 7',
            'R_RISCV_32             00000000   external_symbol + 8\n'
            '00000004  00000101 R_RISCV_32 00000000 other_symbol + 0')
        self.assertFalse(matches_expected(text))

    def test_cross_line_addend_mismatch(self):
        text = FIXTURE.replace('contains 1 entries:', 'contains 2 entries:').replace(
            'external_symbol + 7', 'external_symbol + 8\n'
            '00000004  00000102 R_RISCV_64 00000000 external_symbol + 7')
        self.assertFalse(matches_expected(text))

    def test_extra_empty_section(self):
        text = FIXTURE + """\
Relocation section '.rela.extra' at offset 0x100 contains 0 entries:
 Offset Info Type Symbol Value Symbol Name + Addend
"""
        sections, records = parse_relocations(text)
        self.assertEqual(sections, {'.rela.data.probe': 1, '.rela.extra': 0})
        self.assertEqual(len(records), 1)
        self.assertFalse(matches_expected(text))

    def test_info_type_consistency_and_retention(self):
        sections, records = parse_relocations(FIXTURE.replace('00000101', '00012301').replace(
            '00000000   external_symbol', '000000ab   external_symbol'))
        self.assertEqual(sections, {'.rela.data.probe': 1})
        self.assertEqual(records[0], ('.rela.data.probe', 0, 'R_RISCV_32',
                                     'external_symbol', 7, 0x12301, 0xab))
        for text in (FIXTURE.replace('00000101', '00000102'),
                     FIXTURE.replace('R_RISCV_32', 'R_RISCV_UNKNOWN')):
            with self.subTest(text=text), self.assertRaises(ValueError):
                matches_expected(text)
        self.assertEqual(parse_relocations(FIXTURE.replace('00000101', '00000102').replace(
            'R_RISCV_32', 'R_RISCV_64'))[1][0][2], 'R_RISCV_64')

    def test_wrong_section(self):
        self.assertFalse(matches_expected(FIXTURE.replace('.rela.data.probe', '.rela.other')))

    def test_malformed_and_count(self):
        for text in (FIXTURE.replace('contains 1', 'contains 2'),
                     FIXTURE + 'garbage\n', FIXTURE.replace('+ 7', '+ 7 trailing'),
                     FIXTURE.replace('00000101', 'not-hex'), '', FIXTURE + FIXTURE):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_relocations(text)

    def test_cli_disabled(self):
        result = subprocess.run([sys.executable, str(Path(__file__).with_name('verify.py'))],
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIs(json.loads(result.stdout)['probe_passed'], False)
        self.assertIs(json.loads(result.stdout)['passed'], False)


if __name__ == '__main__':
    unittest.main()
