#!/usr/bin/env python3
"""Offline comparison of pinned public SDK sparse carriers; never constructs an image."""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'analysis/wch-resident-candidate-2026-10-21'
MAPS = {'v131': ('carrier-dec2023', '96ff0490ccd196ee97655a80ed44ea2b1ceee53b84ca3bad8f8f74525031c0ba'),
        'v140': ('carrier', '584772679026fe79fa24dc90bfc39544d844256507450fe4ed04a8655331e503')}
EXPECTED = b'CH32V20x_BLE_LIB_V1.3'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(directory, expected_hash):
    directory = directory.resolve()
    raw = (directory / 'source-map.json').read_bytes()
    if digest(raw) != expected_hash:
        raise ValueError('untrusted source map')
    manifest = json.loads(raw)
    if not manifest['passed'] or len(manifest['segments']) != 17:
        raise ValueError('unexpected carrier')
    memory = {}
    previous = -1
    for seg in manifest['segments']:
        path = (directory / seg['path']).resolve()
        if path.parent != directory or path.suffix != '.bin':
            raise ValueError('invalid segment path')
        data = path.read_bytes()
        start, end = seg['start'], seg['end_exclusive']
        if start < previous or end - start != len(data) or len(data) != seg['bytes'] or digest(data) != seg['sha256']:
            raise ValueError('invalid segment extent, order or hash')
        memory.update((start + i, b) for i, b in enumerate(data))
        previous = end
    return memory


def read(memory, start, length):
    try:
        return bytes(memory[i] for i in range(start, start + length))
    except KeyError as exc:
        raise ValueError('unrecorded address: %#x' % exc.args[0]) from exc


def ranges(addresses):
    addresses = sorted(addresses)
    result = []
    for x in addresses:
        if result and x == result[-1][1]:
            result[-1][1] += 1
        else:
            result.append([x, x + 1])
    return [[hex(a), hex(b)] for a, b in result]


def describe(memory):
    pointer = struct.unpack('<I', read(memory, 0x40034, 4))[0]
    marker = bytearray()
    for i in range(128):
        byte = read(memory, pointer + i, 1)[0]
        if not byte:
            break
        marker.append(byte)
    else:
        raise ValueError('unterminated version marker')
    return {'captured_bytes': len(memory), 'version_pointer': hex(pointer),
            'marker': marker.decode('ascii'), 'matches_21_byte_app_literal': bytes(marker[:21]) == EXPECTED,
            'coverage_at_v131_copy_source_missing': ranges(set(range(0x6eaa4, 0x6eb30)) - memory.keys())}


def main():
    memories = {name: load(BASE / path, sha) for name, (path, sha) in MAPS.items()}
    a, b = memories['v131'], memories['v140']
    common = a.keys() & b.keys()
    different = sum(a[x] != b[x] for x in common)
    print(json.dumps({'diagnostic_only': True, 'installed_resident_proved': False,
        'flashable': False, 'candidates': {k: describe(v) for k, v in memories.items()},
        'comparison': {'shared_address_bytes': len(common), 'equal_bytes': len(common) - different,
                       'different_bytes': different, 'v131_only_bytes': len(a.keys() - b.keys()),
                       'v140_only_bytes': len(b.keys() - a.keys())},
        'note': 'v131 copy interval is not asserted to be the v140 startup interval; absence is not erased flash.'}, indent=2))


if __name__ == '__main__':
    main()
