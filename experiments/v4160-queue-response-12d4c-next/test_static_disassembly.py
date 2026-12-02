"""External static disassembly cross-check, not a CPU execution test."""
import os
import re
import subprocess
import unittest

import model

RASM2 = os.environ.get('TSL9_RASM2', r'C:\Users\locky\Tools\radare2\bin\rasm2.exe')
ROWS = (
    (0x12d4c,'0347e100','lbu a4, 14(sp)'),
    (0x12d50,'93075005','li a5, 85'),
    (0x12d54,'e31df7f8','bne a4, a5, 0x12cee'),
    (0x12d58,'83a7c904','lw a5, 76(s3)'),
    (0x12d5c,'4808','addi a0, sp, 20'),
    (0x12d5e,'3146','li a2, 12'),
    (0x12d60,'2c00','addi a1, sp, 8'),
    (0x12d62,'8297','jalr a5'),
    (0x12d64,'93076005','li a5, 86'),
    (0x12d68,'4808','addi a0, sp, 20'),
    (0x12d6a,'230df100','sb a5, 26(sp)'),
    (0x12d6e,'a30f0100','sb zero, 31(sp)'),
    (0x12d72,'eff07fc9','jal ra, 0x12a08'),
)


def disassemble(pc, code):
    text = subprocess.check_output([RASM2, '-a', 'riscv', '-b', '32', '-s', hex(pc), '-D', code.hex()], text=True)
    lines = text.strip().splitlines()
    if len(lines) != 1:
        raise ValueError('expected exactly one instruction')
    match = re.fullmatch(r'\s*0x([0-9a-fA-F]+)\s+(\d+)\s+([0-9a-fA-F]+)\s+(.+?)\s*', lines[0])
    if not match:
        raise ValueError('unexpected rasm2 output: ' + lines[0])
    addr, size, encoded, mnemonic = match.groups()
    if int(addr, 16) != pc or int(size) != len(code) or encoded.lower() != code.hex():
        raise ValueError('disassembly address, width, or bytes mismatch')
    return mnemonic


class StaticDisassemblyTests(unittest.TestCase):
    def test_original_window(self):
        image = model.BIN.read_bytes()
        model.verify(image)
        self.assertEqual(b''.join(bytes.fromhex(row[1]) for row in ROWS), model.SELECTED)
        for pc, encoded, expected in ROWS:
            with self.subTest(pc=hex(pc)):
                code = image[pc-model.BASE:pc-model.BASE+len(bytes.fromhex(encoded))]
                self.assertEqual(disassemble(pc, code), expected)

    def test_mutated_immediates_do_not_match_original(self):
        # Flip immediate fields in li a5,86 and sb a5,26(sp).
        for pc, encoded, expected, mask in ((0x12d64,'93076005','li a5, 86',0x00100000),
                                           (0x12d6a,'230df100','sb a5, 26(sp)',0x00000080)):
            with self.subTest(pc=hex(pc)):
                code = (int.from_bytes(bytes.fromhex(encoded), 'little') ^ mask).to_bytes(4, 'little')
                self.assertNotEqual(disassemble(pc, code), expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
