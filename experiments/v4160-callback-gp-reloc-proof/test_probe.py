import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import probe


class Relocations(unittest.TestCase):
    def test_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'leaves.c'
            src.write_bytes(probe.SOURCE.read_bytes())
            clang = probe.TOOLS / ('clang.exe' if os.name == 'nt' else 'clang')
            for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
                obj = Path(tmp) / 'test.o'
                subprocess.run([str(clang), '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-mrelax', '-msmall-data-limit=8', '-c', str(src), '-o', str(obj)], check=True, capture_output=True)
                original = obj.read_bytes()
                probe.verify(original)
                h = struct.unpack_from('<16sHHIIIIIHHHHHH', original)
                table = h[6]
                sections = [struct.unpack_from('<10I', original, table+40*i) for i in range(h[12])]
                names = original[sections[h[13]][4]:][:sections[h[13]][5]]
                def section(name):
                    return next(i for i, s in enumerate(sections) if names[s[0]:].split(b'\0', 1)[0] == name.encode())
                symidx = section('.symtab')
                syms = sections[symidx]
                st = sections[syms[6]]
                strings = original[st[4]:st[4]+st[5]]
                def symbol(name):
                    for i in range(syms[5]//16):
                        off = struct.unpack_from('<I', original, syms[4]+16*i)[0]
                        if strings[off:].split(b'\0', 1)[0] == name.encode():
                            return syms[4]+16*i
                    raise RuntimeError(name)
                def reject(offset, replacement, case, message):
                    mutated = bytearray(original)
                    mutated[offset:offset+len(replacement)] = replacement
                    with self.subTest(lang=lang, case=case):
                        with self.assertRaises(ValueError) as error:
                            probe.verify(mutated)
                        self.assertEqual(str(error.exception), message)
                def u32(n):
                    return struct.pack('<I', n)
                # Each mutation starts from the original object so earlier guards cannot
                # hide the boundary being exercised.
                reject(32, u32(len(original)), 'e_shoff past table', 'section table')
                reject(48, struct.pack('<H', 0xffff), 'e_shnum past file', 'section table')
                for label, idx in [('symtab', symidx), ('strtab', syms[6])]:
                    s = sections[idx]
                    reject(table+40*idx+16, u32(len(original)), (label, 'offset'), 'section bounds')
                    # Keep symtab size divisible by its entry size to reach contents().
                    size = ((len(original)-s[4])//16+1)*16 if label == 'symtab' else len(original)-s[4]+1
                    reject(table+40*idx+20, u32(size), (label, 'size'), 'section bounds')
                for leaf in probe.LEAVES:
                    li = section('.leaf_'+leaf)
                    ri = section('.rela.leaf_'+leaf)
                    r = sections[ri][4]
                    for j in range(4):
                        entry = r+12*j
                        offset, info, addend = struct.unpack_from('<IIi', original, entry)
                        reject(entry, u32(offset+2), (leaf, j, 'offset'), 'relocations')
                        reject(entry+4, u32(info ^ 1), (leaf, j, 'type'), 'relocations')
                        reject(entry+4, u32(info ^ 0x100), (leaf, j, 'symbol'), 'relocations')
                        reject(entry+8, u32(1), (leaf, j, 'addend'), 'relocations')
                        reject(entry, original[r+12*((j+1)%4):r+12*((j+1)%4)+12], (leaf, j, 'duplicate/missing'), 'relocations')
                    for field, value in [(8, 0), (24, 0), (28, 0), (36, 8)]:
                        reject(table+40*ri+field, u32(value), (leaf, 'rela section', field), 'relocation section owner')
                    for field, value in [(8, 7), (24, 1), (28, 1), (36, 1)]:
                        reject(table+40*li+field, u32(value), (leaf, 'leaf section', field), 'leaf section')
                    reject(sections[li][4], b'\x00', (leaf, 'bytes'), 'leaf bytes')
                    reject(symbol('leaf_'+leaf)+12, b'\x22', (leaf, 'binding'), 'symbol attributes leaf_'+leaf)
                    reject(symbol('witness_'+leaf)+13, b'\x00', (leaf, 'visibility'), 'symbol attributes witness_'+leaf)
                    reject(symbol('witness_'+leaf), u32(st[5]), (leaf, 'invalid name'), 'string offset')
                # Truncate the string table at a byte inside a symbol name. Section
                # names are checked first, so choose a prefix retaining all of them.
                name_ends = [s[0] + len(names[s[0]:].split(b'\0', 1)[0]) for s in sections]
                for i in range(1, syms[5]//16):
                    off = struct.unpack_from('<I', original, syms[4]+16*i)[0]
                    end = strings.find(b'\0', off)
                    if end > off and (syms[6] != h[13] or end > max(name_ends)):
                        reject(table+40*syms[6]+20, u32(end), 'unterminated symbol string', 'string terminator')
                        break
                else:
                    self.fail('no symbol string can be truncated after section names')
                for field, value in [(24, len(sections)), (24, symidx), (36, 8), (20, syms[5]-1)]:
                    reject(table+40*symidx+field, u32(value), ('symtab', field), 'symbol table')
                reject(table+40*symidx+28, u32(0), 'local boundary zero', 'symbol local boundary')
                reject(table+40*symidx+28, u32(syms[5]//16+1), 'local boundary past end', 'symbol local boundary')
                reject(table+40*symidx+28, u32(syms[7]+1), 'local boundary binding', 'symbol binding boundary')
                for field in (0, 4, 8, 12, 13, 14):
                    reject(syms[4]+field, b'\x01', ('null symbol', field), 'null symbol')

    def test_main_pin_and_argv(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'source.c'
            source.write_bytes(probe.SOURCE.read_bytes())
            real_run = subprocess.run
            commands = []
            def run(cmd, **kwargs):
                commands.append(cmd[:])
                self.assertEqual(Path(cmd[-3]).read_bytes(), source.read_bytes())
                self.assertNotEqual(Path(cmd[-3]).resolve(), probe.SOURCE.resolve())
                self.assertEqual(Path(cmd[-1]).parent, Path(cmd[-3]).parent)
                return real_run(cmd, **kwargs)
            with mock.patch.object(probe, 'SOURCE', source), mock.patch.object(sys, 'argv', ['probe.py']), mock.patch.object(probe.subprocess, 'run', side_effect=run), mock.patch.object(probe, 'verify', wraps=probe.verify) as verify:
                self.assertEqual(probe.main(), 1)
                self.assertEqual(verify.call_count, 2)
                for cmd, lang, std in zip(commands, ('c', 'c++'), ('c11', 'c++17')):
                    self.assertEqual(Path(cmd[0]).resolve(), (probe.TOOLS / ('clang.exe' if os.name == 'nt' else 'clang')).resolve())
                    self.assertEqual(cmd[1:-3], ['--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-mrelax', '-msmall-data-limit=8', '-c'])
                    self.assertEqual(cmd[-2], '-o')
                self.assertEqual(len(commands), 2)
                def corrupt(cmd, **kwargs):
                    result = run(cmd, **kwargs)
                    obj = Path(cmd[-1])
                    data = bytearray(obj.read_bytes())
                    data[0] = 0
                    obj.write_bytes(data)
                    return result
                with mock.patch.object(probe.subprocess, 'run', side_effect=corrupt):
                    with self.assertRaises(ValueError) as error:
                        probe.main()
                    self.assertEqual(str(error.exception), 'ELF32 RISC-V ET_REL')
                source.write_bytes(source.read_bytes() + b'\n')
                commands.clear()
                with self.assertRaises(ValueError) as error:
                    probe.main()
                self.assertEqual(str(error.exception), 'source pin')
                self.assertEqual(commands, [])

    def test_cli_fail_closed(self):
        for optimized in (False, True):
            cmd = [sys.executable, '-B'] + (['-O'] if optimized else []) + [str(Path(probe.__file__))]
            result = subprocess.run(cmd, capture_output=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn(b'FAIL CLOSED: mutation coverage and independent policy review incomplete', result.stderr)
            self.assertIn(b'c11: four ET_REL leaves and relocations checked', result.stdout)
            self.assertIn(b'c++17: four ET_REL leaves and relocations checked', result.stdout)


if __name__ == '__main__':
    unittest.main()
