#!/usr/bin/env python3
"""Read-only, bounded source and reference contract; inputs are never executed."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'src/native/receive/ota_dispatch_1471a.inc'
MAN = 'src/source-manifest.json'
BUILD = 'src/source-build-manifest.json'
SCRIPT = 'scripts/source-ota-epilogue.py'
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {
    SRC: '3f367119f2238f224615b9a5634e68a8e20eb7c1f16aac47b65c41f809d48bd1',
    MAN: '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    BUILD: '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
    SCRIPT: 'dfaa493470a8b3f1e9f4a7964988eba390138f2fe8eee7dcad8991f5a4a7add1',
    BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
NODE = b'''__attribute__((naked, used, section(".tsl9_ota_dispatch23")))
void tsl9_ota_dispatch_1471a(void)
{
    __asm__ volatile(
        ".option push\\n"
        ".option rvc\\n"
        ".Ldispatch23:\\n"
        "c.lwsp a5, 72(sp)\\n"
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
        "jal ra, tsl9_dispatch23_filter_8a56\\n"
        "c.j .Ldispatch23-0x682\\n"
        ".option pop\\n");
}'''
WINDOW = bytes.fromhex('a6471317e5004981ca07c983d98fbec42306a104f54610189305000d2685ef40efb1b1ba')

def require(ok, message):
    if not ok:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def snapshot():
    data, errors = {}, {}
    for name in PINS:
        try:
            data[name] = (ROOT / name).read_bytes()
        except Exception as exc:
            errors[name] = repr(exc)
    return data, errors

def source_guard(data):
    text = data.replace(b'\r\n', b'\n')
    require(text.count(NODE) == 1, 'complete function lexical node mismatch')
    require(text.count(b'tsl9_ota_dispatch_1471a') == 1 and text.count(b'tsl9_dispatch23_filter_8a56') == 1, 'symbols not unique in source')
    return text[:text.index(NODE)].count(b'\n') + 1

def call_guard(data):
    window = data[0x1471a-0x8000:0x1473e-0x8000]
    require(window == WINDOW, 'BIN window mismatch')
    w = int.from_bytes(window[30:34], 'little')
    require(w & 0x7f == 0x6f and (w >> 7) & 31 == 1, 'not jal ra')
    imm = ((w >> 31) << 20) | (((w >> 12) & 255) << 12) | (((w >> 20) & 1) << 11) | (((w >> 21) & 1023) << 1)
    if imm & (1 << 20):
        imm -= 1 << 21
    require(0x14738 + imm == 0x8a56, 'JAL target mismatch')
    return {'pc': '0x14738', 'raw': window[30:34].hex(), 'rd': 'ra', 'displacement': imm, 'target': '0x8a56'}

def analyze(data):
    for name, digest in PINS.items():
        require(sha(data[name]) == digest, 'pin mismatch: ' + name)
    line = source_guard(data[SRC])
    for name in (MAN, BUILD):
        json.loads(data[name])
        require(b'ota_dispatch_1471a' not in data[name] and b'dispatch23_filter_8a56' not in data[name], 'unexpected manifest reference')
    script = data[SCRIPT]
    require(script.count(b"ROOT/'src/native/receive/ota_dispatch_1471a.inc'") == 1, 'unit script reference mismatch')
    require(script.count(b'--defsym=tsl9_dispatch23_filter_8a56=0x8a56') == 1, 'script defsym mismatch')
    return {'source': SRC, 'node_line': line, 'node_sha256_lf': sha(NODE), 'unit': 'tsl9_ota_dispatch_1471a, .tsl9_ota_dispatch23', 'manifest': 'no named entry in either pinned manifest', 'script': SCRIPT, 'reference_base_assumed': '0x8000', 'window': WINDOW.hex(), 'call': call_guard(data[BIN])}

def self_test(data):
    for old, new in [(b'li a1, 208', b'li a1, 209'), (b'jal ra, tsl9_dispatch23_filter_8a56', b'jal zero, tsl9_dispatch23_filter_8a56'), (b'c.j .Ldispatch23-0x682', b'c.j .Ldispatch23-0x680')]:
        require(data[SRC].count(old) == 1, 'invalid source fixture')
        mutated = data[SRC].replace(old, new, 1)
        try:
            source_guard(mutated)
        except ValueError:
            continue
        raise ValueError('direct source guard accepted mutation')
    mutated = bytearray(data[BIN])
    mutated[0x14738-0x8000+1] ^= 0x10
    try:
        call_guard(mutated)
    except ValueError:
        return 'three real-node mutations and one BIN call bit rejected by direct guards'
    raise ValueError('BIN call mutation accepted')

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
        result['error'] = repr(exc)
    finally:
        after, post_errors = snapshot()
        identical = not pre_errors and not post_errors and len(before) == len(PINS) and before == after
        result['prepost'] = {'before': {p: sha(v) for p, v in before.items()}, 'before_errors': pre_errors, 'after': {p: sha(v) for p, v in after.items()}, 'after_errors': post_errors, 'identical': identical}
        if not identical:
            result.pop('evidence', None)
            result['snapshot_error'] = 'input missing or changed'
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
