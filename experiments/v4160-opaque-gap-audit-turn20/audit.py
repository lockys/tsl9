#!/usr/bin/env python3
"""Read-only, raw-byte inventory; local success is not global proof."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JSON_PATH = 'src/native/tx_candidate/full-image-payload.json'
BIN_PATH = 'experiments/v4160-six-leaf-aggregate/run-01/reference.bin'
JSON_SHA = '78f8a5e0dbad6ca5ed58b0984d61365045f6bf53755aa8a20ebdec9af9e4a20a'
BIN_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PAYLOAD_SHA = '7f08b85b4d53b734bcb01054f2c6b5e109994e21c6fe695debf57333d9be9983'
START, END = 0x14056, 0x14c8a
BASE = 0x8000
OFFSET, LIMIT = START - BASE, END - BASE


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_path(path):
    require(path == JSON_PATH, 'payload path')


def check_payload(doc, reference):
    require(doc.get('schema') == 'tsl9-v4160-opaque-payload-v1', 'schema')
    ranges = doc['ranges']
    require(len(ranges) == 2, 'range count')
    item = ranges[0]
    require((item['start'], item['end']) == (START, END), 'payload boundaries')
    data = bytes.fromhex(item['hex'])
    require(len(data) == END - START, 'payload length')
    require(sha(data) == item['sha256'], 'declared payload hash')
    require(sha(data) == PAYLOAD_SHA, 'pinned payload hash')
    require(len(reference) >= LIMIT, 'reference truncated')
    require(data == reference[OFFSET:LIMIT], 'reference slice mismatch')
    return data


def reject(label, expected, fn):
    try:
        fn()
    except (ValueError, KeyError, TypeError) as exc:
        require(str(exc) == expected, label + ': wrong rejection: ' + str(exc))
        return {'rejected': True, 'reason': str(exc)}
    raise ValueError(label + ': unexpectedly accepted')


def audit(json_path, bin_path):
    check_path(json_path)
    json_bytes = (ROOT / json_path).read_bytes()
    reference = (ROOT / bin_path).read_bytes()
    require(sha(json_bytes) == JSON_SHA, 'JSON pin')
    require(sha(reference) == BIN_SHA, 'BIN pin')
    doc = json.loads(json_bytes)
    payload = check_payload(doc, reference)
    negatives = {}
    changed = copy.deepcopy(doc)
    mutated = bytearray(payload)
    mutated[0] ^= 1
    changed['ranges'][0]['hex'] = mutated.hex()
    changed['ranges'][0]['sha256'] = sha(mutated)
    negatives['payload_bit_and_declared_hash'] = reject('payload bit', 'pinned payload hash', lambda: check_payload(changed, reference))
    for name, field, delta in [('start_offset', 'start', 1), ('end_offset', 'end', -1)]:
        changed = copy.deepcopy(doc)
        changed['ranges'][0][field] += delta
        negatives[name] = reject(name, 'payload boundaries', lambda c=changed: check_payload(c, reference))
    changed = copy.deepcopy(doc)
    changed['ranges'][0]['hex'] = payload[:-1].hex()
    negatives['payload_truncated'] = reject('truncation', 'payload length', lambda: check_payload(changed, reference))
    negatives['path_mutation'] = reject('path', 'payload path', lambda: check_path(JSON_PATH + '.other'))
    changed_ref = bytearray(reference)
    changed_ref[OFFSET] ^= 1
    negatives['bin_pin_mutation'] = reject('BIN pin', 'BIN pin', lambda: require(sha(changed_ref) == BIN_SHA, 'BIN pin'))
    negatives['bin_slice_mutation'] = reject('BIN slice', 'reference slice mismatch', lambda: check_payload(doc, changed_ref))
    negatives['bin_truncated'] = reject('BIN truncation', 'reference truncated', lambda: check_payload(doc, reference[:LIMIT-1]))
    json_after = (ROOT / json_path).read_bytes()
    bin_after = (ROOT / bin_path).read_bytes()
    require(json_after == json_bytes and sha(json_after) == JSON_SHA, 'JSON changed during audit')
    require(bin_after == reference and sha(bin_after) == BIN_SHA, 'BIN changed during audit')
    return {'local_checks_passed': True, 'json_sha256': sha(json_bytes),
            'reference_sha256': sha(reference), 'reference_size': len(reference),
            'reference_base': hex(BASE), 'slice_offsets': [hex(OFFSET), hex(LIMIT)],
            'inventory': {'start': hex(START), 'end_exclusive': hex(END),
                          'bytes': len(payload), 'opaque_bytes': len(payload),
                          'reference_equal_bytes': sum(a == b for a, b in zip(payload, reference[OFFSET:LIMIT])),
                          'payload_sha256': sha(payload), 'reference_slice_sha256': sha(reference[OFFSET:LIMIT])},
            'negative_checks': negatives}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--json-path', default=JSON_PATH)
    parser.add_argument('--bin-path', default=BIN_PATH)
    args = parser.parse_args()
    result = {'passed': False, 'local_checks_passed': False,
              'scope': 'raw data only; not preprocessing, CFG, pure C, execution or hardware proof'}
    try:
        result.update(audit(args.json_path, args.bin_path))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result['error'] = str(exc)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
