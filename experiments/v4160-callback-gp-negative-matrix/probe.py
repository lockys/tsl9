#!/usr/bin/env python3
"""Offline link feasibility only. Deliberately fails closed pending negative tests."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'experiments/v4160-callback-gp-c-probe/leaves.c'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE_SHA = 'cb4e0edcea0c7104516cf4ec909acb63578957d41cb737a73419d58eebdceb9c'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
CASES = {0x8440: (364, '03c5c1168280', 0xa0c4), 0xb1b0: (196, '03c5410c8280', 0x13400), 0xfa2a: (278, '03c561118280', 0x133f0), 0xfa36: (279, '03c571118280', 0x13410)}
GP = 0x20004000
# RISC-V LBU/LB immediate bits [31:20], rs1=gp, rd=a0; C.JR ra.
# These literals are independent of the linker output.
CONTROL_BYTES = {
    0x8440: ('03c5d1168280', '03c5b1168280', '0385c1168280'),
    0xb1b0: ('03c5510c8280', '03c5310c8280', '0385410c8280'),
    0xfa2a: ('03c571118280', '03c551118280', '038561118280'),
    0xfa36: ('03c581118280', '03c561118280', '038571118280'),
}

# Explicit policies, keyed by leaf and control; not derived from observed output.
SHIFT_BYTES = {0x8440: '03c5c1168280', 0xb1b0: '03c5410c8280',
               0xfa2a: '03c561118280', 0xfa36: '03c571118280'}
LONG_BYTES = {
    0x8440: {'pic': '17c5ff1f0345c5d28280', 'no-relax': '374500200345c5168280'},
    0xb1b0: {'pic': '1795ff1f034545f18280', 'no-relax': '374500200345450c8280'},
    0xfa2a: {'pic': '1745ff1f0345c56e8280', 'no-relax': '37450020034565118280'},
    0xfa36: {'pic': '1745ff1f0345156e8280', 'no-relax': '37450020034575118280'},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_bytes(name, control, payload, expected):
    require(payload.hex() == expected, f'{name} {control}: bytes {payload.hex()} != {expected}')


def check_missing(result, name, obj):
    expected = (f'ld.lld: error: undefined hidden symbol: witness_{name[5:]}\n' +
                (f'>>> referenced by leaves.c\n>>>               {obj}:({name})\n' * 2))
    require(result.returncode != 0 and not result.stdout and result.stderr == expected,
            f'{name}: missing witness did not produce the expected undefined-symbol error: {result.stderr}')


def jal(data, pc):
    require(len(data) == 4, 'JAL length')
    w = int.from_bytes(data, 'little')
    require(w & 127 == 0x6f, 'not JAL')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    return (w >> 7) & 31, pc + imm


def section(data, name, address, size=6):
    require(len(data) >= 52, 'truncated ELF header')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    require(h[0][:7] == b'\x7fELF\x01\x01\x01' and h[1:3] == (2, 243), 'not RV32 executable')
    require(h[8] == 52 and h[11] == 40 and h[12] > 0 and h[13] < h[12] and h[6] + h[12]*40 <= len(data), 'invalid section table')
    require(h[9] == 32 and h[10] > 0 and h[5] + h[10]*32 <= len(data), 'invalid program table')
    sections = [struct.unpack_from('<10I', data, h[6] + i*h[11]) for i in range(h[12])]
    names = sections[h[13]]
    require(names[1] == 3 and names[4]+names[5] <= len(data), 'invalid section names')
    strings = data[names[4]:names[4]+names[5]]
    require(all(s[0] < len(strings) and b'\0' in strings[s[0]:] for s in sections), 'invalid section name')
    found = [(i, s) for i, s in enumerate(sections) if strings[s[0]:].split(b'\0', 1)[0] == name.encode()]
    require(len(found) == 1, 'section not unique')
    idx, s = found[0]
    require(s[1] == 1 and s[2] & 6 == 6 and s[3] == address and s[5] == size, 'section address, size or flags')
    require(s[4]+s[5] <= len(data) and s[4]+s[5] <= 1 << 32 and s[3]+s[5] <= 1 << 32, 'section file/VMA bounds')
    for i, other in enumerate(sections):
        if i != idx and other[2] & 2 and other[5]:
            require(other[3]+other[5] <= 1 << 32, f'alloc section {i} VMA bounds')
            require(not (other[3] < s[3]+s[5] and s[3] < other[3]+other[5]), f'alloc section {i} overlaps target')
    ph = [struct.unpack_from('<8I', data, h[5]+i*h[9]) for i in range(h[10])]
    overlaps = []
    for i, p in enumerate(ph):
        if p[0] != 1:
            continue
        require(p[2]+p[5] <= 1 << 32, f'PT_LOAD {i} VMA bounds')
        if p[5] and p[2] < s[3]+s[5] and s[3] < p[2]+p[5]:
            overlaps.append((i, p))
    require(len(overlaps) == 1, 'target must intersect exactly one PT_LOAD')
    i, p = overlaps[0]
    require(p[6] & 1 and p[4] <= p[5] and p[1]+p[4] <= len(data) and p[1]+p[4] <= 1 << 32, f'PT_LOAD {i} invalid executable file map')
    require(p[2] <= s[3] and s[3]+s[5] <= p[2]+p[5], f'PT_LOAD {i} incomplete VMA coverage')
    require(p[1] <= s[4] and s[4]+s[5] <= p[1]+p[4], f'PT_LOAD {i} incomplete file coverage')
    require(s[4]-p[1] == s[3]-p[2], f'PT_LOAD {i} file/VMA offset mismatch')
    return idx, data[s[4]:s[4]+s[5]]


def symbols(text):
    result = {}
    for line in text.splitlines():
        m = re.match(r'\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)$', line)
        if m:
            value, size, typ, bind, vis, ndx, name = m.groups()
            result.setdefault(name, []).append((int(value, 16), int(size), typ, bind, vis, ndx))
    return result


def compile_jobs(flags, snapshot, signed_source, stage, tag):
    return {
        'normal': [*flags, '-c', snapshot, '-o', stage / (tag + '.o')],
        'pic': [*flags, '-fpic', '-c', snapshot, '-o', stage / (tag + '-pic.o')],
        'no-relax': [*flags, '-mno-relax', '-c', snapshot, '-o', stage / (tag + '-no-relax.o')],
        'signed': [*flags, '-DSIGNED_NEGATIVE', '-c', signed_source, '-o', stage / (tag + '-signed.o')],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--ndk-bin', type=Path, default=TOOLS)
    args = parser.parse_args()
    def tool(name):
        return args.ndk_bin / (name + ('.exe' if os.name == 'nt' else ''))
    clang, ld, readelf = [tool(n) for n in ('clang', 'ld.lld', 'llvm-readelf')]
    def run(cmd):
        r = subprocess.run(list(map(str, cmd)), capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f'{cmd}: exit {r.returncode}\n{r.stdout}\n{r.stderr}')
        return r.stdout + r.stderr
    source = SOURCE.read_bytes()
    require(hashlib.sha256(source).hexdigest() == SOURCE_SHA, 'source identity mismatch')
    original = BIN.read_bytes()
    require(len(original) == 76800 and hashlib.sha256(original).hexdigest() == BIN_SHA, 'reference identity mismatch')
    require(original[0x186aa-0x8000:0x186b2-0x8000].hex() == '97c1fe1f93816195', 'startup mismatch')
    for t in (clang, ld, readelf):
        print(run([t, '--version']).splitlines()[0], flush=True)
    with tempfile.TemporaryDirectory(prefix='callback-gp-') as tmp:
        stage = Path(tmp)
        snapshot = stage / 'leaves.c'
        snapshot.write_bytes(source)
        for lang, std, tag in [('c', 'c11', 'c'), ('c++', 'c++17', 'cpp')]:
            signed_source = stage / 'signed.c'
            require(source.count(b'volatile unsigned char') == 4, 'signed source transformation')
            signed_source.write_bytes(b'#ifdef SIGNED_NEGATIVE\n#define WITNESS_BYTE signed char\n#else\n#define WITNESS_BYTE unsigned char\n#endif\n' + source.replace(b'volatile unsigned char', b'volatile WITNESS_BYTE'))
            flags = [clang, '--target=riscv32-unknown-elf', '-x', lang, '-std='+std, '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding', '-fno-stack-protector', '-Oz', '-fno-pic', '-msmall-data-limit=8']
            jobs = compile_jobs(flags, snapshot, signed_source, stage, tag)
            for command in jobs.values():
                run(command)
            obj, pic_obj, no_relax_obj, signed_obj = (jobs[k][-1] for k in ('normal', 'pic', 'no-relax', 'signed'))
            for address, (offset, expected, caller) in CASES.items():
                name = f'leaf_{address:x}'
                reference = original[address-0x8000:address-0x8000+6]
                call = original[caller-0x8000:caller-0x8000+4]
                require(reference.hex() == expected, f'{name}: reference bytes')
                require(jal(call, caller) == (1, address), f'{name}: reference caller')
                layout = stage / 'layout.ld'
                layout.write_text(f'SECTIONS {{ .leaf_{address:x} 0x{address:x} : {{ *(.leaf_{address:x}) }} }}\n', encoding='ascii')
                elf = stage / (tag + f'-{address:x}.elf')
                defs = [f'--defsym=__global_pointer$=0x{GP:x}'] + [f'--defsym=witness_{a:x}=0x{GP+case[0]:x}' for a, case in CASES.items()]
                missing_defs = [d for d in defs if not d.startswith(f'--defsym=witness_{address:x}=')]
                missing = subprocess.run(list(map(str, [ld, '--relax', '--relax-gp', '--gc-sections', '-e', name, *missing_defs, '-T', layout, '-o', elf, obj])), capture_output=True, text=True)
                check_missing(missing, name, obj)
                print(f'{tag} {name}: missing witness rejected as undefined symbol', flush=True)
                run([ld, '--relax', '--relax-gp', '--gc-sections', '-e', name, *defs, '-T', layout, '-o', elf, obj])
                text = run([readelf, '-aW', elf])
                idx, payload = section(elf.read_bytes(), '.leaf_'+f'{address:x}', address)
                syms = symbols(text)
                require(syms.get(name) == [(address, 6, 'FUNC', 'GLOBAL', 'DEFAULT', str(idx))], f'{name}: symbol')
                require(syms.get('__global_pointer$') == [(GP, 0, 'NOTYPE', 'GLOBAL', 'DEFAULT', 'ABS')], 'gp symbol')
                require(syms.get('witness_'+f'{address:x}') == [(GP+offset, 0, 'NOTYPE', 'LOCAL', 'HIDDEN', 'ABS')], 'witness symbol')
                check_bytes(name, 'normal', payload, expected)
                require(payload == reference, f'{name}: linked {payload.hex()} != reference {reference.hex()}')
                print(f'{tag} {name} VMA=0x{address:x} witness=0x{GP+offset:x} section=6 linked={payload.hex()} reference={reference.hex()} caller=0x{caller:x} JAL={call.hex()} rd=1 target=0x{address:x} MATCH', flush=True)
                for control, control_obj, relax in [('pic', pic_obj, '--relax'), ('no-relax', no_relax_obj, '--no-relax'), ('linker-only-no-relax', obj, '--no-relax')]:
                    run([ld, relax, '--relax-gp', '--gc-sections', '-e', name, *defs, '-T', layout, '-o', elf, control_obj])
                    idx, payload = section(elf.read_bytes(), '.leaf_'+f'{address:x}', address, 10)
                    syms = symbols(run([readelf, '-aW', elf]))
                    require(syms.get(name) == [(address, 10, 'FUNC', 'GLOBAL', 'DEFAULT', str(idx))], f'{name} {control}: symbol')
                    require(syms.get('__global_pointer$') == [(GP, 0, 'NOTYPE', 'GLOBAL', 'DEFAULT', 'ABS')], f'{name} {control}: gp symbol')
                    require(syms.get('witness_'+f'{address:x}') == [(GP+offset, 0, 'NOTYPE', 'LOCAL', 'HIDDEN', 'ABS')], f'{name} {control}: witness symbol')
                    check_bytes(name, control, payload, LONG_BYTES[address]['no-relax' if control == 'linker-only-no-relax' else control])
                    print(f'{tag} {name} {control}: {payload.hex()} MATCH', flush=True)
                for control, gp_delta, witness_delta, control_obj, expected_bytes in [
                    ('witness+1', 0, 1, obj, CONTROL_BYTES[address][0]),
                    ('gp+1', 1, 0, obj, CONTROL_BYTES[address][1]),
                    ('shift+0x100', 0x100, 0x100, obj, SHIFT_BYTES[address]),
                    ('signed', 0, 0, signed_obj, CONTROL_BYTES[address][2]),
                ]:
                    control_defs = [f'--defsym=__global_pointer$=0x{GP+gp_delta:x}'] + [
                        f'--defsym=witness_{a:x}=0x{GP+case[0]+(witness_delta if a == address else 0):x}'
                        for a, case in CASES.items()]
                    run([ld, '--relax', '--relax-gp', '--gc-sections', '-e', name, *control_defs, '-T', layout, '-o', elf, control_obj])
                    idx, payload = section(elf.read_bytes(), '.leaf_'+f'{address:x}', address)
                    syms = symbols(run([readelf, '-aW', elf]))
                    require(syms.get(name) == [(address, 6, 'FUNC', 'GLOBAL', 'DEFAULT', str(idx))], f'{name} {control}: symbol')
                    require(syms.get('__global_pointer$') == [(GP+gp_delta, 0, 'NOTYPE', 'GLOBAL', 'DEFAULT', 'ABS')], f'{name} {control}: gp symbol')
                    require(syms.get('witness_'+f'{address:x}') == [(GP+offset+witness_delta, 0, 'NOTYPE', 'LOCAL', 'HIDDEN', 'ABS')], f'{name} {control}: witness symbol')
                    check_bytes(name, control, payload, expected_bytes)
                    print(f'{tag} {name} {control}: {payload.hex()} MATCH', flush=True)
    print('8 normal paths, missing-witness errors and seven controls checked. UNVERIFIED: independent policy review, relocation identity, complete negative tests. FAIL CLOSED.', file=sys.stderr)
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, struct.error) as exc:
        print(f'FAIL CLOSED: {exc}', file=sys.stderr)
        sys.exit(1)
