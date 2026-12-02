import struct
import unittest

from audit import AuditError, PC, audit


def jal(offset, rd=1):
    value = offset & 0x1fffff
    return (0x6f | rd << 7 | ((value >> 20) & 1) << 31 |
            ((value >> 1) & 0x3ff) << 21 | ((value >> 11) & 1) << 20 |
            ((value >> 12) & 0xff) << 12).to_bytes(4, 'little')


def elf(raw=None, sections=None):
    if raw is None:
        raw = jal(0x8a56 - PC)
    if sections is None:
        sections = [(1, 1, 6, PC, 0x100, 4, 0, 0, 2, 0)]
    names = b'\0.text\0.shstrtab\0'
    shoff = 0x140
    headers = [(0,) * 10] + sections + [(7, 3, 0, 0, 0x110, len(names), 0, 0, 1, 0)]
    data = bytearray(shoff + 40 * len(headers))
    ident = b'\x7fELF\x01\x01\x01' + bytes(9)
    struct.pack_into('<16sHHIIIIIHHHHHH', data, 0, ident, 2, 243, 1, 0, 0, shoff, 0, 52, 0, 0, 40, len(headers), len(headers)-1)
    data[0x100:0x100+len(raw)] = raw
    data[0x110:0x110+len(names)] = names
    for i, section in enumerate(headers):
        struct.pack_into('<10I', data, shoff + i * 40, *section)
    return bytes(data)


class AuditTests(unittest.TestCase):
    def test_valid(self):
        result = audit(elf())
        self.assertEqual(result['section_name'], '.text')
        self.assertEqual(result['section_address'], '0x14738')
        self.assertEqual(result['signed_offset'], 0x8a56 - PC)
        self.assertEqual(result['target'], '0x8a56')
        self.assertEqual(result['rd'], 1)
        self.assertEqual(len(result['sha256']), 64)

    def test_wrong_opcode(self):
        with self.assertRaisesRegex(AuditError, 'opcode'):
            audit(elf(b'\x13\x00\x00\x00'))

    def test_wrong_rd(self):
        with self.assertRaisesRegex(AuditError, 'rd'):
            audit(elf(jal(0x8a56 - PC, 2)))

    def test_wrong_immediate(self):
        with self.assertRaisesRegex(AuditError, 'immediate'):
            audit(elf(jal(0x8a58 - PC)))

    def test_cross_section(self):
        with self.assertRaises(AuditError):
            audit(elf(sections=[(1, 1, 6, PC, 0x100, 2, 0, 0, 2, 0),
                                (1, 1, 6, PC+2, 0x102, 2, 0, 0, 2, 0)]))

    def test_nobits(self):
        with self.assertRaisesRegex(AuditError, 'NOBITS'):
            audit(elf(sections=[(1, 8, 6, PC, 0x100, 4, 0, 0, 2, 0)]))

    def test_overlapping(self):
        section = (1, 1, 6, PC, 0x100, 4, 0, 0, 2, 0)
        for other in (section, (1, 1, 6, PC-2, 0x100, 4, 0, 0, 2, 0),
                      (1, 1, 6, PC+2, 0x100, 4, 0, 0, 2, 0)):
            with self.subTest(other=other), self.assertRaisesRegex(AuditError, 'overlapping'):
                audit(elf(sections=[section, other]))

    def test_empty_sections_do_not_overlap(self):
        section = (1, 1, 6, PC, 0x100, 4, 0, 0, 2, 0)
        for addr in (PC, PC + 2, PC + 4):
            with self.subTest(addr=addr):
                empty = (1, 1, 6, addr, 0x100, 0, 0, 0, 1, 0)
                self.assertEqual(audit(elf(sections=[section, empty]))['target'], '0x8a56')

    def test_non_progbits(self):
        for typ in (0, 3, 8):
            with self.subTest(typ=typ), self.assertRaisesRegex(AuditError, 'PROGBITS'):
                audit(elf(sections=[(1, typ, 6, PC, 0x100, 4, 0, 0, 2, 0)]))

    def test_compressed(self):
        with self.assertRaisesRegex(AuditError, 'compressed'):
            audit(elf(sections=[(1, 1, 0x806, PC, 0x100, 4, 0, 0, 2, 0)]))

    def test_alignment(self):
        for alignment in (0, 1, 2, 4):
            with self.subTest(alignment=alignment):
                self.assertEqual(audit(elf(sections=[(1, 1, 6, PC, 0x100, 4, 0, 0, alignment, 0)]))['target'], '0x8a56')
        for alignment in (3, 6):
            with self.subTest(alignment=alignment), self.assertRaisesRegex(AuditError, 'alignment'):
                audit(elf(sections=[(1, 1, 6, PC, 0x100, 4, 0, 0, alignment, 0)]))

    def test_missing_bytes(self):
        with self.assertRaisesRegex(AuditError, 'missing file bytes'):
            audit(elf(sections=[(1, 1, 6, PC, 0xfffffffe, 4, 0, 0, 2, 0)]))

    def test_non_executable(self):
        with self.assertRaises(AuditError):
            audit(elf(sections=[(1, 1, 2, PC, 0x100, 4, 0, 0, 2, 0)]))


if __name__ == '__main__':
    unittest.main()
