#!/usr/bin/env python3
"""Read-only diagnostic proposal, never an approval or target execution."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FILES = {
    'src/native/receive/state_leaf_reads.c': ('source.bin', '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487'),
    'src/source-manifest.json': ('manifest.bin', '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479'),
    'src/source-build-manifest.json': ('build-manifest.bin', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
}
REF = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
REF_HASH = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
OLD = b'''REGION void tsl9_state_leaf_entry_d4e0(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nauipc a0, 0x1ffff\\n.option pop\\n");
    a0 = *(volatile uint8_t *)(uintptr_t)(a0 - 1404u); LIVE;
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
NEW = b'ENTRY uint32_t tsl9_state_leaf_entry_d4e0(void);'
LEAF = b'''#include <stdint.h>
extern volatile uint8_t tsl9_d4e0_witness;
uint32_t tsl9_state_leaf_entry_d4e0(void)
{
    return tsl9_d4e0_witness;
}
'''

def sha(data):
    return hashlib.sha256(data).hexdigest()

def need(condition, message):
    if not condition:
        raise ValueError(message)

def locate(raw):
    # Refuse phase-2 aliases globally, including in comments/strings: conservative.
    need(b'\\\n' not in raw and b'\\\r\n' not in raw and b'??/' not in raw, 'phase2 alias')
    need(raw.count(b'tsl9_state_leaf_entry_d4e0') == 1, 'symbol count')
    need(raw.count(OLD) == 1, 'region count')
    anchor = b'/* Original D4E0..D4EA */\n' + OLD + b'\n\n/* Original D4EA..D4F4 */'
    need(raw.count(anchor) == 1, 'region adjacency')
    return raw.index(OLD)

def evaluate(root=ROOT, snap=HERE / 'snapshot'):
    result = {'passed': False, 'status': 'diagnostic', 'candidate': None}
    try:
        frozen = {}
        for name, (snapshot, digest) in FILES.items():
            raw = (root / name).read_bytes()
            copy = (snap / snapshot).read_bytes()
            need(sha(copy) == digest, 'snapshot hash: ' + snapshot)
            need(raw == copy, 'formal mismatch: ' + name)
            frozen[name] = raw
        raw = frozen[next(iter(FILES))]
        offset = locate(raw)
        ref = (root / REF).read_bytes()
        need(len(ref) == 76800 and sha(ref) == REF_HASH, 'reference identity')
        need(ref[0xd4e0-0x8000:0xd4ea-0x8000].hex() == '17f5ff1f034545a88280', 'reference section')
        for name, data in frozen.items():
            need((root / name).read_bytes() == data, 'input changed: ' + name)
        need((root / REF).read_bytes() == ref, 'reference changed')
        candidate = raw[:offset] + NEW + raw[offset+len(OLD):]
        result['candidate'] = {'offset': offset, 'removed_hex': OLD.hex(), 'added_hex': NEW.hex(),
                               'source_sha256': sha(raw), 'candidate_sha256': sha(candidate),
                               'leaf_hex': LEAF.hex(), 'leaf_sha256': sha(LEAF),
                               'reference_section_hex': '17f5ff1f034545a88280',
                               'diagnostic_witness_address': '0x2000bf64'}
    except (OSError, ValueError) as error:
        result['error'] = str(error)
    return result

def main():
    print(json.dumps(evaluate(), indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
