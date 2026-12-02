#!/usr/bin/env python3
"""Check bounded startup and continuation instruction bytes; never execute firmware."""
import argparse
import hashlib
import json
from pathlib import Path

BASE = 0x8000
SIZE = 76800
CANDIDATE_SHA = '28697eab551bd9b3ca74a69c44db24fc02e07bedbb5bf02380e4bcb1a390ce89'
REFERENCE_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
WINDOWS = {
    0x186aa: '97c1fe1f938161951781ff1f1301e194172500001305654a938501001386010863fac5008322050023a0550011059105e3eac5fe138501089745ff1f938565276377b500232005001105e36db5fefd42739002bc8d4273904280b72200009382828873a002309702ffff9382829293e2320073905230ef00a0029712ffff9382428e739012346f70120d',
    0x9008: '411106c69124eff02f97b240014541018280',
    0x9250: '411106c6eff0005eef00a07eef00014eef00d04eef90f0750531ef00500eed25ef00304aef90f031efb03021efc0a022efd0105cefe0e011b24041016fe0b016',
    0x8180: '411122c42d6426c24ac006c637090020b73400401304a4aa832709008297efe05066efa0702b80c0c5bf',
}


def inspect(data):
    if len(data) != SIZE:
        raise ValueError('image size')
    for address, expected in WINDOWS.items():
        expected = bytes.fromhex(expected)
        if data[address-BASE:address-BASE+len(expected)] != expected:
            raise ValueError('instruction window mismatch at %#x' % address)
    return {hex(address): len(bytes.fromhex(raw)) for address, raw in WINDOWS.items()}


def verify(candidate, reference):
    results = []
    for path, digest in ((candidate, CANDIDATE_SHA), (reference, REFERENCE_SHA)):
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('image digest mismatch: ' + str(path))
        results.append(inspect(data))
    return {'passed': True, 'candidate_sha256': CANDIDATE_SHA,
            'reference_sha256': REFERENCE_SHA, 'checked_windows_bytes': results[0],
            'resident_identity_proved': False, 'executed': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True, type=Path)
    parser.add_argument('--reference', required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.candidate, args.reference), sort_keys=True))
