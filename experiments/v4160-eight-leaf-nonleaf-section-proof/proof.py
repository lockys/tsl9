#!/usr/bin/env python3
"""Bounded raw allocated-executable section comparison; never approves a build."""
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PARSER = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree/src/native/tx_candidate/postpass/elf32.py'
PARSER_PIN = '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'
PINS = {
    'seven': {'candidate-aliases-c':'13510b3a3f28de73aaacdaa7d8d23eb962b1a9d7dd2dc20aabcc0e1b1de87058','candidate-aliases-cpp':'8b498700ff23f42d10383a87b4cef562b08b5c6db8c81c31077f395672be507f','unplaced-c':'e74f1a46c80c3454b88105c1a127b3b1795144d1b0d8ae029a8523abec166eb6','unplaced-cpp':'b376e8f29d5872ae4590c24e661b5a093be4dcb140470c093ef197120df91502'},
    'eight': {'candidate-aliases-c':'b141de29dccd8af198d4cbe38af122130926e6cf5c2d1539af34177c9e79fee8','candidate-aliases-cpp':'ac8428cb0fec3108a8953bb383ac4de58d9025b184a6de782a0a6d56d9ed505f','unplaced-c':'4b030344c9d14a8f1ebc0854740f1741054446e5c90b06b83180b5a7ee5f60c5','unplaced-cpp':'60805a406e263e18be992acd21e04b6c3a953f3b1ae5c2e87c897265b28f794c'}}
TARGET = '.text.tsl9_state_leaf_entry_10408'
OLD = bytes.fromhex('03c521058280')  # reference image, split proof
NEW = bytes.fromhex('37050000034505008280')  # raw ET_REL, split proof; not linked bytes


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def pinned(raw, digest, label):
    require(hashlib.sha256(raw).hexdigest() == digest, 'pin: ' + label)
    return raw


def load():
    raw = pinned(PARSER.read_bytes(), PARSER_PIN, 'parser')
    ns = {'__name__': 'pinned_elf_parser'}
    exec(compile(raw, str(PARSER), 'exec'), ns)
    objects = {}
    for version, run in [('seven', 'v4160-seven-leaf-aggregate/run-normal'), ('eight', 'v4160-eight-leaf-aggregate/run-work-01')]:
        for name, pin in PINS[version].items():
            path = ROOT / 'experiments' / run / 'aggregate' / ('NOT-FLASHABLE-' + name + '.o')
            objects[version, name] = pinned(path.read_bytes(), pin, version + '/' + name)
    return ns['ELF'], objects


def sections(raw, ELF):
    # Validate fields the reused parser does not promise, before parsing.
    require(len(raw) >= 52, 'header bounds')
    require(raw[:16] == b'\x7fELF\x01\x01\x01' + bytes(9), 'ELF identification')
    kind, machine, version = struct.unpack_from('<HHI', raw, 16)
    shoff = struct.unpack_from('<I', raw, 32)[0]
    flags = struct.unpack_from('<I', raw, 36)[0]
    ehsize, phentsize, phnum, shentsize, count, names = struct.unpack_from('<6H', raw, 40)
    require((kind, machine, version, flags, ehsize, phnum, shentsize) == (1, 243, 1, 1, 52, 0, 40), 'ELF header policy')
    require(0 < count < 0xff00 and 0 < names < count and shoff >= 52 and shoff + count * 40 <= len(raw), 'section table bounds/special indices')
    require(raw[shoff:shoff+40] == bytes(40), 'null section')
    class Memory:
        def read_bytes(self): return raw
    e = ELF(Memory())
    require(e.sections[names]['type'] == 3, 'section name table type')
    seen = set()
    out = {}
    for s in e.sections:
        name = s['name']
        require(name not in seen, 'duplicate section: ' + name)
        seen.add(name)
        if s['flags'] & 6 != 6:
            continue
        require(name and s['type'] == 1, 'unsupported executable section: ' + name)
        require(s['offset'] + s['size'] <= len(raw), 'executable section bounds: ' + name)
        require(s['alignment'] > 0 and s['alignment'] & (s['alignment'] - 1) == 0, 'section alignment: ' + name)
        out[name] = (s['type'], s['flags'], s['size'], s['alignment'], raw[s['offset']:s['offset']+s['size']])
    return out


def compare(old, new, ELF):
    a, b = sections(old, ELF), sections(new, ELF)
    require(a.get(TARGET) == (1, 6, 6, 2, OLD), 'target seven policy')
    require(b.get(TARGET) == (1, 6, 10, 2, NEW), 'target eight policy')
    del a[TARGET], b[TARGET]
    require(a.keys() == b.keys(), 'nonleaf section keys')
    for name in sorted(a):
        require(a[name] == b[name], 'nonleaf section mismatch: ' + name)
    return {'nonleaf_sections': len(a), 'target_seven': OLD.hex(), 'target_eight_raw_et_rel': NEW.hex()}


def main():
    report = {'passed': False, 'status': 'INCOMPLETE-NOT-APPROVED', 'python_optimize': sys.flags.optimize, 'cases': {}}
    try:
        ELF, objects = load()
        for name in PINS['seven']:
            try:
                report['cases'][name] = {'section_observation_passed': True, **compare(objects['seven', name], objects['eight', name], ELF)}
            except Exception as exc:
                report['cases'][name] = {'section_observation_passed': False, 'error': str(exc)}
    except Exception as exc:
        report['load_error'] = str(exc)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1


if __name__ == '__main__':
    sys.exit(main())
