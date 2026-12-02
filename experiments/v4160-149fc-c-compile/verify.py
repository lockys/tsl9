from pathlib import Path
import argparse
import hashlib
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FW = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
EXPECTED = bytes.fromhex('0345040011479307f5ff93f7f70f6364f700ef607fce034604009305200a6ff00ff0')
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def check_baseline(data):
    return hashlib.sha256(data).hexdigest() == SHA and data[0xc9fc:0xca1e] == EXPECTED

def exact(actual):
    return actual == EXPECTED

def run(cmd):
    return subprocess.run([str(x) for x in cmd], check=True, capture_output=True, text=True).stdout

def signed(value, bits):
    return value - (1 << bits) if value & (1 << (bits - 1)) else value

def destinations(code, base):
    # Decode direct JAL and AUIPC/JALR pairs, respecting compressed instruction lengths.
    result = []
    i = 0
    while i < len(code):
        require(i + 2 <= len(code), 'truncated instruction')
        half = int.from_bytes(code[i:i+2], 'little')
        if half & 3 != 3:
            i += 2
            continue
        require(i + 4 <= len(code), 'truncated instruction')
        word = int.from_bytes(code[i:i+4], 'little')
        opcode, rd = word & 0x7f, (word >> 7) & 31
        if opcode == 0x6f:
            imm = ((word >> 31) << 20 | ((word >> 12) & 0xff) << 12 |
                   ((word >> 20) & 1) << 11 | ((word >> 21) & 0x3ff) << 1)
            result.append((rd, (base + i + signed(imm, 21)) & 0xffffffff))
        elif opcode == 0x17 and i + 8 <= len(code):
            next_word = int.from_bytes(code[i+4:i+8], 'little')
            if (next_word & 0x707f) == 0x67 and (next_word >> 15) & 31 == rd:
                target = (base + i + signed(word & 0xfffff000, 32) + signed(next_word >> 20, 12)) & 0xfffffffe
                result.append(((next_word >> 7) & 31, target & 0xffffffff))
                i += 4
        i += 4
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tool-dir', type=Path, required=True, help='LLVM bin directory')
    args = parser.parse_args()
    def tool(name):
        for n in (name + '.exe', name):
            p = (args.tool_dir / n).resolve()
            if p.is_file(): return p
        raise RuntimeError('missing LLVM tool ' + name)
    clang, objcopy, objdump = (tool(n) for n in ('clang', 'llvm-objcopy', 'llvm-objdump'))
    data = FW.read_bytes()
    require(check_baseline(data), 'firmware identity or baseline bytes mismatch')
    bad = bytearray(data); bad[0xc9fc] ^= 1
    require(not check_baseline(bad), 'mutated firmware accepted')
    require(not exact(EXPECTED[:-1]) and not exact(EXPECTED + b'\0'), 'length mutation accepted')
    changed = bytearray(EXPECTED); changed[0] ^= 1
    require(not exact(changed), 'byte mutation accepted')
    print(run([clang, '--version']).splitlines()[0])
    with tempfile.TemporaryDirectory(prefix='149fc-compile-') as td:
        temp = Path(td)
        obj, elf, raw = (temp / n for n in ('candidate.o', 'candidate.elf', 'candidate.bin'))
        flags = ['--target=riscv32-unknown-elf', '-march=rv32imac', '-mabi=ilp32', '-Os', '-ffreestanding', '-fno-pic', '-fno-stack-protector']
        run([clang, *flags, '-c', HERE / 'candidate.c', '-o', obj])
        def link(script, relax, targets):
            options = [] if relax else ['-Wl,--no-relax']
            run([clang, *flags, '-nostdlib', '-fuse-ld=lld', *options, '-Wl,-T,' + str(script), obj, '-o', elf])
            headers = run([objdump, '-h', '-t', elf])
            section = re.search(r'^\s*\d+\s+\.candidate\s+([0-9a-fA-F]+)\s+([0-9a-fA-F]+)\b', headers, re.M)
            symbol = re.search(r'^([0-9a-fA-F]+)\s+.*\s\.candidate\s+\S+\s+candidate\s*$', headers, re.M)
            require(section is not None and int(section.group(2), 16) == 0x149fc, 'candidate section address mismatch')
            require(symbol is not None and int(symbol.group(1), 16) == 0x149fc, 'candidate symbol address mismatch')
            run([objcopy, '--dump-section', '.candidate=' + str(raw), elf])
            code = raw.read_bytes()
            require(len(code) == int(section.group(1), 16), 'candidate section size mismatch')
            found = destinations(code, 0x149fc)
            require(found == [(1, targets[0]), (0, targets[1])], f'control-flow targets mismatch: {found!r}, expected {targets!r}')
            print('decoded call/tail targets:', ' '.join(f'0x{target:x}' for _, target in found))
            return code
        script = (HERE / 'layout.ld').read_text()
        altered = temp / 'altered.ld'
        for relax in (False, True):
            print('\n---', 'relaxed' if relax else 'unrelaxed', '---')
            actual = link(HERE / 'layout.ld', relax, (0xb6f4, 0x1411a))
            print(run([objdump, '-d', '--no-show-raw-insn', elf]))
            print('original:', EXPECTED.hex())
            print('compiled:', actual.hex())
            print('length: original', len(EXPECTED), 'compiled', len(actual))
            print('same-position equal bytes:', sum(x == y for x, y in zip(EXPECTED, actual)), '/', len(EXPECTED))
            print('first 34 differences:', ' '.join(f'{0x149fc+i:05x}:{x:02x}/{actual[i]:02x}' for i, x in enumerate(EXPECTED) if i < len(actual) and x != actual[i]))
            print('exact 34-byte match:', exact(actual))
            for old, new, targets in (('0xb6f4', '0xb6f8', (0xb6f8, 0x1411a)),
                                      ('0x1411a', '0x1411e', (0xb6f4, 0x1411e))):
                require(script.count(old) == 1, 'link mutation target not unique: ' + old)
                altered.write_text(script.replace(old, new))
                print('negative control:', old, '->', new)
                link(altered, relax, targets)
    print('negative controls passed: firmware byte, exact byte/length, both relocation destinations in both modes')

if __name__ == '__main__':
    main()
