#!/usr/bin/env python3
"""Offline ELF and independent rasm2 decode of the late candidate and fixed BIN."""
import hashlib
import importlib.util
import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('late_probe', HERE / 'probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)
RASM = Path(r'C:\Users\locky\Tools\radare2\bin\rasm2.exe')
EXPECTED = bytes.fromhex('011106ce22cc26ca4ac84ec652c42e84b145b304b402aa9488443a89328a9389840011c1829603450a0023a20400832709008545b3958500c205c18123a00900f2406244d2444249b249224a05618287')


# Fixed independently reviewed observations, not generated from decoder output.
REFERENCE_LEDGER = '''
90cc b147 li a5, 12
90ce b307f402 mul a5, s0, a5
90d2 a697 add a5, a5, s1
90d4 8847 lw a0, 8(a5)
90d6 09c5 beqz a0, 0xa
90d8 b7070400 lui a5, 0x40
90dc bc57 lw a5, 104(a5)
90de 8297 jalr a5
90e0 b147 li a5, 12
90e2 b307f402 mul a5, s0, a5
90e6 8545 li a1, 1
90e8 b3958500 sll a1, a1, s0
90ec 2244 lw s0, 8(sp)
90ee b240 lw ra, 12(sp)
90f0 c205 slli a1, a1, 0x10
90f2 03c5610a lbu a0, 166(gp)
90f6 c181 srli a1, a1, 0x10
90f8 be94 add s1, s1, a5
90fa b7070400 lui a5, 0x40
90fe 23a20400 sw zero, 4(s1)
9102 23a40400 sw zero, 8(s1)
9106 03a3c705 lw t1, 92(a5)
910a 9244 lw s1, 4(sp)
910c 4101 addi sp, sp, 16
910e 0283 jr t1
'''
CANDIDATE_LEDGER = '''
00 0111 addi sp, sp, -32
02 06ce sw ra, 28(sp)
04 22cc sw s0, 24(sp)
06 26ca sw s1, 20(sp)
08 4ac8 sw s2, 16(sp)
0a 4ec6 sw s3, 12(sp)
0c 52c4 sw s4, 8(sp)
0e 2e84 mv s0, a1
10 b145 li a1, 12
12 b304b402 mul s1, s0, a1
16 aa94 add s1, s1, a0
18 8844 lw a0, 8(s1)
1a 3a89 mv s2, a4
1c 328a mv s4, a2
1e 93898400 addi s3, s1, 8
22 11c1 beqz a0, 0x4
24 8296 jalr a3
26 03450a00 lbu a0, 0(s4)
2a 23a20400 sw zero, 4(s1)
2e 83270900 lw a5, 0(s2)
32 8545 li a1, 1
34 b3958500 sll a1, a1, s0
38 c205 slli a1, a1, 0x10
3a c181 srli a1, a1, 0x10
3c 23a00900 sw zero, 0(s3)
40 f240 lw ra, 28(sp)
42 6244 lw s0, 24(sp)
44 d244 lw s1, 20(sp)
46 4249 lw s2, 16(sp)
48 b249 lw s3, 12(sp)
4a 224a lw s4, 8(sp)
4c 0561 addi sp, sp, 32
4e 8287 jr a5
'''


def check_ledger(rows, ledger):
    expected = []
    for line in ledger.strip().splitlines():
        address, raw, text = line.split(None, 2)
        expected.append((int(address, 16), raw, text))
    require([(r['address'], r['bytes'], r['instruction']) for r in rows] == expected,
            'fixed instruction ledger mismatch')


def compressed_branch_target(row):
    raw = bytes.fromhex(row['bytes'])
    require(len(raw) == 2, 'not compressed branch')
    word = int.from_bytes(raw, 'little')
    require(word & 3 == 1 and word >> 13 in (6, 7), 'not compressed conditional branch')
    imm = (((word >> 12) & 1) << 8 | ((word >> 10) & 3) << 3 |
           ((word >> 5) & 3) << 6 | ((word >> 3) & 3) << 1 | ((word >> 2) & 1) << 5)
    if imm & 0x100:
        imm -= 0x200
    return row['address'] + imm


def map_relocations(rows, relevant, size):
    boundaries = {r['offset'] for r in rows}
    for rel in relevant:
        require(rel['width'] is not None and rel['symbol_relative_offset'] in boundaries, 'unsupported relocation mapping')
        off = rel['symbol_relative_offset']
        require(rel['width'] > 0 and off + rel['width'] <= size, 'relocation extent')
        rel['instructions'] = [r['offset'] for r in rows if r['offset'] < off+rel['width'] and r['offset']+len(bytes.fromhex(r['bytes'])) > off]
        require(rel['instructions'], 'unmapped relocation')
    return relevant


def require(ok, message):
    if not ok:
        raise ValueError(message)


def decode(data, base=0):
    require(data and base % 2 == 0, 'empty or unaligned instruction stream')
    require(RASM.is_file(), 'indexed rasm2 unavailable')
    result = []
    offset = 0
    while offset < len(data):
        require(len(data)-offset >= 2, 'truncated halfword')
        first = data[offset]
        length = 2 if first & 3 != 3 else 4
        require(not (length == 4 and first & 0x1f == 0x1f), 'unsupported long instruction')
        require(offset + length <= len(data), 'truncated instruction')
        chunk = data[offset:offset+length]
        p = subprocess.run([str(RASM), '-a', 'riscv', '-b', '32', '-d', chunk.hex()],
                           capture_output=True, text=True, check=True, timeout=30)
        lines = p.stdout.strip().splitlines()
        require(len(lines) == 1 and lines[0].strip() and
                not any(x in lines[0].lower() for x in ('invalid', 'unknown', '.word', '.byte', 'illegal')), 'decoder output')
        result.append({'offset': offset, 'address': base+offset, 'bytes': chunk.hex(), 'instruction': lines[0].strip()})
        offset += length
    require(b''.join(bytes.fromhex(row['bytes']) for row in result) == data, 'decode coverage')
    return result


def inspect(path, ref):
    info = probe.inspect(path, ref)
    code = bytes.fromhex(info['machine_bytes'])
    require(code == EXPECTED, 'candidate bytes differ from bounded profile')
    rows = decode(code)
    check_ledger(rows, CANDIDATE_LEDGER)
    require(compressed_branch_target(next(r for r in rows if r['address'] == 0x22)) == 0x26, 'candidate branch target')
    relevant = map_relocations(rows, info['overlapping_or_unknown_relocations'], len(code))
    return {'symbol': info['symbol'], 'sections': info['sections'], 'relocations': info['relocations'],
            'candidate_relocations': relevant, 'instructions': rows, 'bytes': code.hex()}


def run():
    ref = probe.original(probe.BIN.read_bytes())
    require(probe.CLANG.is_file() and RASM.is_file(), 'indexed compiler or decoder unavailable')
    report = {'bin_sha256': probe.SHA, 'clang_sha256': hashlib.sha256(probe.CLANG.read_bytes()).hexdigest(),
              'rasm2_sha256': hashlib.sha256(RASM.read_bytes()).hexdigest(),
              'manifest_sha256': hashlib.sha256(probe.MANIFEST.read_bytes()).hexdigest(),
              'reference': decode(ref, 0x90cc), 'results': {}}
    check_ledger(report['reference'], REFERENCE_LEDGER)
    require(compressed_branch_target(next(r for r in report['reference'] if r['address'] == 0x90d6)) == 0x90e0, 'reference branch target')
    with tempfile.TemporaryDirectory(prefix='rv32-late-') as tmp:
        directory = Path(tmp)
        (directory/'candidate.c').write_bytes((HERE/'late_candidate.c').read_bytes())
        previous = probe.HERE
        try:
            probe.HERE = directory
            for lang in ('c', 'cpp'):
                path = directory/(lang+'.o')
                flags = probe.compile_one(lang, path)
                report['results'][lang] = {'flags': flags, **inspect(path, ref)}
        finally:
            probe.HERE = previous
    return report


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
