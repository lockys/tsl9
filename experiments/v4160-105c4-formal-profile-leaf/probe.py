#!/usr/bin/env python3
"""Offline, bounded ET_REL observation. No target execution or integration."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
PINS = {
    'manifest': ('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
    'candidate': ('experiments/v4160-new-leaf-turn/leaf.c', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
    'bin': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
}
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
NAME = 'tsl9_feature_state_records_provider_105c4'
ADDR = 0x105c4
EXPECTED = bytes.fromhex('034535007115133515008280')
LEGACY = ['--target=riscv32-unknown-elf', '-x', '{language}', '-std={standard}',
          '-march=rv32imac_zicsr', '-mabi=ilp32', '-ffreestanding',
          '-fno-stack-protector', '-fno-pic', '-Oz']


def require(ok, why):
    if not ok:
        raise ValueError(why)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pinned(data, digest, label):
    require(sha(data) == digest, label + ' pin mismatch')
    return data


def snapshots():
    return {key: pinned((ROOT / path).read_bytes(), digest, key)
            for key, (path, digest) in PINS.items()}


def string(table, offset):
    require(offset < len(table), 'string offset')
    end = table.find(b'\0', offset)
    require(end >= 0, 'unterminated string')
    return table[offset:end].decode('utf-8', 'strict')


def inspect(data):
    """Read every ELF32 section, symbol and relocation; reject unsupported layouts."""
    def unpack(fmt, offset):
        require(0 <= offset <= len(data) - struct.calcsize(fmt), 'ELF bounds')
        return struct.unpack_from(fmt, data, offset)
    h = unpack('<16sHHIIIIIHHHHHH', 0)
    require(h[0] == b'\x7fELF\x01\x01\x01' + bytes(9) and h[1:4] == (1, 243, 1), 'ELF identity')
    require(h[7] == 1 and h[8] == 52 and h[10] == 0 and h[11] == 40 and h[12] > 0 and h[13] < h[12], 'ELF header')
    require(h[6] <= len(data) and h[12] * 40 <= len(data) - h[6], 'section table bounds')
    rows = [unpack('<10I', h[6] + i * 40) for i in range(h[12])]
    def contents(row):
        if row[1] == 8:
            return b''
        require(row[4] <= len(data) and row[5] <= len(data) - row[4], 'section bounds')
        return data[row[4]:row[4] + row[5]]
    require(rows[h[13]][1] == 3, 'section names type')
    names = contents(rows[h[13]])
    fields = ('name_offset', 'type', 'flags', 'address', 'offset', 'size', 'link', 'info', 'align', 'entsize')
    sections = []
    for i, row in enumerate(rows):
        item = dict(zip(fields, row))
        item.update(index=i, name=string(names, row[0]), bytes_hex=contents(row).hex())
        sections.append(item)
    symbols, relocations, addrsig = [], [], []
    for i, row in enumerate(rows):
        typ, size, link, entsize = row[1], row[5], row[6], row[9]
        if typ == 2:
            require(link < len(rows) and rows[link][1] == 3 and entsize == 16 and size % 16 == 0, 'symbol table metadata')
            strings = contents(rows[link])
            for n in range(size // 16):
                st_name, value, length, info, other, shndx = unpack('<IIIBBH', row[4] + 16*n)
                symbols.append({'table': i, 'index': n, 'name_offset': st_name, 'name': string(strings, st_name),
                                'value': value, 'size': length, 'info': info, 'bind': info >> 4,
                                'type': info & 15, 'other': other, 'visibility': other & 3, 'shndx': shndx})
        elif typ in (4, 9):
            width = 12 if typ == 4 else 8
            require(entsize == width and size % width == 0 and link < len(rows) and row[7] < len(rows), 'relocation metadata')
            for n in range(size // width):
                vals = unpack('<IIi' if typ == 4 else '<II', row[4] + n*width)
                relocations.append({'section': i, 'index': n, 'offset': vals[0], 'info': vals[1],
                                    'symbol': vals[1] >> 8, 'type': vals[1] & 255,
                                    'addend': vals[2] if typ == 4 else None})
        if typ == 0x6fff4c03 or sections[i]['name'] == '.llvm_addrsig':
            raw = contents(row)
            indices, value, shift = [], 0, 0
            for byte in raw:
                require(shift < 35, 'addrsig ULEB overflow')
                value |= (byte & 127) << shift
                if byte & 128:
                    shift += 7
                else:
                    indices.append(value)
                    value, shift = 0, 0
            require(shift == 0, 'truncated addrsig')
            addrsig.append({'section': i, 'type': typ, 'link': link, 'bytes_hex': raw.hex(), 'symbol_indices': indices})
    for a in addrsig:
        require(a['link'] < len(rows) and rows[a['link']][1] == 2, 'addrsig symbol table')
        table = [x for x in symbols if x['table'] == a['link']]
        require(all(index < len(table) for index in a['symbol_indices']), 'addrsig symbol index')
        a['symbol_names'] = [table[index]['name'] for index in a['symbol_indices']]
    return {'sha256': sha(data), 'size': len(data),
            'header': dict(zip(('ident_hex', 'type', 'machine', 'version', 'entry', 'phoff', 'shoff', 'flags', 'ehsize', 'phentsize', 'phnum', 'shentsize', 'shnum', 'shstrndx'),
                               (h[0].hex(), *h[1:]))),
            'sections': sections, 'symbols': symbols, 'relocations': relocations, 'addrsig': addrsig}


def validate(report, expected):
    sections, symbols = report['sections'], report['symbols']
    expected_sections = {'', '.strtab', '.text', '.leaf', '.comment', '.note.GNU-stack', '.riscv.attributes', '.llvm_addrsig', '.symtab'}
    require(len(sections) == len(expected_sections) and {x['name'] for x in sections} == expected_sections, 'section inventory')
    require(sum(x['type'] == 2 for x in sections) == 1, 'symbol table inventory')
    leaf = [s for s in sections if s['name'] == '.leaf']
    require(len(leaf) == 1, 'unique leaf section')
    s = leaf[0]
    require(s['type'] == 1 and s['flags'] == 6 and s['address'] == 0 and s['size'] == 12, 'leaf metadata')
    matching = [x for x in symbols if x['name'] == NAME]
    require(len(matching) == 1 and (matching[0]['bind'], matching[0]['type'], matching[0]['other'], matching[0]['shndx'], matching[0]['value'], matching[0]['size']) == (1, 2, 0, s['index'], 0, 12), 'leaf symbol')
    # Reject hidden allocatable content, undefined globals and relocations, not just a byte prefix.
    require(all(x['index'] == s['index'] or not (x['flags'] & 2) or x['size'] == 0 for x in sections), 'allocatable contamination')
    require(all(x['bind'] == 0 or x['name'] == NAME for x in symbols), 'symbol contamination')
    require(not any(x['type'] in (4, 9) for x in sections), 'relocation contamination')
    require(len(report['addrsig']) == 1 and report['addrsig'][0]['type'] == 0x6fff4c03 and report['addrsig'][0]['symbol_names'] == [NAME], 'addrsig contamination')
    require(bytes.fromhex(s['bytes_hex']) == expected, 'leaf bytes differ')
    return s['bytes_hex']


def execute(cmd, cwd, env):
    p = subprocess.run([str(x) for x in cmd], cwd=cwd, env=env, capture_output=True, timeout=60)
    require(p.returncode == 0, 'command failed: ' + repr(cmd) + '\n' + p.stderr.decode('utf-8', 'replace'))
    return {'exit': p.returncode, 'stdout': p.stdout.decode('utf-8', 'replace'), 'stderr': p.stderr.decode('utf-8', 'replace')}


def run():
    data = snapshots()
    pinned(CLANG.read_bytes(), CLANG_SHA, 'clang')
    require(len(data['bin']) == 76800, 'BIN size')
    reference = data['bin'][ADDR-0x8000:ADDR-0x8000+12]
    require(reference == EXPECTED, 'BIN window')
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    require(set(profiles) == {'c', 'cpp'} and all(isinstance(profiles[k], list) and all(isinstance(x, str) for x in profiles[k]) for k in profiles), 'profile shape')
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'checks_passed': False,
              'pins': {k: sha(v) for k, v in data.items()}, 'clang_sha256': CLANG_SHA,
              'reference': {'base': '0x8000', 'address': hex(ADDR), 'bytes_hex': reference.hex()},
              'formal_profile': profiles, 'legacy_template': LEGACY, 'cases': {},
              'limits': ['No live ABI proof', 'No addrsig equivalence proof', 'No formal symbol-remap or integration proof', 'No full BIN proof', 'Local hash pins do not establish published origin or toolchain provenance', 'No target execution or installation']}
    with tempfile.TemporaryDirectory(prefix='probe-', dir=HERE) as tmp:
        d = Path(tmp)
        source = d / 'leaf.c'
        source.write_bytes(data['candidate'])
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update({'TEMP': str(d), 'TMP': str(d), 'TMPDIR': str(d)})
        version = execute([CLANG, '--version'], d, env)
        report['clang_version'] = version['stdout'].splitlines()[0]
        object_data = {}
        for mode, language, standard in [('c', 'c', 'c11'), ('cpp', 'c++', 'c++17')]:
            for profile in ('formal', 'legacy'):
                flags = profiles[mode] if profile == 'formal' else [x.format(language=language, standard=standard) for x in LEGACY]
                for negative in (False, True) if profile == 'formal' else (False,):
                    label = mode + '_' + profile + ('_eq5' if negative else '')
                    obj = d / (label + '.o')
                    additions = ['-Dleaf=' + NAME, '-nostdinc'] + (['-DNEGATIVE'] if negative else [])
                    cmd = [str(CLANG), *flags, *additions, '-c', str(source), '-o', str(obj)]
                    command = execute(cmd, d, env)
                    require(source.read_bytes() == data['candidate'], 'source snapshot changed')
                    object_data[label] = obj.read_bytes()
                    elf = inspect(object_data[label])
                    if negative:
                        try:
                            validate(elf, reference)
                        except ValueError as exc:
                            require(str(exc) == 'leaf bytes differ', 'negative rejected for wrong reason: ' + str(exc))
                        else:
                            raise ValueError('==5 negative accepted')
                        negative_bytes = next(x['bytes_hex'] for x in elf['sections'] if x['name'] == '.leaf')
                        report['cases'][label] = {'flags': flags, 'additional_flags': additions, 'argv': cmd, 'command': command,
                                                  'elf': elf, 'candidate_bytes': negative_bytes, 'rejected': 'leaf bytes differ'}
                    else:
                        got = validate(elf, reference)
                        report['cases'][label] = {'flags': flags, 'additional_flags': additions, 'argv': cmd, 'command': command,
                                                  'elf': elf, 'candidate_bytes': got, 'matches_bin_window': True}
        report['formal_vs_legacy'] = {}
        for mode in ('c', 'cpp'):
            a, b = report['cases'][mode + '_formal'], report['cases'][mode + '_legacy']
            report['formal_vs_legacy'][mode] = {
                'object_bytes_equal': object_data[mode + '_formal'] == object_data[mode + '_legacy'],
                'candidate_bytes_equal': a['candidate_bytes'] == b['candidate_bytes'],
                'section_metadata_and_bytes_equal': a['elf']['sections'] == b['elf']['sections'],
                'symbol_metadata_equal': a['elf']['symbols'] == b['elf']['symbols'],
                'relocations_equal': a['elf']['relocations'] == b['elf']['relocations'],
                'addrsig_equal': a['elf']['addrsig'] == b['elf']['addrsig'],
            }
        require(source.read_bytes() == data['candidate'], 'source snapshot changed')
    require(snapshots() == data, 'input changed')
    pinned(CLANG.read_bytes(), CLANG_SHA, 'clang post')
    report['checks_passed'] = True
    return report


def main():
    try:
        result = run()
    except Exception as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'checks_passed': False,
                  'error': type(exc).__name__ + ': ' + str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
