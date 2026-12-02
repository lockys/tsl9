#!/usr/bin/env python3
"""Offline linear LLVM inventory of the two pinned TX windows."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('attribution', ROOT / 'scripts/attribute-tx-window.py')
attr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(attr)
spec = importlib.util.spec_from_file_location('boundary', ROOT / 'scripts/verify-tx-call-boundary.py')
boundary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boundary)
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
NATIVE = ROOT / 'artifacts/offline-images/ID2966-V4.1.60-tx-integrated/REBUILT-20261101-NOT-FLASH-VALIDATED.bin'
FEATURES = '--mattr=+m,+a,+c,+zicsr,+zifencei'


def elf(code):
    # Minimal ELF32 RISC-V with one executable section at the original PC.
    names = b'\0.text\0.shstrtab\0'
    data_offset = 52
    names_offset = data_offset + len(code)
    shoff = (names_offset + len(names) + 3) & ~3
    header = struct.pack('<16sHHIIIIIHHHHHH', b'\x7fELF\x01\x01\x01' + bytes(9),
                         2, 243, 1, attr.LO, 0, shoff, 1, 52, 0, 0, 40, 3, 2)
    sections = bytes(40) + struct.pack('<IIIIIIIIII', 1, 1, 6, attr.LO, data_offset, len(code), 0, 0, 2, 0)
    sections += struct.pack('<IIIIIIIIII', 7, 3, 0, 0, names_offset, len(names), 0, 0, 1, 0)
    body = header + code + names
    return body + bytes(shoff - len(body)) + sections


def parse(text, code, raw):
    rows = []
    for line in text.splitlines():
        match = re.match(r'^\s*([0-9a-fA-F]+):\s+(.*?)\s*$', line)
        if not match:
            continue
        pc = int(match.group(1), 16)
        if not attr.LO <= pc < attr.HI:
            raise ValueError('instruction outside window')
        rest = match.group(2)
        if raw:
            m = re.match(r'^((?:[0-9a-fA-F]{2}\s+)+)(\S.*)$', rest)
            if not m:
                raise ValueError('missing instruction bytes')
            data = bytes.fromhex(m.group(1))
            rest = m.group(2)
            offset = pc - attr.LO
            if len(data) not in (2, 4) or data != code[offset:offset + len(data)]:
                raise ValueError('instruction bytes mismatch')
            if len(data) != (4 if data[0] & 3 == 3 else 2) or (len(data) == 4 and data[0] & 31 == 31):
                raise ValueError('unsupported instruction length')
        else:
            data = None
        if '<unknown>' in rest or rest.startswith('.'):
            raise ValueError('unknown instruction')
        instruction = ' '.join(rest.split())
        rows.append({'pc': pc, 'bytes': data.hex() if data is not None else None, 'instruction': instruction})
    if raw:
        pc = attr.LO
        for row in rows:
            if row['pc'] != pc:
                raise ValueError('incomplete or overlapping instruction coverage')
            pc += len(bytes.fromhex(row['bytes']))
        if pc != attr.HI:
            raise ValueError('incomplete instruction coverage')
    return rows


def corpus(code):
    """Replay the call-boundary test's successful, failed, and opaque cases."""
    cases = []
    for length in (0, 1, 1039, 1040):
        for lane in (0, 1):
            for outcome in ('success', 'failed', 'opaque'):
                r = [0] * 32
                r[1:4] = [0x12345679, 0x1020, 0x2000]
                r[10:14] = [0x1234, 0xab, 0x3000, length]
                mem = {a: 0 for a in range(0x1000, 0x1020)}
                mem.update({a: 0 for a in range(0x2094, 0x209c)})
                mem.update({a: a & 255 for a in range(0x3000, 0x3000 + length)})
                mem.update({a: 0 for a in range(0x2000b18c + lane*1062, 0x2000b18c + lane*1062 + length + 12)})
                mem.update({a: 0 for a in range(0x40050, 0x40054)})
                mem.update({a: 0 for a in range(0x4013c, 0x40140)})
                mem[0x2096], mem[0x2097] = ((0x34, 0x12) if lane == 0 else (0, 0))
                mem[0x209a], mem[0x209b] = 0x34, 0x12
                mem[0x4013c], mem[0x40050] = 0x78, 0x40
                stub = None if outcome == 'opaque' else {'target': 0x78, 'return': int(outcome == 'success'), 'writes': []}
                fetches = []
                result = boundary.execute(code, r, mem, stub=stub, fetch_trace=fetches)
                expected = ('opaque_return' if length == 1040 else
                            'opaque_call' if outcome == 'opaque' or (outcome == 'failed' and lane == 0)
                            else 'opaque_return' if outcome == 'failed' else 'opaque_tail')
                if result['boundary'] != expected or not fetches or fetches[-1] != result['pc']:
                    raise ValueError('truncated or unexpected trace boundary')
                if length == 1040 and (fetches != [0x8a56, 0x8a5a, 0x8b6c] or result['writes']):
                    raise ValueError('unexpected oversize guard trace')
                before = result['trace'][-1][1]
                cases.append({'length': length, 'lane': lane, 'stub': outcome,
                              'boundary': expected, 'fetches': fetches,
                              'boundary_registers_before': list(before),
                              'synthetic_target': result.get('target', result.get('return_pc'))})
    return cases


def label_traces(rows, cases):
    starts = {r['pc'] for r in rows}
    executed, opaque = set(), set()
    for case in cases:
        fetches = case['fetches']
        if not fetches or fetches[0] != attr.LO or any(type(pc) is not int or pc not in starts for pc in fetches):
            raise ValueError('trace outside window, not an instruction boundary, or truncated')
        if fetches[-1] not in (0x8a8e, 0x8ab4, 0x8aca, 0x8b50, 0x8b6a, 0x8b6c):
            raise ValueError('truncated trace')
        executed.update(fetches)
        opaque.update(pc for pc in fetches if pc in (0x8a8e, 0x8ab4))
        opaque.add(fetches[-1])
    for row in rows:
        row['label'] = 'opaque' if row['pc'] in opaque else 'executed' if row['pc'] in executed else 'unobserved'
    return {label: sum(row['label'] == label for row in rows) for label in ('executed', 'unobserved', 'opaque')}


def opaque_witnesses(code, cases, native):
    # Sources describe the pinned local instructions, not live slot ownership.
    sites = [(0x8a8e, '8297', 'call', 'x15/a5', 'word at 0x4013c', 'link x1=pc+2; opaque callee return'),
             (0x8ab4, '8297', 'call', 'x15/a5', 'word at 0x4013c', 'link x1=pc+2; opaque callee return'),
             (0x8aca, '8280', 'return', 'x1/ra', 'saved entry x1 at entry sp-4', 'jump to x1 & ~1; no link'),
             (0x8b6a if native else 0x8b50, '0283', 'tail', 'x6/t1', 'word at 0x40050', 'jump to x6 & ~1; no link; eventual return unresolved'),
             (0x8b6c, '8280', 'return', 'x1/ra', 'entry x1 (oversize guard)', 'jump to x1 & ~1; no link')]
    out = []
    for pc, encoding, kind, register, source, shape in sites:
        if code[pc - attr.LO:pc - attr.LO + 2].hex() != encoding:
            raise ValueError('opaque boundary instruction mismatch')
        examples = [c for c in cases if c['fetches'][-1] == pc]
        if not examples:
            raise ValueError('opaque boundary lacks witness')
        out.append({'pc': pc, 'bytes': encoding, 'kind': kind, 'target_register': register,
                    'target_source': source, 'return_shape': shape, 'live_target': 'unresolved',
                    'examples': [{'length': c['length'], 'lane': c['lane'], 'stub': c['stub'],
                                  'registers_before': c['boundary_registers_before'],
                                  'synthetic_target': c['synthetic_target']} for c in examples]})
    return out


def inventory(reference, native, objdump):
    attr.attribute(reference, native)
    objdump = Path(objdump)
    if not objdump.is_absolute() or not objdump.is_file():
        raise ValueError('llvm-objdump must be an existing absolute path')
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for label, code in (('reference', reference), ('native', native)):
            path = Path(tmp) / 'window.elf'
            path.write_bytes(elf(code))
            def run(*extra):
                return subprocess.run([str(objdump), '-d', FEATURES, *extra, str(path)],
                                      check=True, capture_output=True, text=True).stdout
            rows = parse(run(), code, True)
            second = parse(run('--no-show-raw-insn'), code, False)
            if [(r['pc'], r['instruction']) for r in rows] != [(r['pc'], r['instruction']) for r in second]:
                raise ValueError('second disassembly mismatch')
            cases = corpus(code)
            counts = label_traces(rows, cases)
            results[label] = {'sha256': hashlib.sha256(code).hexdigest(), 'instructions': rows,
                              'label_counts': counts, 'case_count': len(cases), 'traces': cases,
                              'opaque_boundaries': opaque_witnesses(code, cases, label == 'native')}
    return {'range_half_open': [attr.LO, attr.HI], 'profile': FEATURES,
            'limitations': 'Standard LLVM RV32IMAC is assumed. Labels reflect only this bounded test corpus; opaque marks fetched call/return/tail boundaries, not execution of their targets. Unobserved is not unreachable. No all-path, semantic, vendor ISA or hardware claim.',
            'hardware_validated': False, 'windows': results}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--objdump', required=True, type=Path, help='absolute path to NDK llvm-objdump')
    p.add_argument('--reference', type=Path, default=REFERENCE)
    p.add_argument('--native', type=Path, default=NATIVE)
    p.add_argument('--out', required=True, type=Path)
    a = p.parse_args()
    result = inventory(attr.window(a.reference), attr.window(a.native), a.objdump)
    a.out.write_text(json.dumps(result, indent=2, ensure_ascii=True) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
