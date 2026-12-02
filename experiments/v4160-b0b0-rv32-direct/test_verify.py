import contextlib
import io
from pathlib import Path
import struct
import unittest
from unittest import mock

import verify


def elf(code=verify.OBSERVED):
    # Entire fixture is synthetic and never executed.
    data = bytearray(0x200)
    ident = b'\x7fELF\x01\x01\x01' + bytes(9)
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, ident, 2, 243, 1,
                     0xb0b0, 52, 0x100, 1, 52, 32, 1, 40, 3, 2)
    struct.pack_into('<8I', data, 52, 1, 0x80, 0xb0b0, 0xb0b0, 10, 10, 5, 1)
    data[0x80:0x8a] = code
    names = b'\0.text\0.shstrtab\0'
    data[0x90:0x90 + len(names)] = names
    struct.pack_into('<10I', data, 0x128, 1, 1, 6, 0xb0b0, 0x80, 10, 0, 0, 2, 0)
    struct.pack_into('<10I', data, 0x150, 7, 3, 0, 0, 0x90, len(names), 0, 0, 1, 0)
    return bytes(data)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = verify.BIN.read_bytes()
        cls.source = verify.SOURCE.read_bytes()
        cls.header = verify.HEADER.read_bytes()

    def test_reference_and_decoding(self):
        ref, got, r, g = verify.check(elf(), self.image, self.source, self.header)
        self.assertEqual(ref, verify.REF)
        self.assertNotEqual(ref, got)
        self.assertEqual((r['op'], r['base_reg'], r['source_reg'], r['address']), ('AUIPC', 15, 10, 0x2000beeb))
        self.assertEqual((g['op'], g['base_reg'], g['source_reg'], g['address']), ('LUI', 11, 10, 0x2000beeb))

    def test_cli_mismatch_and_missing(self):
        output = io.StringIO()
        files = {Path('fixture'): elf(), verify.BIN: self.image,
                 verify.SOURCE: self.source, verify.HEADER: self.header}
        with mock.patch.object(Path, 'read_bytes', autospec=True, side_effect=lambda p: files[p]):
            with contextlib.redirect_stdout(output):
                self.assertEqual(verify.main(['--elf', 'fixture']), 1)
        self.assertIn('MISMATCH', output.getvalue())
        self.assertNotIn('target bytes match', output.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(verify.main(['--elf', 'missing-never-created.elf']), 1)

    def test_bad_inputs(self):
        for image, source, header in [(self.image[:-1], self.source, self.header),
                                      (self.image[:100], self.source, self.header),
                                      (self.image, self.source + b' ', self.header),
                                      (self.image, self.source, self.header + b' ')]:
            with self.subTest(source=source == self.source, header=header == self.header, length=len(image)):
                with self.assertRaises(ValueError):
                    verify.reference(image, source, header)
        altered = bytearray(self.image)
        altered[verify.ADDR - 0x8000] ^= 1
        with self.assertRaises(ValueError):
            verify.reference(bytes(altered), self.source, self.header)
        # Bypass only the BIN digest to exercise the independent window guard.
        real_sha256 = verify.hashlib.sha256
        for bad in (bytes(altered), self.image[:verify.ADDR - 0x8000 + 9]):
            def digest(data):
                if data is bad:
                    return mock.Mock(hexdigest=lambda: verify.SHA)
                return real_sha256(data)
            with self.subTest(length=len(bad)), mock.patch.object(verify.hashlib, 'sha256', side_effect=digest):
                with self.assertRaisesRegex(ValueError, 'reference bytes or length mismatch'):
                    verify.reference(bad, self.source, self.header)

    def test_elf_mutations(self):
        cases = [(18, '<H', 3), (24, '<I', 0xb0b2), (32, '<I', 0xfffffff0), (36, '<I', 0),
                 (44, '<H', 0), (48, '<H', 9), (52 + 24, '<I', 4),
                 (52 + 16, '<I', 0xffffffff), (52 + 20, '<I', 9),
                 (0x128, '<I', 99), (0x128 + 8, '<I', 2),
                 (0x128 + 12, '<I', 0xb0b2), (0x128 + 16, '<I', 0x1ff),
                 (0x128 + 20, '<I', 11), (0x150 + 4, '<I', 1),
                 (0x150 + 16, '<I', 0x1ff), (0x150 + 20, '<I', 0xffffffff)]
        for off, fmt, value in cases:
            with self.subTest(offset=off, value=value):
                bad = bytearray(elf())
                struct.pack_into(fmt, bad, off, value)
                with self.assertRaises(ValueError):
                    verify.section(bytes(bad))
        for bad in (elf()[:40], elf()[:0x170], elf().replace(b'.text\0', b'.xxxx\0')):
            with self.assertRaises(ValueError):
                verify.section(bad)
        bad = bytearray(elf())
        struct.pack_into('<I', bad, 0x150, 1)  # duplicate .text
        with self.assertRaises(ValueError):
            verify.section(bad)

    def test_load_alignment(self):
        for align, error in ((3, 'invalid PT_LOAD alignment'),
                             (32, 'incongruent PT_LOAD alignment')):
            with self.subTest(align=align):
                bad = bytearray(elf())
                struct.pack_into('<I', bad, 52 + 28, align)
                with self.assertRaisesRegex(ValueError, error):
                    verify.section(bytes(bad))
        for align in (0, 1, 16):
            with self.subTest(valid_align=align):
                valid = bytearray(elf())
                struct.pack_into('<I', valid, 52 + 28, align)
                self.assertEqual(verify.section(bytes(valid)), verify.OBSERVED)

    def test_overlapping_loads(self):
        for segment in ((1, 0x80, 0xb0b0, 0xb0b0, 10, 10, 5, 1),
                        (1, 0x82, 0xb0b2, 0xb0b2, 4, 4, 4, 1),
                        (1, 0x80, 0xb0b0, 0xb0b0, 0, 10, 4, 1)):
            with self.subTest(segment=segment):
                bad = bytearray(elf())
                struct.pack_into('<H', bad, 44, 2)
                struct.pack_into('<8I', bad, 84, *segment)
                with self.assertRaises(ValueError):
                    verify.section(bytes(bad))

    def test_instruction_and_pin_mutations(self):
        for data in (verify.OBSERVED[:-1], bytes(10), verify.OBSERVED[:8] + b'\x00\x00'):
            with self.assertRaises(ValueError):
                verify.decode(data)
        for code in (verify.REF, bytes(10)):
            with self.assertRaises(ValueError):
                verify.check(elf(code), self.image, self.source, self.header)


if __name__ == '__main__':
    unittest.main()
