import subprocess
import unittest
from unittest import mock

import control


class StaticControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = control.image_bytes()
        cls.data = cls.image[control.START - 0x8000:control.END - 0x8000]
        cls.rows = control.disassemble(cls.data)

    def test_original(self):
        control.check_window(self.data, self.rows)
        self.assertEqual(len(control.verify()), len(control.EXPECTED))

    def test_each_actual_byte_mutation(self):
        for offset in range(len(self.data)):
            with self.subTest(offset=offset):
                changed = bytearray(self.data)
                changed[offset] ^= 1
                with self.assertRaisesRegex(ValueError, 'byte mismatch'):
                    control.check_window(changed, self.rows)

    def test_each_parsed_row_field_mutation(self):
        for pc, raw, mnemonic, operands in control.EXPECTED:
            for field in range(4):
                with self.subTest(pc=hex(pc), field=field):
                    rows = self.rows.copy()
                    row = list(rows[pc])
                    row[field] = row[field] + 1 if field == 0 else row[field] + '_bad'
                    rows[pc] = tuple(row)
                    with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                        control.check_window(self.data, rows)
            rows = self.rows.copy()
            rows[pc + 1] = rows.pop(pc)
            with self.subTest(pc=hex(pc), field='address'):
                with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                    control.check_window(self.data, rows)

    def test_missing_extra_and_bad_rows(self):
        rows = self.rows.copy(); del rows[control.START]
        with self.assertRaises(ValueError):
            control.check_window(self.data, rows)
        rows = self.rows.copy(); rows[control.END] = (2, '8280', 'ret', '')
        with self.assertRaises(ValueError):
            control.check_window(self.data, rows)
        for text in ('', 'garbage', '0xfa7c 4 83 ret',
                     '0xfa7c 2 8280 ret\n0xfa7c 2 8280 ret'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                control.parse(text)
        with self.assertRaises(ValueError):
            control.check_window(self.data[:-1], self.rows)

    def test_pinned_image_mutation(self):
        for image in (self.image[:-1], self.image[:10] + bytes([self.image[10] ^ 1]) + self.image[11:]):
            with mock.patch.object(control.IMAGE.__class__, 'read_bytes', return_value=image):
                with self.assertRaisesRegex(ValueError, 'image identity'):
                    control.image_bytes()

    def test_control_targets_and_mutations(self):
        edges = {0xfa82: 0xfac4, 0xfa88: 0xfad6, 0xfa98: 0xfaa4,
                 0xfaac: 0xfae2, 0xfac0: 0x12a08, 0xfad4: 0xfa8e,
                 0xfae0: 0xface, 0xfae2: 0xfac0}
        for pc, raw, mnemonic, operands in control.EXPECTED:
            if pc in edges:
                with self.subTest(pc=hex(pc)):
                    self.assertEqual(control.target(pc, raw, mnemonic), edges[pc])
                    rows = self.rows.copy()
                    width, data, op, args = rows[pc]
                    rows[pc] = (width, data, op, args.rsplit('0x', 1)[0] + '0x0')
                    with self.assertRaisesRegex(ValueError, 'instruction mismatch'):
                        control.check_window(self.data, rows)
        with self.assertRaises(ValueError):
            control.target(0, '0000', 'j')

    def test_tool_failures(self):
        for result in (subprocess.CompletedProcess([], 1, '', ''),
                       subprocess.CompletedProcess([], 0, '0xfa7c 2 8280 ret', 'warning'),
                       subprocess.CompletedProcess([], 0, '', '')):
            with mock.patch.object(control.subprocess, 'run', return_value=result):
                with self.assertRaises(ValueError):
                    control.disassemble(self.data)
        for error in (FileNotFoundError(), subprocess.TimeoutExpired('rasm2', 15)):
            with mock.patch.object(control.subprocess, 'run', side_effect=error):
                with self.assertRaisesRegex(ValueError, 'execution failed'):
                    control.disassemble(self.data)


if __name__ == '__main__':
    unittest.main()
