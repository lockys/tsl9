#!/usr/bin/env python3
"""Read-only RV32 static survey; outputs JSON to stdout, executes no target."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SOURCE = ROOT / 'src/native/receive/state_leaf_reads.c'
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
BASE = 0x8000
# Exact bytes pin the decoded instruction fields and full original function extent.
ROWS = {
    0xd190: ('1385810e8280', 'addi', 232, 0),
    0xd754: ('1385c10f8280', 'addi', 252, 0),
    0xf992: ('03c551118280', 'lbu', 277, 1),
    0x10402: ('03d501058280', 'lhu', 80, 2),
    0x10408: ('03c521058280', 'lbu', 82, 1),
}

def fail(condition, message):
    if not condition:
        raise ValueError(message)

def main():
    b = BIN.read_bytes()
    fail(len(b) == 76800 and hashlib.sha256(b).hexdigest() == SHA, 'reference BIN identity mismatch')
    startup_pc = 0x186aa
    startup = b[startup_pc-BASE:startup_pc-BASE+8]
    fail(startup.hex() == '97c1fe1f93816195', 'startup gp sequence changed')
    auipc, addi = (int.from_bytes(startup[i:i+4], 'little') for i in (0, 4))
    fail(auipc & 0xfff == 0x197 and addi & 0xfffff == 0x18193, 'startup gp registers/opcodes changed')
    disp = addi >> 20
    if disp & 0x800:
        disp -= 0x1000
    gp = (startup_pc + (auipc & 0xfffff000) + disp) & 0xffffffff
    fail(gp == 0x20004000, 'startup gp calculation changed')
    source = SOURCE.read_text(encoding='utf-8')
    entries = [(int(a, 16), int(z, 16), n) for a, z, n in re.findall(
        r'/\* Original\s+([0-9A-Fa-f]+)\.\.([0-9A-Fa-f]+) \*/\s*REGION void tsl9_state_leaf_(entry|block)_', source)]
    shortest = [(a, z) for a, z, n in entries if n == 'entry' and z-a == 6]
    fail(set(shortest) == {(a, a+6) for a in ROWS}, 'shortest entry inventory changed')
    fail(not any(z-a < 6 for a, z, n in entries if n == 'entry'), 'shorter entry exists')
    # Every halfword is considered a *possible* instruction boundary. JAL rd=ra
    # hits may be overlapping encodings or data, not necessarily reachable callers.
    hits = {a: [] for a in ROWS}
    for off in range(0, len(b)-3, 2):
        w = int.from_bytes(b[off:off+4], 'little')
        if w & 0x7f != 0x6f or (w >> 7) & 31 != 1:
            continue
        imm = ((w >> 31) & 1) << 20 | ((w >> 21) & 0x3ff) << 1 | ((w >> 20) & 1) << 11 | ((w >> 12) & 0xff) << 12
        if imm & (1 << 20):
            imm -= 1 << 21
        pc = BASE + off
        if pc + imm in hits:
            hits[pc + imm].append({'pc': hex(pc), 'bytes': b[off:off+4].hex()})
    results = []
    for a, (expected, kind, offset, width) in ROWS.items():
        raw = b[a-BASE:a-BASE+6]
        fail(raw.hex() == expected, f'bytes changed at {a:x}')
        w = int.from_bytes(raw[:4], 'little')
        fail((w >> 7) & 31 == 10 and (w >> 15) & 31 == 3, 'register mismatch')
        fail((w >> 20) == offset and raw[4:] == b'\x82\x80', 'immediate/return mismatch')
        fail((w & 0x707f) == {'addi': 0x13, 'lbu': 0x4003, 'lhu': 0x5003}[kind], 'opcode mismatch')
        results.append({'entry': hex(a), 'end_exclusive': hex(a+6), 'section_reference_bytes': raw.hex(),
                        'instruction': (f'addi a0,gp,{offset}; c.jr ra' if kind == 'addi' else f'{kind} a0,{offset}(gp); c.jr ra'),
                        'gp_offset': offset, 'access_width_bytes': width,
                        'conditional_witness_if_gp_0x20004000': hex(0x20004000+offset),
                        'alignment_remainder_if_gp_0x20004000': (0x20004000+offset) % width if width else None,
                        'jal_ra_raw_halfword_scan_hits': hits[a]})
    pure_dirs = sorted(p.name for p in (ROOT/'experiments').glob('v4160-*-pure-c') if p.is_dir())
    print(json.dumps({'reference': str(BIN.relative_to(ROOT)), 'sha256': SHA, 'linear_base': hex(BASE),
                      'source_entry_count': sum(n == 'entry' for _, _, n in entries),
                      'shortest_entry_bytes': 6, 'startup_gp_pc': hex(startup_pc), 'startup_gp_bytes': startup.hex(), 'startup_gp': hex(gp), 'pure_c_directory_name_inventory': pure_dirs,
                      'results': results}, indent=2))

if __name__ == '__main__':
    main()
