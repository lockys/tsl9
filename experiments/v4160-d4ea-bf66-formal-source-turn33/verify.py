#!/usr/bin/env python3
"""Offline pinned-source and RV32 bit-decode witness; never executes target code."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'src/native/receive/state_leaf_reads.c'
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {'source': '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
        'bin': '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'}
# Each entry is a fixed instruction boundary, not an exhaustive reference scan.
WITNESSES = {
    0xd322: ('17f5ff1f0355a5c3', 0x2000bf5c, 2, -966),
    0xd468: ('17f5ff1f035585af8280', 0x2000bf60, 2, -1288),
    0xd472: ('17f5ff1f035505af8280', 0x2000bf62, 2, -1296),
    0xd4e0: ('17f5ff1f034545a88280', 0x2000bf64, 1, -1404),
    0xd4ea: ('17f5ff1f0355c5a78280', 0x2000bf66, 2, -1412),
}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def signed(n, bits):
    return n - (1 << bits) if n & (1 << (bits - 1)) else n

def address(pc, upper, imm):
    return (pc + signed(upper, 20) * 4096 + signed(imm, 12)) & 0xffffffff

def source_guard(data):
    require(digest(data) == PINS['source'], 'source hash mismatch')
    text = data.decode('utf-8')
    for name, typ, offset in [('d4e0', 'uint8_t', 1404), ('d4ea', 'uint16_t', 1412)]:
        fragment = (f'REGION void tsl9_state_leaf_entry_{name}(void)\n{{\n    REGS;\n'
                    '    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x1ffff\\n.option pop\\n");\n'
                    f'    a0 = *(volatile {typ} *)(uintptr_t)(a0 - {offset}u); LIVE;\n'
                    '    CALL_PORT("ret");\n    __builtin_unreachable();\n}')
        require(text.count(fragment) == 1, 'source definition mismatch: ' + name)

def byte_guard(data, pc, expected):
    start = pc - 0x8000
    require(start >= 0 and data[start:start + len(expected)] == expected, 'instruction bytes mismatch')

def decode(data, pc, expected, target, width, offset):
    byte_guard(data, pc, expected)
    start = pc - 0x8000
    au = int.from_bytes(data[start:start+4], 'little')
    ld = int.from_bytes(data[start+4:start+8], 'little')
    require((au & 0x7f) == 0x17 and ((au >> 7) & 31) == 10, 'not auipc a0')
    require((ld & 0x7f) == 3 and ((ld >> 7) & 31) == 10 and ((ld >> 15) & 31) == 10, 'not load a0,(a0)')
    funct = (ld >> 12) & 7
    require(funct in (4, 5), 'not lbu/lhu')
    actual_width = {4: 1, 5: 2}[funct]
    imm = (ld >> 20) & 0xfff
    upper = au >> 12
    result = address(pc, upper, imm)
    require((result, actual_width, signed(imm, 12)) == (target, width, offset), 'decoded value mismatch')
    return {'pc': hex(pc), 'bytes': expected.hex(), 'auipc_u20': hex(upper),
            'load': {1: 'lbu', 2: 'lhu'}[width], 'load_imm_signed': offset,
            'address': hex(result), 'width_bytes': width}

def rejected(fn):
    try:
        fn()
    except (ValueError, UnicodeError):
        return True
    return False

def checks(before):
    source_guard(before['source'])
    witnesses = [decode(before['bin'], pc, bytes.fromhex(raw), target, width, offset)
                 for pc, (raw, target, width, offset) in WITNESSES.items()]
    # Mutate the actual source in memory, not an invented source fragment.
    mutations = [(b'uint16_t *)(uintptr_t)(a0 - 1412u)', b'uint8_t *)(uintptr_t)(a0 - 1412u)'),
                 (b'a0 - 1412u', b'a0 - 1413u'),
                 (b'tsl9_state_leaf_entry_d4ea', b'tsl9_state_leaf_entry_d4eb'),
                 (b'auipc a0, 0x1ffff', b'auipc a0, 0x1fffe')]
    for old, new in mutations:
        require(old in before['source'], 'source mutation anchor missing')
        changed = before['source'].replace(old, new, 1)
        require(rejected(lambda: source_guard(changed)), 'source mutation accepted')
    byte_count = 0
    for pc in (0xd4e0, 0xd4ea):
        expected = bytes.fromhex(WITNESSES[pc][0])
        for i in range(len(expected)):
            for bit in range(8):
                changed = bytearray(before['bin'])
                changed[pc - 0x8000 + i] ^= 1 << bit
                try:
                    byte_guard(changed, pc, expected)
                except ValueError as exc:
                    require(str(exc) == 'instruction bytes mismatch', 'unexpected rejection')
                else:
                    raise ValueError('byte mutation accepted')
                byte_count += 1
    require(address(0x1000, 0xfffff, 0xfff) == 0xffffffff, 'negative sign arithmetic')
    require(address(0xfffffffe, 0, 2) == 0, '32-bit wrap arithmetic')
    require(address(0x100, 0x80000, 0x800) == 0x7ffff900, 'signed minimum arithmetic')
    return {'checks_passed': True, 'witnesses': witnesses,
            'source_mutations_rejected': len(mutations), 'instruction_bit_mutations_rejected': byte_count,
            'synthetic_signed_address_cases': 3}

def snapshot():
    data, status = {}, {}
    for name, path in (('source', SOURCE), ('bin', BIN)):
        try:
            data[name] = path.read_bytes()
            value = digest(data[name])
            status[name] = {'ok': value == PINS[name], 'sha256': value}
        except Exception as exc:
            status[name] = {'ok': False, 'error': type(exc).__name__}
    return data, status

def run():
    before, pre = snapshot()
    result = {'checks_passed': False, 'inputs': {'pre': pre}}
    evidence = None
    try:
        require(all(item['ok'] for item in pre.values()), 'pre-input mismatch')
        evidence = checks(before)
    except Exception as exc:
        # Do not leak file paths or arbitrary exception text in the report.
        result['error'] = {'stage': 'checks', 'type': type(exc).__name__}
    finally:
        after, post = snapshot()
        for name in ('source', 'bin'):
            post[name]['unchanged'] = name in before and name in after and before[name] == after[name]
        result['inputs']['post'] = post
    if all(item['ok'] and item['unchanged'] for item in post.values()) and evidence is not None:
        result.update(evidence)
    return result

def main():
    result = {'passed': False, 'scope': 'static evidence only; not firmware readiness'}
    result.update(run())
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    raise SystemExit(main())
