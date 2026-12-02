#!/usr/bin/env python3
"""Static compile/link comparison only; no target execution."""
import argparse
import hashlib
import os
import re
from pathlib import Path
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
LEAVES = [('b3ee', 0xb3ee, 0x2000befa, -1268), ('b3f8', 0xb3f8, 0x2000bef8, -1280)]


class VerificationError(ValueError):
    def __init__(self, code, detail, message):
        super().__init__(message)
        self.code = code
        self.detail = detail


def check_tool_failure(kind, result, expected, diagnostic_path):
    # Validate every line, including source excerpts and linker range details.
    # Unknown warnings, fatal diagnostics, and tool crashes must fail closed.
    if not diagnostic_path.is_absolute():
        raise ValueError('diagnostic path must be absolute')
    path = re.escape(str(diagnostic_path.resolve()).replace('\\', '/'))
    lines = [line.replace('\\', '/') for line in result.stderr.splitlines()]
    if kind == 'type':
        diagnostic = (path + r":(\d+):\d+: error: static assertion failed"
                      r"(?: due to requirement '[^'\r\n]*')?: " + re.escape(expected) + r" type")
        source = (r'\s*(\d+) \| (?:_Static_assert\(__builtin_types_compatible_p\(__typeof__\(&witness_'
                  + re.escape(expected) + r'\), volatile uint16_t \*\)|static_assert\(__is_same\(decltype\(&witness_'
                  + re.escape(expected) + r'\), volatile uint16_t \*\)), "' + re.escape(expected) + r' type"\);')
        patterns = [diagnostic, source, r'\s*\|\s*\^[~^ ]*', r'1 error generated\.']
        matches = [re.fullmatch(p, line) for p, line in zip(patterns, lines)]
        ok = len(lines) == len(patterns) and all(matches) and matches[0][1] == matches[1][1]
        allowed = patterns
    elif kind == 'undefined':
        diagnostic = r'ld\.lld: error: (?:' + path + r':[34]: symbol not found: leaf_b3(?:ee|f8)|missing C ABI b3(?:ee|f8))'
        allowed = [diagnostic]
        ok = all(any(re.fullmatch(diagnostic, line) and line.endswith('symbol not found: leaf_' + name) for line in lines) for name in ('b3ee', 'b3f8'))
    elif kind == 'overlap':
        allowed = []
        for kind_name in ('file', 'virtual address', 'load address'):
            if allowed:
                allowed.append(r'')
            allowed.extend([r'ld\.lld: error: section \.b3ee ' + kind_name + r' range overlaps with \.b3f8',
                            r'>>> \.b3ee range is \[0x([0-9A-Fa-f]+), 0x([0-9A-Fa-f]+)\]',
                            r'>>> \.b3f8 range is \[0x([0-9A-Fa-f]+), 0x([0-9A-Fa-f]+)\]'])
        matches = [re.fullmatch(p, line) for p, line in zip(allowed, lines)]
        ok = len(lines) == len(allowed) and all(matches)
        if ok:
            ranges = [(tuple(int(x, 16) for x in matches[i].groups()),
                       tuple(int(x, 16) for x in matches[i+1].groups())) for i in (1, 5, 9)]
            ok = all(a[1] - a[0] == 11 and b[1] - b[0] == 9 and
                     b[0] - a[0] == 10 and a[0] <= b[1] and b[0] <= a[1]
                     for a, b in ranges)
            ok = ok and ranges[1:] == [((0xb3ee, 0xb3f9), (0xb3f8, 0xb401))] * 2
    else:
        raise ValueError('unknown diagnostic kind')
    if result.returncode != 1 or not ok or any(not any(re.fullmatch(p, line) for p in allowed) for line in lines):
        raise ValueError('unexpected '+kind+' result: '+result.stderr)


def check_tool_success(kind, result):
    allowed = {'compile': set(), 'link': {'ld.lld: warning: cannot find entry symbol _start; not setting start address'}}
    if result.returncode or any(line not in allowed[kind] for line in result.stderr.splitlines()):
        raise ValueError('unexpected '+kind+' result: '+result.stderr)


def section(data, addr):
    def get(fmt, off):
        if off < 0 or off + struct.calcsize(fmt) > len(data):
            raise ValueError('truncated ELF')
        return struct.unpack_from(fmt, data, off)
    h = get('<16sHHIIIIIHHHHHH', 0)
    if h[0][:7] != b'\x7fELF\x01\x01\x01' or h[1:4] != (2, 243, 1) or (h[8], h[9], h[11]) != (52, 32, 40):
        raise ValueError('not ELF32 RISC-V executable')
    if not h[10] or not h[12]:
        raise ValueError('missing ELF tables')
    if h[5]+h[9]*h[10] > len(data) or h[6]+h[11]*h[12] > len(data):
        raise VerificationError('truncated-tables', None, 'truncated ELF tables')
    ss = [get('<10I', h[6]+i*h[11]) for i in range(h[12])]
    found = [s for s in ss if s[3] == addr]
    if len(found) != 1:
        raise ValueError('missing or ambiguous section')
    s = found[0]
    if s[1] != 1 or s[2] & 6 != 6 or s[4]+s[5] > len(data):
        raise ValueError('invalid section')
    if s[5] != 10:
        raise VerificationError('section-size', (addr, s[5]), f'section {addr:#x} size {s[5]}')
    mapped = False
    for i in range(h[10]):
        p = get('<8I', h[5]+i*h[9])
        if p[0] != 1:
            continue
        if p[4] > p[5] or p[1]+p[4] > len(data) or p[2]+p[5] > 0x100000000:
            raise ValueError('invalid PT_LOAD')
        if (p[6] & 1 and p[2] <= s[3] and s[3]+s[5] <= p[2]+p[4]
                and p[1] <= s[4] and s[4]+s[5] <= p[1]+p[4]
                and s[3]-p[2] == s[4]-p[1]):
            mapped = True
    if not mapped:
        raise ValueError('section not mapped executable')
    return data[s[4]:s[4]+s[5]]


def reject(label, fn, code, detail):
    try:
        fn()
    except VerificationError as e:
        if (e.code, e.detail) != (code, detail):
            raise
        print(label, 'rejected:', e)
        return
    raise ValueError(label + ' unexpectedly accepted')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--ndk-bin', type=Path, default=TOOLS)
    args = p.parse_args()
    original = BIN.read_bytes()
    if hashlib.sha256(original).hexdigest() != SHA:
        raise ValueError('reference SHA-256 mismatch')
    source = (HERE/'leaf.c').read_text()
    # Compile-time checks retain qualifiers, unlike an lvalue-to-rvalue expression.
    contract = '''\n#ifdef __cplusplus
static_assert(__is_same(decltype(&witness_b3ee), volatile uint16_t *), "b3ee type");
static_assert(__is_same(decltype(&witness_b3f8), volatile uint16_t *), "b3f8 type");
#else
_Static_assert(__builtin_types_compatible_p(__typeof__(&witness_b3ee), volatile uint16_t *), "b3ee type");
_Static_assert(__builtin_types_compatible_p(__typeof__(&witness_b3f8), volatile uint16_t *), "b3f8 type");
#endif
'''
    suffix = '.exe' if os.name == 'nt' else ''
    clang = args.ndk_bin/('clang'+suffix)
    lld = args.ndk_bin/('ld.lld'+suffix)
    with tempfile.TemporaryDirectory(prefix='b3ee-b3f8-') as temp:
        d = Path(temp)
        def compile_source(text, lang, standard, expected_type=None):
            (d/'leaf.c').write_text(text)
            cmd = [clang, '--target=riscv32-unknown-elf', '-x', lang, '-std='+standard,
                   '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-fpic',
                   '-ffreestanding', '-fno-stack-protector', '-ffunction-sections', '-Oz',
                   '-c', d/'leaf.c', '-o', d/'leaf.o']
            r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
            if expected_type:
                check_tool_failure('type', r, expected_type, d/'leaf.c')
            else:
                check_tool_success('compile', r)
        def link(addresses, expected_failure=None):
            script = ('witness_b3ee = %#x; witness_b3f8 = %#x;\n' % addresses +
                      'SECTIONS { .b3ee 0xb3ee : { *(.text.leaf_b3ee) } '
                      '.b3f8 0xb3f8 : { *(.text.leaf_b3f8) } }\n'
                      'ASSERT(leaf_b3ee == 0xb3ee, "missing C ABI b3ee")\n'
                      'ASSERT(leaf_b3f8 == 0xb3f8, "missing C ABI b3f8")\n')
            (d/'layout.ld').write_text(script)
            r = subprocess.run([str(lld), '--no-relax', '-T', str(d/'layout.ld'), '-o', str(d/'leaf.elf'), str(d/'leaf.o')], capture_output=True, text=True)
            if expected_failure:
                check_tool_failure(expected_failure[0], r, expected_failure[1], d/'layout.ld')
                print('link rejected:', expected_failure)
                return None
            check_tool_success('link', r)
            return (d/'leaf.elf').read_bytes()
        def compare(elf, name, addr):
            ref = original[addr-0x8000:addr-0x8000+10]
            if len(ref) != 10:
                raise ValueError('reference truncated')
            got = section(elf, addr)
            if got != ref:
                raise VerificationError('byte-mismatch', name, f'{name} byte mismatch: {ref.hex()} != {got.hex()}')
            print(name, hex(addr), got.hex(), '10/10')
        for lang, std in [('c', 'c11'), ('c++', 'c++17')]:
            print(std)
            for name, addr, witness, imm in LEAVES:
                # Independently decode AUIPC, LHU, and C.JR ra from the pinned bytes.
                ref = original[addr-0x8000:addr-0x8000+10]
                if len(ref) != 10:
                    raise ValueError('reference truncated')
                auipc, load, ret = struct.unpack('<IIH', ref)
                signed = (load >> 20) - (0x1000 if load & 0x80000000 else 0)
                if (auipc & 0xfff != 0x517 or (auipc & 0xfffff000) != 0x20001000 or
                    load & 0xfffff != 0x55503 or ret != 0x8082 or signed != imm or
                    (addr + (auipc & 0xfffff000) + signed) & 0xffffffff != witness or witness % 2):
                    raise ValueError(name+' instruction/address mismatch')
                print(name, 'independent decoded address', hex(witness), 'aligned u16, imm', signed)
            if lang == 'c++':
                without_abi = source.replace('extern "C" {', '').replace('\n}\n#endif', '\n#endif')
                if without_abi == source:
                    raise ValueError('missing ABI mutation anchor')
                compile_source(without_abi+contract, lang, std)
                link((LEAVES[0][2], LEAVES[1][2]), ('undefined', 'b3ee'))
            compile_source(source+contract, lang, std)
            elf = link((LEAVES[0][2], LEAVES[1][2]))
            for name, addr, _, _ in LEAVES:
                compare(elf, name, addr)
                reject(name+' truncated ELF', lambda addr=addr: section(elf[:52], addr), 'truncated-tables', None)
            rebuilt = bytearray(original)
            for name, addr, _, _ in LEAVES:
                rebuilt[addr-0x8000:addr-0x8000+10] = section(elf, addr)
            if rebuilt != original:
                raise ValueError('whole image mismatch')
            print('whole image identical:', len(rebuilt), 'bytes')
            for index, (name, addr, witness, _) in enumerate(LEAVES):
                wrong = [LEAVES[0][2], LEAVES[1][2]]
                wrong[index] = witness + 2
                bad = link(tuple(wrong))
                reject(name+' wrong witness', lambda bad=bad, name=name, addr=addr: compare(bad, name, addr), 'byte-mismatch', name)
                mutated = source.replace('return witness_'+name+';', 'return witness_'+name+' + 1;')
                if mutated == source:
                    raise ValueError('missing mutation anchor')
                compile_source(mutated+contract, lang, std)
                if name == 'b3ee':
                    link((LEAVES[0][2], LEAVES[1][2]), ('overlap', None))
                else:
                    bad = link((LEAVES[0][2], LEAVES[1][2]))
                    reject(name+' changed semantics', lambda: compare(bad, name, addr), 'section-size', (addr, 12))
                compile_source(source+contract, lang, std)
                no_volatile = source.replace('volatile uint16_t witness_'+name, 'uint16_t witness_'+name)
                if no_volatile == source:
                    raise ValueError('missing volatile anchor')
                compile_source(no_volatile+contract, lang, std, expected_type=name)
                print(name, 'non-volatile type contract rejected by compiler')
                compile_source(source+contract, lang, std)
    print('reference SHA-256:', SHA)


if __name__ == '__main__':
    main()
