#!/usr/bin/env python3
"""Pinned static source evidence; never imports or executes an input file."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = 'src/native/receive/state_access.c'
ORIGIN = 'experiments/tsl9-state-access/src/state_access.v1.c'
MAN = 'src/source-manifest.json'
EVENT = 'src/native/receive/state_events.c'
OTA = 'src/native/receive/ota_dispatch_146e8.inc'
BIN = 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PINS = {
    SRC: '7051f8c65269afb27533d68b498a1d6afa6a1e45d999c65b9bafe549373e3ff3',
    ORIGIN: '7051f8c65269afb27533d68b498a1d6afa6a1e45d999c65b9bafe549373e3ff3',
    MAN: '30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479',
    EVENT: 'c33e586aa7fd0eea2aef5367f3408675aa4615fc5e2d50d2243cc7a3350d55cf',
    OTA: '81eaea395f412307b33ea35cd49e0c290ce129c9fd3405c17e29b2ddf6d928b3',
    BIN: '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667',
}
BLOCK = b'''REGION void tsl9_state_get_1008a(void)
{
    register uintptr_t a5 __asm__("a5");
    __asm__ volatile("auipc a5, 0x1fffc" : "=r"(a5) : : "memory");
    a5-=226u; KEEP(a5);
    register uint32_t a0 __asm__("a0")=*(volatile uint32_t *)a5; KEEP(a0);
    __asm__ volatile("ret\\n" : : "r"(a0),"r"(a5) : "memory");
    __builtin_unreachable();
}'''

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def snapshot():
    data, errors = {}, {}
    for name in PINS:
        try:
            data[name] = (ROOT / name).read_bytes()
        except OSError as exc:
            errors[name] = str(exc)
    return data, errors

def check_pin(name, data):
    require(sha(data) == PINS[name], 'pin mismatch: ' + name)

def check_source(source):
    source = source.replace(b'\r\n', b'\n')
    require(source.count(BLOCK) == 1, 'exact 1008a definition mismatch')
    require(source.count(b'REGION void tsl9_state_get_1008a(void)') == 1, 'definition not unique')
    return source[:source.index(BLOCK)].count(b'\n') + 1

def analyze(d):
    for name in PINS:
        check_pin(name, d[name])
    line = check_source(d[SRC])
    require(d[SRC] == d[ORIGIN], 'origin differs')
    manifest = json.loads(d[MAN])
    files = [x for x in manifest['files'] if x['destination'] == SRC]
    units = [x for x in manifest['native_units'] if x['curated_unit'] == SRC]
    require(len(files) == len(units) == 1, 'manifest cardinality')
    f, u = files[0], units[0]
    require(f['origin'] == ORIGIN and f['replacements'] == [] and f['sha256'] == sha(d[SRC]) and f['origin_sha256'] == sha(d[ORIGIN]), 'manifest file contract')
    require(u['name'] == 'state-access' and u['profile'] == 'ring-bank' and u['origin_unit'] == ORIGIN and u['origin_unit_sha256'] == sha(d[ORIGIN]), 'manifest unit contract')
    event = b'.reloc .-4, R_RISCV_JAL, tsl9_state_get_1008a'
    ota = b'jal ra, tsl9_dispatch22_get_1008a'
    require(d[EVENT].count(event) == 1 and d[OTA].count(ota) == 1, 'xref mismatch')
    window = d[BIN][0x1008a-0x8000:0x10096-0x8000]
    require(window.hex() == '97c7ff1f9387e7f188438280', 'reference window mismatch')
    return {'definition_line': line, 'definition_sha256_lf': sha(BLOCK), 'unit': u, 'file': f,
            'reference': {'assumed_base': '0x8000', 'range': '[0x1008a,0x10096)', 'hex': window.hex()},
            'source_xrefs': [{'path': EVENT, 'line': d[EVENT][:d[EVENT].index(event)].count(b'\n')+1, 'kind': 'direct R_RISCV_JAL to exact symbol'},
                             {'path': OTA, 'line': d[OTA][:d[OTA].index(ota)].count(b'\n')+1, 'kind': 'JAL to distinct alias; binding not established'}]}

def self_test(d):
    check_source(d[SRC])
    mutations = [(b'a5-=226u', b'a5-=225u'), (b'volatile uint32_t *)a5', b'volatile uint16_t *)a5'), (b'"ret\\n" : : "r"(a0),"r"(a5)', b'"nop\\n" : : "r"(a0),"r"(a5)')]
    for old, new in mutations:
        require(BLOCK.count(old) == 1, 'bad test fixture')
        changed = d[SRC].replace(BLOCK, BLOCK.replace(old, new), 1)
        for check in (lambda: check_source(changed), lambda: check_pin(SRC, changed)):
            try:
                check()
            except ValueError:
                continue
            raise ValueError('mutation accepted')
    return 'three source mutations independently rejected by structure and full pin'

def main():
    result = {'passed': False, 'model_complete': False}
    before = {}
    try:
        before, errors = snapshot()
        if errors:
            raise ValueError('pre-read: ' + repr(errors))
        result['evidence'] = analyze(before)
        if sys.argv[1:] == ['--self-test']:
            result['self_test'] = self_test(before)
        elif sys.argv[1:]:
            raise ValueError('unknown arguments')
    except Exception as exc:
        result.pop('evidence', None)
        result['error'] = str(exc)
    finally:
        after, errors = snapshot()
        result['prepost'] = {'before': {p: sha(v) for p, v in before.items()}, 'after': {p: sha(v) for p, v in after.items()}, 'after_errors': errors, 'identical': len(before) == len(PINS) and not errors and before == after}
        if not result['prepost']['identical']:
            result.pop('evidence', None)
            result['error'] = 'input missing or changed during probe'
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
