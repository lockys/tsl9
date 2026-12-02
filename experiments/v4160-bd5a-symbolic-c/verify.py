#!/usr/bin/env python3
"""Offline RV32 comparison. Never execute the generated ELF."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER = ROOT / 'experiments/tsl9-feature-dispatch-tree/elf_reader-v4.py'
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
        'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
SOURCE_SHA = 'bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7'
READER_SHA = '2f7a5dc2d4eeb823e0e4c63f81b3c4fdcffe7cbb39262dc7f6731be675016b15'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
ADDR, WITNESS = 0xbd5a, 0x2000bf13
REFERENCE = bytes.fromhex('97070020a38ca71a8280')
PROFILES = {'default': (), 'fixed_x11': (11,), 'fixed_x11_x14': (11, 12, 13, 14)}
# Measured codegen regression expectations, not an ABI contract.
EXPECTED = {
    'default': ('97050020a38ca51a8280', '97150020a38ca51a8280'),
    'fixed_x11': ('17060020a30ca61a8280', '17160020a30ca61a8280'),
    'fixed_x11_x14': ('97070020a38ca71a8280', '97170020a38ca71a8280'),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    need(digest(data) == expected, 'hash mismatch: ' + str(path))
    return data


def reader():
    source = pinned(READER, READER_SHA)
    ns = {'__name__': 'pinned_reader'}
    exec(compile(source, str(READER), 'exec'), ns)
    return ns['ELF']


def decode(payload):
    """Decode AUIPC rd; SB a0, imm(rd); C.JR ra, including S immediate."""
    need(len(payload) == 10, 'instruction length')
    u = int.from_bytes(payload[:4], 'little')
    s = int.from_bytes(payload[4:8], 'little')
    rd = (u >> 7) & 31
    need((u & 127) == 0x17 and rd not in (0, 10) and (s & 0x707f) == 0x23 and
         ((s >> 15) & 31) == rd and ((s >> 20) & 31) == 10 and
         payload[8:] == b'\x82\x80', 'instruction shape')
    imm = ((s >> 25) << 5) | ((s >> 7) & 31)
    imm = imm - 4096 if imm & 2048 else imm
    return {'base_register': rd, 'immediate': imm,
            'address': (ADDR + (u & 0xfffff000) + imm) & 0xffffffff}


def reference(binary):
    need(len(binary) == 76800 and digest(binary) == BIN_SHA, 'BIN length/hash')
    data = binary[ADDR - 0x8000:ADDR - 0x8000 + 10]
    need(data == REFERENCE, 'BIN window')
    info = decode(data)
    need(info == {'base_register': 15, 'immediate': 0x1b9, 'address': WITNESS},
         'reference decode')
    return data


def symbol(elf, name):
    found = [s for s in elf.symbols if s['name'] == name]
    need(len(found) == 1, 'symbol count: ' + name)
    return found[0]


def tables(elf):
    need(not any(s['type'] in (9, 11, 19) for s in elf.sections), 'unsupported tables')
    tabs = [s for s in elf.sections if s['type'] == 2]
    need(len(tabs) == 1 and tabs[0]['entsize'] == 16 and len(elf.symbols) > 0 and
         tabs[0]['size'] == 16 * len(elf.symbols) and
         elf.sections[tabs[0]['link']]['type'] == 3, 'symbol table')
    need(elf.raw[tabs[0]['offset']:tabs[0]['offset'] + 16] == bytes(16), 'null symbol 0')


def leaf(elf, addr):
    sec = elf.section('.leaf')
    need((sec['type'], sec['flags'], sec['address'], sec['size']) == (1, 6, addr, 10),
         'leaf shape')
    fn = symbol(elf, 'candidate')
    need((fn['value'], fn['size'], fn['info'], fn['other'], fn['section']) ==
         (addr, 10, 0x12, 0, sec['index']), 'function identity')
    return sec


def check_object(elf):
    tables(elf)
    need(elf.header[0] == 1 and elf.header[3] == 0 and elf.header[6] == 1 and
         not elf.program_headers, 'ET_REL/flags')
    sec = leaf(elf, 0)
    dest = symbol(elf, 'record_flag_bd5a')
    need((dest['value'], dest['size'], dest['info'], dest['other'], dest['section']) ==
         (0, 0, 0x10, 0, 0), 'undefined data')
    rs = [s for s in elf.sections if s['type'] == 4]
    need(len(rs) == 1 and rs[0]['info'] == sec['index'] and rs[0]['size'] == 24 and
         len(elf.relocations) == 2, 'RELA shape')
    hi, lo = elf.relocations
    # Decode exactly the instructions covered by the two relocation offsets.
    payload = elf.data(sec)
    need((hi['offset'], lo['offset']) == (0, 4), 'relocation instruction offsets')
    info = decode(payload)
    need(int.from_bytes(payload[:4], 'little') >> 12 == 0 and info['immediate'] == 0,
         'relocation immediate placeholders')
    need((hi['section'], hi['offset'], hi['type'], hi['symbol'], hi['addend']) ==
         (sec['index'], 0, 23, dest['index'], 0), 'HI20')
    need((lo['section'], lo['offset'], lo['type'], lo['addend']) ==
         (sec['index'], 4, 25, 0), 'LO12_S')
    anchor = elf.symbols[lo['symbol']]
    need((anchor['index'], anchor['value'], anchor['size'], anchor['info'], anchor['other'], anchor['section']) ==
         (lo['symbol'], 0, 0, 0, 0, sec['index']), 'LO12 anchor')


def no_overlaps(elf):
    # NOBITS occupies memory but not file bytes; empty ranges occupy neither.
    alloc = [(s['address'], s['address'] + s['size']) for s in elf.sections
             if s['flags'] & 2 and s['size']]
    need(all(end <= 0x100000000 for _, end in alloc), 'alloc range overflow')
    files = [(s['offset'], s['offset'] + s['size']) for s in elf.sections
             if s['index'] and s['type'] != 8 and s['size']]
    h = elf.header
    files.append((0, h[7]))
    if h[9]:
        files.append((h[4], h[4] + h[8] * h[9]))
    files.append((h[5], h[5] + h[10] * h[11]))
    for ranges, label in ((alloc, 'alloc overlap'), (files, 'file overlap')):
        ranges.sort()
        need(all(a[1] <= b[0] for a, b in zip(ranges, ranges[1:])), label)


def check_exec(elf, value):
    tables(elf)
    no_overlaps(elf)
    need(elf.header[0] == 2 and elf.header[3] == 0 and elf.header[6] == 1 and
         not any(p[0] == 1 for p in elf.program_headers) and
         not elf.relocations and not any(s['type'] == 4 for s in elf.sections), 'ET_EXEC/relocations/PT_LOAD')
    sec = leaf(elf, ADDR)
    dest = symbol(elf, 'record_flag_bd5a')
    need((dest['value'], dest['size'], dest['info'], dest['other'], dest['section']) ==
         (value, 0, 0x10, 0, 0xfff1), 'ABS witness')
    need(all(s['index'] == 0 or s['section'] != 0 for s in elf.symbols), 'unresolved symbol')
    data = elf.data(sec)
    need(decode(data)['address'] == value, 'linked store address')
    return data


def check_result(data, profile, label, ref):
    need(label in ('positive', 'wrong_address') and profile in EXPECTED, 'unknown case')
    expected = bytes.fromhex(EXPECTED[profile][label == 'wrong_address'])
    need(data == expected, 'codegen regression: ' + profile + '/' + label)
    need((data == ref) == (profile == 'fixed_x11_x14' and label == 'positive'),
         'unexpected comparison result')


def check_matrix(cases):
    want = {(lang, profile, case) for lang in ('c11', 'c++17') for profile in PROFILES
            for case in ('positive', 'wrong_address')}
    got = [(c['language'], c['profile'], c['case']) for c in cases]
    need(len(got) == len(want) and set(got) == want, 'incomplete matrix')


def run(cmd):
    p = subprocess.run([str(x) for x in cmd], capture_output=True, text=True, timeout=30)
    need(p.returncode == 0, 'command failed: ' + repr(cmd) + '\n' + p.stdout + p.stderr)
    return p.stdout + p.stderr


def main():
    source = pinned(HERE / 'candidate.c', SOURCE_SHA)
    ref = reference(pinned(BIN, BIN_SHA))
    ELF = reader()
    tools = {n: TOOLS / n for n in PINS}
    for n, path in tools.items():
        pinned(path, PINS[n])
    versions = {n: run([path, '--version']).strip() for n, path in tools.items()}
    report = {'bin_sha256': BIN_SHA, 'bin_length': 76800, 'bin_base': '0x8000',
              'reference': ref.hex(), 'reference_decoded': decode(ref), 'source_sha256': SOURCE_SHA,
              'reader_sha256': READER_SHA, 'tool_hashes': PINS, 'tool_versions': versions,
              'tool_paths': {n: str(p) for n, p in tools.items()}, 'cases': []}
    with tempfile.TemporaryDirectory(prefix='bd5a-') as td:
        tmp = Path(td)
        src = tmp / 'candidate.c'
        src.write_bytes(source)
        for lang, standard in (('c', 'c11'), ('c++', 'c++17')):
            for profile, regs in PROFILES.items():
                obj = tmp / (standard + '-' + profile + '.o')
                cmd = [tools['clang.exe'], '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                       '-mabi=ilp32', '-mcmodel=medany', '-mno-relax', '-fno-pic', '-ffreestanding',
                       '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables',
                       '-Oz', '-Wall', '-Wextra', '-Werror', *('-ffixed-x%d' % r for r in regs),
                       '-x', lang, '-std=' + standard, '-c', src, '-o', obj]
                run(cmd)
                objdata = obj.read_bytes()
                check_object(ELF(objdata))
                for label, value in (('positive', WITNESS), ('wrong_address', WITNESS + 0x1000)):
                    script, image = tmp / 'layout.ld', tmp / 'image.elf'
                    layout = ('PHDRS { none PT_NULL; }\nrecord_flag_bd5a = 0x%x;\n' % value +
                              'SECTIONS { .leaf 0xbd5a : { *(.leaf) } :none }\n')
                    script.write_text(layout, encoding='ascii')
                    link = [tools['ld.lld.exe'], '--no-relax', '-T', script, '-o', image, obj]
                    run(link)
                    image_data = image.read_bytes()
                    data = check_exec(ELF(image_data), value)
                    check_result(data, profile, label, ref)
                    report['cases'].append({'language': standard, 'profile': profile, 'case': label,
                        'witness': hex(value), 'bytes': data.hex(), 'decoded': decode(data),
                        'exact': data == ref, 'object_sha256': digest(objdata), 'elf_sha256': digest(image_data),
                        'compile': [str(x).replace(str(tmp), '<temp>') for x in cmd],
                        'link': [str(x).replace(str(tmp), '<temp>') for x in link], 'linker_script': layout})
    check_matrix(report['cases'])
    report['passed'] = True  # successful measurement, NOT a claim that all bytes match
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('FAILED: ' + str(exc), file=sys.stderr)
        sys.exit(1)
