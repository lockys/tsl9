#!/usr/bin/env python3
"""Static pinned evidence only; no input is imported or executed."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SRC = 'src/native/receive/ota_dispatch_1471a.inc'
CAND = 'experiments/v4160-opaque-1471a-candidate-turn42/candidate.c'
PINS = {BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
        SRC: '3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1',
        CAND: '5dc1e7ea54a3a9c20a998d6bd3d96d6199f1babb0f50ea62bfb6e43ce15d49d5'}
WINDOW = bytes.fromhex('a6471317e5004981ca07c983d98fbec42306a104f54610189305000d2685')
SOURCE = b'''        "c.lwsp a5, 72(sp)\\n"
        "slli a4, a0, 14\\n"
        "c.srli a0, 18\\n"
        "c.slli a5, 18\\n"
        "c.srli a5, 18\\n"
        "c.or a5, a4\\n"
        "c.swsp a5, 72(sp)\\n"
        "sb a0, 76(sp)\\n"
        "c.li a3, 29\\n"
        "addi a2, sp, 48\\n"
        "li a1, 208\\n"
        "c.mv a0, s1\\n"
        "jal ra, tsl9_dispatch23_filter_8a56\\n"'''
C_STRUCTURE = b'''    struct result_1471a r;
    uintmax_t word = (uintmax_t)frame[72] | ((uintmax_t)frame[73] << 8) |
                     ((uintmax_t)frame[74] << 16) | ((uintmax_t)frame[75] << 24);
    r.a4 = (uint32_t)((uintmax_t)call_result << 14);
    r.a5 = (uint32_t)((word & UINT32_C(0x3fff)) | r.a4);
    frame[72] = (unsigned char)r.a5;
    frame[73] = (unsigned char)((uintmax_t)r.a5 >> 8);
    frame[74] = (unsigned char)((uintmax_t)r.a5 >> 16);
    frame[75] = (unsigned char)((uintmax_t)r.a5 >> 24);
    frame[76] = (unsigned char)((uintmax_t)call_result >> 18);
    r.a3 = 29;
    r.a2 = (uint32_t)((uintmax_t)target_sp + 48);
    r.a1 = 208;
    r.a0 = s1;
    return r;'''

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def snapshot():
    data, errors = {}, {}
    for name in PINS:
        try:
            data[name] = (ROOT / name).read_bytes()
        except OSError as exc:
            errors[name] = str(exc)
    return data, errors

def structure(b):
    require(b.count(C_STRUCTURE) == 1, 'candidate structure mismatch')

def analyze(d):
    for name, digest in PINS.items():
        require(sha(d[name]) == digest, 'pin mismatch: ' + name)
    require(d[BIN][0x1471a-0x8000:0x14738-0x8000] == WINDOW, 'binary window mismatch')
    require(d[SRC].replace(b'\r\n', b'\n').count(SOURCE) == 1, 'source sequence mismatch')
    structure(d[CAND])
    return {'base_assumption': '0x8000', 'window': '[0x1471a,0x14738)', 'hex': WINDOW.hex(),
            'semantic_expected': ['load LE32 frame+72', 'a4=(call_result<<14) mod 2^32',
            'a5=(loaded & 0x3fff)|a4', 'store LE32 frame+72', 'store byte (call_result>>18) at frame+76',
            'a3=29', 'a2=(target_sp+48) mod 2^32', 'a1=208', 'a0=s1'],
            'boundary': 'before JAL at 0x14738'}

def self_test(d):
    for old, new in [(b'<< 14', b'<< 15'), (b'0x3fff', b'0x3ffe'),
                     (b'frame[76]', b'frame[75]'), (b'target_sp + 48', b'target_sp + 49'),
                     (b'r.a0 = s1', b'r.a0 = 0')]:
        require(d[CAND].count(old) == 1, 'invalid mutation fixture')
        changed = d[CAND].replace(old, new, 1)
        for check in (lambda: structure(changed),
                      lambda: require(sha(changed) == PINS[CAND], 'candidate pin mismatch')):
            try:
                check()
            except ValueError:
                continue
            raise ValueError('mutation accepted')
    return 'five candidate mutations independently rejected by structure and pin'

def main():
    result = {'passed': False, 'model_complete': False}
    before, pre_errors = snapshot()
    try:
        require(not pre_errors, 'pre-read failed: ' + repr(pre_errors))
        require(sys.argv[1:] in ([], ['--self-test']), 'unknown arguments')
        result['evidence'] = analyze(before)
        if sys.argv[1:]:
            result['self_test'] = self_test(before)
    except Exception as exc:
        result.pop('evidence', None)
        result['error'] = str(exc)
    finally:
        after, post_errors = snapshot()
        result['prepost'] = {'before': {p: sha(v) for p, v in before.items()}, 'before_errors': pre_errors,
                             'after': {p: sha(v) for p, v in after.items()}, 'after_errors': post_errors,
                             'identical': len(before) == len(PINS) and not pre_errors and not post_errors and before == after}
        if not result['prepost']['identical']:
            result.pop('evidence', None)
            result['snapshot_error'] = 'input missing or changed'
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
