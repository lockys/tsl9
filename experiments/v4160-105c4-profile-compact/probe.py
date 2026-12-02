#!/usr/bin/env python3
"""Offline local observation, not a firmware build or integration proof."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CLANG = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
PINS = {
    'manifest': ('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
    'source': ('experiments/v4160-new-leaf-turn/leaf.c', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
    'bin': ('firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin', '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'),
}
CLANG_SHA = '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6'
NAME = 'tsl9_feature_state_records_provider_105c4'
EXPECTED = bytes.fromhex('034535007115133515008280')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def pin(data, digest, name):
    need(sha(data) == digest, name + ' hash mismatch')
    return data


def inputs():
    return {k: pin((ROOT / path).read_bytes(), digest, k) for k, (path, digest) in PINS.items()}


def inspect(data, expected):
    """Bounded parser for this clang's ELF32 ET_REL, not a general ELF verifier."""
    def unpack(fmt, off):
        need(0 <= off <= len(data) - struct.calcsize(fmt), 'ELF bounds')
        return struct.unpack_from(fmt, data, off)
    h = unpack('<16sHHIIIIIHHHHHH', 0)
    need(h[0] == b'\x7fELF\x01\x01\x01' + bytes(9) and h[1:4] == (1, 243, 1), 'ELF identity')
    need(h[7] == 1 and h[8] == 52 and h[10] == 0 and h[11] == 40 and 0 < h[12] <= 100 and h[13] < h[12], 'ELF header')
    need(h[6] <= len(data) and 40*h[12] <= len(data)-h[6], 'ELF bounds')
    rows = [unpack('<10I', h[6]+40*i) for i in range(h[12])]
    def content(row):
        if row[1] == 8:
            return b''
        need(row[4] <= len(data) and row[5] <= len(data)-row[4], 'ELF bounds')
        return data[row[4]:row[4]+row[5]]
    def text(table, off):
        need(off < len(table), 'string bounds')
        end = table.find(b'\0', off)
        need(end >= 0, 'string termination')
        return table[off:end].decode('utf-8')
    need(rows[h[13]][1] == 3, 'section strings')
    names = content(rows[h[13]])
    sections = [(text(names, r[0]), r, content(r)) for r in rows]
    inventory = {'', '.strtab', '.text', '.leaf', '.comment', '.note.GNU-stack', '.riscv.attributes', '.llvm_addrsig', '.symtab'}
    need(len(sections) == len(inventory) and {s[0] for s in sections} == inventory, 'section inventory')
    need(not any(r[1] in (4, 9) for _, r, _ in sections), 'relocations')
    leaf_index = next(i for i, s in enumerate(sections) if s[0] == '.leaf')
    _, leaf, code = sections[leaf_index]
    need((leaf[1], leaf[2], leaf[3], leaf[5]) == (1, 6, 0, 12), 'leaf section')
    need(all(i == leaf_index or not (r[2] & 2) or r[5] == 0 for i, (_, r, _) in enumerate(sections)), 'allocatable content')
    tables = [(i, r, raw) for i, (_, r, raw) in enumerate(sections) if r[1] == 2]
    need(len(tables) == 1, 'symbol table')
    idx, sym, raw = tables[0]
    need(sym[6] < len(rows) and rows[sym[6]][1] == 3 and sym[9] == 16 and len(raw) % 16 == 0, 'symbol metadata')
    count = len(raw) // 16
    need(1 <= sym[7] <= count, 'symbol sh_info')
    need(raw[:16] == bytes(16), 'symbol zero')
    strings = content(rows[sym[6]])
    symbols = []
    for off in range(0, len(raw), 16):
        n, value, size, info, other, shndx = struct.unpack_from('<IIIBBH', raw, off)
        need((info >> 4 == 0) == (off // 16 < sym[7]), 'symbol partition')
        symbols.append((text(strings, n), value, size, info, other, shndx))
    targets = [s for s in symbols if s[0] == NAME]
    need(targets == [(NAME, 0, 12, 0x12, 0, leaf_index)], 'leaf symbol')
    need(all(s[3] >> 4 == 0 or s[0] == NAME for s in symbols), 'symbol contamination')
    _, addr, addrsig = next(s for s in sections if s[0] == '.llvm_addrsig')
    target_index = symbols.index(targets[0])
    need(addr[1] == 0x6fff4c03 and addr[6] == idx and target_index < 128 and addrsig == bytes([target_index]), 'addrsig')
    need(code == expected, 'leaf bytes differ')
    return {'object_sha256': sha(data), 'leaf': code.hex(), 'symbol': NAME, 'relocations': 0, 'addrsig_index': target_index}


def execute(cmd, cwd, env):
    p = subprocess.run([str(x) for x in cmd], cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
    need(p.returncode == 0 and not p.stdout and not p.stderr,
         'compiler failed or emitted output: exit=%s stdout=%r stderr=%r' % (p.returncode, p.stdout, p.stderr))


def run():
    data = inputs()
    pin(CLANG.read_bytes(), CLANG_SHA, 'clang')
    need(len(data['bin']) == 76800, 'BIN size')
    reference = data['bin'][0x105c4-0x8000:0x105d0-0x8000]
    need(reference == EXPECTED, 'BIN window')
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    need(set(profiles) == {'c', 'cpp'} and all(isinstance(profiles[k], list) and all(isinstance(x, str) for x in profiles[k]) for k in profiles), 'profiles')
    cases = {}
    with tempfile.TemporaryDirectory(prefix='leaf-') as temp:
        d = Path(temp)
        source = d / 'leaf.c'
        source.write_bytes(data['source'])
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=temp, TMP=temp, TMPDIR=temp)
        for lang in ('c', 'cpp'):
            for negative in (False, True):
                label = lang + ('_eq5' if negative else '')
                obj = d / (label + '.o')
                cmd = [str(CLANG), *profiles[lang], '-Dleaf='+NAME, '-nostdinc']
                if negative:
                    cmd.append('-DNEGATIVE')
                cmd += ['-c', str(source), '-o', str(obj)]
                execute(cmd, d, env)
                need(source.read_bytes() == data['source'], 'source snapshot changed')
                raw = obj.read_bytes()
                if negative:
                    # Validate structure separately, then require rejection specifically for bytes.
                    neg = bytes.fromhex('034535006d15133515008280')
                    result = inspect(raw, neg)
                    try:
                        inspect(raw, reference)
                    except ValueError as exc:
                        need(str(exc) == 'leaf bytes differ', 'negative wrong rejection')
                    else:
                        raise ValueError('negative accepted')
                    result['rejected'] = 'leaf bytes differ'
                else:
                    result = inspect(raw, reference)
                result['argv'] = cmd
                cases[label] = result
        need(source.read_bytes() == data['source'], 'source snapshot changed')
    need(inputs() == data, 'inputs changed')
    pin(CLANG.read_bytes(), CLANG_SHA, 'clang post')
    return {'status': 'LOCAL_EVIDENCE_SUCCESS', 'reference': reference.hex(), 'cases': cases}


def main(argv):
    try:
        need(not argv, 'no arguments accepted')
        result = run()
    except Exception as exc:
        print('LOCAL_EVIDENCE_FAILURE: %s: %s' % (type(exc).__name__, exc), file=sys.stderr)
        return 1
    print(json.dumps(result, separators=(',', ':')))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
