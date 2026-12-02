#!/usr/bin/env python3
"""Offline readelf discovery/probe; target object is never executed."""
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
        'llvm-readelf.exe': '5bb69ac14e2e14d26516249f84ab94bf520812c156ae30618e0b094208d79a39'}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def identity(path, pin):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    need(digest == pin, str(path) + ' SHA-256 pin mismatch')
    need(len(data) >= 64 and data[:2] == b'MZ', 'DOS magic')
    off = struct.unpack_from('<I', data, 0x3c)[0]
    need(off <= len(data)-26 and data[off:off+4] == b'PE\0\0', 'PE magic')
    need(struct.unpack_from('<H', data, off+4)[0] == 0x8664, 'PE machine not x86-64')
    need(struct.unpack_from('<H', data, off+24)[0] == 0x20b, 'not PE32+')
    return digest


def run(args, cwd, env):
    raise RuntimeError('tool execution disabled: paths are not indexed')


def independent(data):
    # Read the raw ELF32 section/symbol/RELA records, independently of readelf.
    need(data[:7] == b'\x7fELF\x01\x01\x01', 'object ELF32 little endian')
    h = struct.unpack_from('<16sHHIIIIIHHHHHH', data)
    need(h[1] == 1 and h[2] == 243 and h[11] == 40, 'object is not RISC-V ET_REL')
    need(h[6] + h[11]*h[12] <= len(data) and h[13] < h[12], 'section bounds')
    sections = [struct.unpack_from('<10I', data, h[6]+40*i) for i in range(h[12])]
    def payload(s):
        need(s[4]+s[5] <= len(data), 'section payload bounds')
        return data[s[4]:s[4]+s[5]]
    def string(table, offset):
        need(offset < len(table) and b'\0' in table[offset:], 'string bounds')
        return table[offset:].split(b'\0', 1)[0].decode('ascii')
    names = payload(sections[h[13]])
    rs = [s for s in sections if s[1] == 4]
    need(len(rs) == 1, 'expected one RELA section')
    r = rs[0]
    need(r[9] == 12 and r[5] == 12 and r[6] < len(sections), 'RELA layout')
    table = sections[r[6]]
    need(table[1] == 2 and table[9] == 16 and table[6] < len(sections), 'symtab layout')
    syms, strings = payload(table), payload(sections[table[6]])
    offset, info, addend = struct.unpack('<IIi', payload(r))
    index = info >> 8
    need(index*16+16 <= len(syms), 'symbol bounds')
    nameoff = struct.unpack_from('<I', syms, index*16)[0]
    return {'section': string(names, r[0]), 'offset': offset, 'type': info & 255,
            'symbol': string(strings, nameoff), 'addend': addend}


def historical_probe_disabled():
    """Preserved historical implementation; execution is disabled."""
    raise RuntimeError('historical probe disabled')
    paths = {name: TOOLS/name for name in PINS}
    hashes = {name: identity(path, PINS[name]) for name, path in paths.items()}
    print('host PE32+ x86-64 and full SHA-256:', json.dumps(hashes, sort_keys=True))
    try:
        with tempfile.TemporaryDirectory(prefix='probe-', dir=HERE) as tmp:
            d = Path(tmp)
            env = {'PATH': str(TOOLS), 'TEMP': str(d), 'TMP': str(d)}
            if os.name == 'nt':
                need(bool(os.environ.get('SystemRoot')), 'missing SystemRoot')
                env['SystemRoot'] = os.environ['SystemRoot']
            version = run([paths['llvm-readelf.exe'], '--version'], d, env)
            print('readelf --version (captured in memory):\n' + version)
            source = d/'controlled.s'
            source.write_text('.section .data.probe,"aw",@progbits\n.word external_symbol + 7\n', encoding='ascii')
            obj = d/'controlled.o'
            run([paths['clang.exe'], '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr',
                 '-mabi=ilp32', '-c', source, '-o', obj], d, env)
            raw = independent(obj.read_bytes())
            expected = {'section': '.rela.data.probe', 'offset': 0, 'type': 1,
                        'symbol': 'external_symbol', 'addend': 7}
            need(raw == expected, 'independent ELF result: ' + repr(raw))
            output = run([paths['llvm-readelf.exe'], '-rW', obj], d, env)
            print('readelf -rW (captured in memory):\n' + output)
            checks = {'section': expected['section'] in output,
                      'symbol': bool(re.search(r'\bexternal_symbol\b', output)),
                      'offset': bool(re.search(r'^\s*0{8}\s', output, re.M)),
                      'type': bool(re.search(r'\bR_RISCV_32\b', output)),
                      'addend': bool(re.search(r'\bexternal_symbol\s*\+\s*(?:0x)?0*7\b', output))}
            print('independent ELF:', json.dumps(raw, sort_keys=True))
            print('displayed fields:', json.dumps(checks, sort_keys=True))
            need(all(checks.values()), 'readelf omitted or formatted an expected field differently')
    finally:
        post = {name: identity(path, PINS[name]) for name, path in paths.items()}
        need(post == hashes, 'host tool changed')
        print('posthash verified:', json.dumps(post, sort_keys=True))
    print(json.dumps({'probe_passed': True, 'passed': False,
                      'reason': 'controlled object only; end-to-end not established'}))
    return 1


def main():
    print(json.dumps({'probe_passed': False, 'passed': False,
                      'reason': 'CLI disabled: unindexed tools; prior result historical and unverified'}))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({'probe_passed': False, 'passed': False, 'error': str(exc)}), file=sys.stderr)
        sys.exit(1)
