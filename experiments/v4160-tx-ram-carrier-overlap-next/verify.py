#!/usr/bin/env python3
"""Offline diagnostic only. Builds original C inputs into a temporary directory."""
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(os.environ.get('LLVM_BIN', r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin'))
CLANG = TOOLS / ('clang.exe' if os.name == 'nt' else 'clang')
LLD = TOOLS / ('ld.lld.exe' if os.name == 'nt' else 'ld.lld')
START = ROOT / 'experiments/tsl9-v4160-startup/src/startup.c'
TX = ROOT / 'src/native/tx_candidate/conditional_storage.c'


def check(condition, detail='verification failed'):
    if not condition:
        raise AssertionError(detail)


def run(args, ok=True):
    p = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if (p.returncode == 0) != ok:
        raise RuntimeError(f'{args}\nexit {p.returncode}\n{p.stdout}\n{p.stderr}')
    return p.stdout + p.stderr


class Elf:
    def __init__(self, path, kind):
        self.data = Path(path).read_bytes()
        d = self.data
        check(d[:6] == b'\x7fELF\x01\x01')
        check(struct.unpack_from('<HH', d, 16) == (kind, 243))
        shoff = struct.unpack_from('<I', d, 32)[0]
        entsize, count, strings = struct.unpack_from('<HHH', d, 46)
        check(entsize == 40)
        self.sh = [struct.unpack_from('<10I', d, shoff + i * entsize) for i in range(count)]
        names = self.raw(self.sh[strings])
        self.sections = {self.string(names, s[0]): (i, s) for i, s in enumerate(self.sh)}
        self.symbols = {}
        for s in self.sh:
            if s[1] == 2:
                names = self.raw(self.sh[s[6]])
                for off in range(s[4], s[4] + s[5], s[9]):
                    n, value, size, info, other, idx = struct.unpack_from('<IIIBBH', d, off)
                    name = self.string(names, n)
                    if name:
                        self.symbols[name] = (value, size, info, idx)

    @staticmethod
    def string(data, offset):
        return data[offset:data.index(b'\0', offset)].decode()

    def raw(self, section):
        return self.data[section[4]:section[4] + section[5]]

    def section(self, name, typ, size):
        idx, s = self.sections[name]
        check((s[1], s[5]) == (typ, size), (name, s))
        return idx, s

    def symbol(self, name, value, size, idx, info=0x11):
        sym = self.symbols[name]
        check(sym == (value, size, info, idx), (name, sym))


def validate_inputs(carrier, tx):
    for obj, allowed in ((carrier, {'.bss.tsl9v4160.ram', '.text.tsl9v4160.reset',
                                    '.rodata.tsl9v4160.initializer'}),
                         (tx, {'.bss.tsl9_tx_storage'})):
        unexpected = [name for name, (_, s) in obj.sections.items()
                      if s[2] & 2 and s[5] and name not in allowed]
        check(not unexpected, ('unexpected allocation', unexpected))
    ci, _ = carrier.section('.bss.tsl9v4160.ram', 8, 35160)
    ti, _ = tx.section('.bss.tsl9_tx_storage', 8, 2124)
    carrier.symbol('__tsl9v4160_ram', 0, 35160, ci)
    tx.symbol('__tsl9v4160_data_2000b18c', 0, 2124, ti)


def expect_rejected(action, expected):
    try:
        action()
    except AssertionError as exc:
        check(expected in str(exc), str(exc))
    else:
        raise AssertionError('mutant accepted: ' + expected)


def main():
    print(run([CLANG, '--version']).splitlines()[0])
    print(run([LLD, '--version']).strip())
    for path in (START, TX):
        print(f'{path.relative_to(ROOT)} sha256={hashlib.sha256(path.read_bytes()).hexdigest()}')
    source = START.read_text()
    initializer = source.split('const uint8_t __tsl9v4160_initializer[128] = {', 1)[1].split('};', 1)[0]
    init_bytes = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', initializer))
    code = source.split('__asm__(', 1)[1].split(');', 1)[0]
    code_bytes = b''.join(int(v, 16).to_bytes(int(n)//8, 'little') for n, v in re.findall(r'\.(2|4)byte (0x[0-9a-fA-F]+)', code) for n in [str(int(n)*8)])
    check(len(init_bytes) == 128 and len(code_bytes) == 138)
    with tempfile.TemporaryDirectory(prefix='tx-carrier-') as tmp:
        t = Path(tmp)
        for opt in ('normal', 'optimized'):
            flags = ['--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-builtin', '-fdata-sections', '-ffunction-sections', '-std=c11']
            if opt == 'optimized':
                flags += ['-O2']
            a, b = t / (opt + '-startup.o'), t / (opt + '-tx.o')
            for src, obj in ((START, a), (TX, b)):
                run([CLANG, *flags, '-c', src, '-o', obj])
            carrier, tx = Elf(a, 1), Elf(b, 1)
            validate_inputs(carrier, tx)
            # Mutate real compiled section headers, and compile a source mutant that
            # adds an unannotated allocation in the generic .bss section.
            for obj, section, field, value, expected in (
                    (a, '.bss.tsl9v4160.ram', 1, 1, '.bss.tsl9v4160.ram'),
                    (a, '.bss.tsl9v4160.ram', 5, 35159, '.bss.tsl9v4160.ram'),
                    (b, '.bss.tsl9_tx_storage', 1, 1, '.bss.tsl9_tx_storage'),
                    (b, '.bss.tsl9_tx_storage', 5, 2123, '.bss.tsl9_tx_storage')):
                elf = Elf(obj, 1)
                data = bytearray(elf.data)
                shoff = struct.unpack_from('<I', data, 32)[0]
                struct.pack_into('<I', data, shoff + elf.sections[section][0] * 40 + field * 4, value)
                mutant = t / (opt + '-mutant.o')
                mutant.write_bytes(data)
                pair = (Elf(mutant, 1), tx) if obj == a else (carrier, Elf(mutant, 1))
                expect_rejected(lambda: validate_inputs(*pair), expected)
            for obj, name in ((a, '__tsl9v4160_ram'), (b, '__tsl9v4160_data_2000b18c')):
                elf = Elf(obj, 1)
                symtab = next(s for s in elf.sh if s[1] == 2)
                names = elf.raw(elf.sh[symtab[6]])
                symoff = next(off for off in range(symtab[4], symtab[4] + symtab[5], symtab[9])
                              if elf.string(names, struct.unpack_from('<I', elf.data, off)[0]) == name)
                for field, fmt, value in ((8, '<I', 1), (12, '<B', 0x10), (12, '<B', 0x01)):
                    data = bytearray(elf.data)
                    struct.pack_into(fmt, data, symoff + field, value)
                    mutant = t / (opt + '-symbol.o')
                    mutant.write_bytes(data)
                    pair = (Elf(mutant, 1), tx) if obj == a else (carrier, Elf(mutant, 1))
                    expect_rejected(lambda: validate_inputs(*pair), name)
            mutant_src = t / (opt + '-extra.c')
            mutant_src.write_text(TX.read_text() + '\n__attribute__((section(".bss"), used)) int extra_allocation;\n')
            mutant = t / (opt + '-extra.o')
            run([CLANG, *flags, '-c', mutant_src, '-o', mutant])
            expect_rejected(lambda: validate_inputs(carrier, Elf(mutant, 1)), 'unexpected allocation')
            _, init = carrier.section('.rodata.tsl9v4160.initializer', 1, 128)
            _, text = carrier.section('.text.tsl9v4160.reset', 1, 138)
            check(carrier.raw(init) == init_bytes and carrier.raw(text) == code_bytes)
            print(f'{opt}: ET_REL RISC-V carrier NOBITS=35160 TX NOBITS=2124; actual reset bytes=138 initializer bytes=128 match source')
            # The diagnostic is intentionally not a firmware image: unrelated startup
            # code/data are discarded, including their unresolved dependencies.
            overlap = '''SECTIONS {
 .carrier 0x20004000 (NOLOAD) : { KEEP(*(.bss.tsl9v4160.ram)) }
 .tx 0x2000b18c (NOLOAD) : { KEEP(*(.bss.tsl9_tx_storage)) }
 /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.comment) *(.riscv.attributes) *(.llvm_addrsig) }
}'''
            script = t / 'overlap.ld'
            script.write_text(overlap)
            msg = run([LLD, '-T', script, '-o', t/'bad.elf', a, b], ok=False)
            for diagnostic in ('virtual address range overlaps', 'load address range overlaps'):
                check(any(diagnostic in line and '.carrier' in line and '.tx' in line
                          for line in msg.splitlines()), msg)
            print(f'{opt}: real linker rejection: ' + ' | '.join(line.strip() for line in msg.splitlines() if 'overlap' in line.lower()))
            script.write_text(overlap.replace('0x2000b18c', '0x2000d000'))
            run([LLD, '-T', script, '-o', t/'separate.elf', a, b])
            separate = Elf(t/'separate.elf', 2)
            _, sep_carrier = separate.section('.carrier', 8, 35160)
            _, sep_tx = separate.section('.tx', 8, 2124)
            check((sep_carrier[3], sep_tx[3]) == (0x20004000, 0x2000d000))
            shared = '''SECTIONS {
 .carrier 0x20004000 (NOLOAD) : {
  KEEP(*(.bss.tsl9v4160.ram))
  __tsl9v4160_data_2000b18c = ADDR(.carrier) + OFFSET;
  tx_end = __tsl9v4160_data_2000b18c + 2124;
 }
 ASSERT(SIZEOF(.carrier) == 35160, "missing or wrong carrier")
 ASSERT(__tsl9v4160_data_2000b18c == 0x2000b18c, "wrong TX offset")
 ASSERT(tx_end <= ADDR(.carrier) + SIZEOF(.carrier), "TX outside carrier")
 /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.comment) *(.riscv.attributes) *(.llvm_addrsig) }
}'''
            def link_shared(offset, objects, expect, tag):
                script.write_text(shared.replace('OFFSET', hex(offset)))
                return run([LLD, '-T', script, '-o', t/(tag+'.elf'), *objects], ok=expect)
            link_shared(0x718c, [a], True, 'shared')
            linked = Elf(t/'shared.elf', 2)
            si, sec = linked.section('.carrier', 8, 35160)
            check([name for name, (_, s) in linked.sections.items()
                   if s[2] & 2 and s[5]] == ['.carrier'], 'unexpected output allocation')
            check(sec[3] == 536887296)
            linked.symbol('__tsl9v4160_ram', 0x20004000, 35160, si)
            alias = linked.symbols['__tsl9v4160_data_2000b18c']
            linked.symbol('__tsl9v4160_data_2000b18c', 0x2000b18c, 0, si, 0x10)
            check(linked.symbols['tx_end'][0] == 536918488 and linked.symbols['tx_end'][3] == si)
            print(f'{opt}: shared actual carrier section-backed alias=0x{alias[0]:08x}, size={alias[1]}, type={alias[2]&15}, section={alias[3]}; end=0x2000b9d8')
            msg = link_shared(0x718c, [b], False, 'missing')
            check('missing or wrong carrier' in msg, msg)
            msg = link_shared(0x7190, [a], False, 'offset')
            check('wrong TX offset' in msg, msg)
            # Keep the correct start/offset and carrier size; only extend the end.
            script.write_text(shared.replace('OFFSET', hex(0x718c)).replace('+ 2124;', '+ 7000;'))
            msg = run([LLD, '-T', script, '-o', t/'bounds.elf', a], ok=False)
            check('TX outside carrier' in msg and 'wrong TX offset' not in msg
                  and 'missing or wrong carrier' not in msg, msg)
            print(f'{opt}: object/source mutants and independent linker ASSERT controls rejected; separate link passed')
    print('PASS (offline diagnostic; not an ownership, runtime, physical RAM or firmware proof)')


if __name__ == '__main__':
    main()
