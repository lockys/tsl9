#!/usr/bin/env python3
"""Bounded in-memory candidate check; never materializes a source tree."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = 'src/native/receive/state_leaf_reads.c'
LEAF_PATH = 'src/native/receive/nine_leaf_10402.c'
BASE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree' / SOURCE
INVENTORY = ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json'
REFERENCE = ROOT / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PURE = ROOT / 'experiments/v4160-10402-pure-c/leaf.c'
INVENTORY_SHA = '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348'
BASE_SHA = '9b70d1a6fa87b0ede6b6ffae14ba2a949d8c7bc70711a4a8cd6fbfa6dec0f4d9'
# Locally observed source bytes after the reviewed eight-leaf source change, not external approval.
EIGHT_SOURCE_SHA = '77de179c174f9bc97ab28bacb93ebc6d31040c00e8140d8d37a5d50188b918f5'
PURE_SHA = '38f1490653e1d6452e647e5982bfc9a7a05e2742318d96d80842394b669e3ce9'
REF_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
OLD = b'''REGION void tsl9_state_leaf_entry_10402(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlhu a0, 80(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
OLD_10408 = b'''REGION void tsl9_state_leaf_entry_10408(void)
{
    REGS;
    CALL_PORT(".option push\\n.option norvc\\nlbu a0, 82(gp)\\n.option pop\\n");
    CALL_PORT("ret");
    __builtin_unreachable();
}'''
NEW = b'ENTRY int tsl9_state_leaf_entry_10402(void);'
NEIGHBOR = b'ENTRY int tsl9_state_leaf_entry_10408(void);'
BETWEEN = b'\n\n/* Original 10408..1040E */\n'
LEAF = b'''#include <limits.h>
#ifdef __cplusplus
extern "C" {
#define STATIC_ASSERT static_assert
#else
#define STATIC_ASSERT _Static_assert
#endif
STATIC_ASSERT(CHAR_BIT == 8 && sizeof(unsigned short) == 2 && USHRT_MAX == 65535, "16-bit unsigned short required");
extern volatile unsigned short tsl9_witness_10402 __attribute__((visibility("hidden")));
__attribute__((section(".text.tsl9_state_leaf_entry_10402"),used))
int tsl9_state_leaf_entry_10402(void) { return tsl9_witness_10402; }
#ifdef __cplusplus
}
#endif
'''


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def baseline_source():
    inv = INVENTORY.read_bytes()
    require(sha(inv) == INVENTORY_SHA, 'seven inventory pin')
    require(json.loads(inv)[SOURCE] == BASE_SHA, 'seven source inventory entry')
    raw = BASE.read_bytes()
    require(sha(raw) == BASE_SHA, 'seven source bytes')
    require(raw.count(OLD_10408) == 1, 'seven 10408 block count')
    eight = raw.replace(OLD_10408, NEIGHBOR, 1)
    require(sha(eight) == EIGHT_SOURCE_SHA, 'local eight source pin')
    return eight


def transform(raw):
    require(raw.count(OLD) == 1, '10402 original block count')
    require(raw.count(NEIGHBOR) == 1, '10408 declaration count')
    require(raw.count(OLD + BETWEEN + NEIGHBOR) == 1, '10402/10408 adjacency')
    require(sha(raw) == EIGHT_SOURCE_SHA, 'eight source bytes pin')
    return raw.replace(OLD, NEW, 1)


def validate_candidate(raw, candidate, leaf):
    expected = transform(raw)
    require(candidate.count(NEW + BETWEEN + NEIGHBOR) == 1, 'candidate 10402/10408 adjacency')
    require(candidate == expected, 'candidate extra source changes')
    require(b'extern volatile unsigned short tsl9_witness_10402' in leaf, 'leaf target must be volatile unsigned short')
    require(leaf == LEAF, 'leaf exact bytes')


def reference(raw):
    require(len(raw) == 76800 and sha(raw) == REF_SHA, 'reference full hash/length')
    leaf = raw[0x10402-0x8000:0x10408-0x8000]
    call = raw[0x10470-0x8000:0x10474-0x8000]
    require(leaf.hex() == '03d501058280', 'reference leaf bytes')
    require(call.hex() == 'eff03ff9', 'reference caller bytes')
    w = int.from_bytes(call, 'little')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20): imm -= 1 << 21
    require(w & 127 == 0x6f and (w >> 7) & 31 == 1 and 0x10470 + imm == 0x10402, 'reference caller JAL target')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    out = Path(os.path.abspath(args.out))
    if out.parent != HERE or out.exists() or out.is_symlink():
        raise ValueError('new direct-child output required')
    result = {'passed': False, 'bounded_candidate_transformation_check': False, 'optimize': sys.flags.optimize}
    try:
        raw = baseline_source()
        require(sha(PURE.read_bytes()) == PURE_SHA, '10402 pure C source pin')
        reference(REFERENCE.read_bytes())
        candidate = transform(raw)
        validate_candidate(raw, candidate, LEAF)
        result.update(bounded_candidate_transformation_check=True, source_sha256=sha(raw),
                      source_pin_status='local observation, not external approval', candidate_sha256=sha(candidate),
                      leaf_sha256=sha(LEAF), reference_sha256=REF_SHA)
        result['reason'] = 'tree and build remain unavailable; no tree built or approved'
    except (ValueError, OSError, KeyError, TypeError) as exc:
        result['reason'] = str(exc)
    out.mkdir()
    (out / 'failure.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ValueError, OSError) as exc:
        print(json.dumps({'passed': False, 'reason': str(exc), 'optimize': sys.flags.optimize}), file=sys.stderr)
        sys.exit(1)
