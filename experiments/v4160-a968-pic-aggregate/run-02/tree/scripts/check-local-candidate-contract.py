#!/usr/bin/env python3
"""Check current source/payload inputs only; this is not a build or hardware acceptance."""
import hashlib
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parent.parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check():
    # This pins a local snapshot, not an independently authenticated historical build.
    snapshot_bytes = (ROOT / 'scripts/local-candidate-input-snapshot.json').read_bytes()
    if digest(snapshot_bytes) != 'c555f57b4bd5d725caadcd92e858940412e3432bc47ad09bed513bfd75b7ac41':
        raise ValueError('Local input snapshot changed')
    snapshot = json.loads(snapshot_bytes)
    for group in ('tools_and_configuration', 'fragments'):
        for name, expected in snapshot[group].items():
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT) or digest(path.read_bytes()) != expected:
                raise ValueError('Local input hash changed: ' + name)
    support = runpy.run_path(str(ROOT / 'scripts/source-build-support.py'))
    manifest = support['metadata']()
    payload_path = ROOT / 'src/native/tx_candidate/full-image-payload.json'
    payload_bytes = payload_path.read_bytes()
    payload = json.loads(payload_bytes)
    if payload['schema'] != 'tsl9-v4160-opaque-payload-v1':
        raise ValueError('Unexpected payload schema')
    ranges = payload['ranges']
    if [(r['start'], r['end']) for r in ranges] != [(0x14056, 0x14c8a), (0x1a69c, 0x1a6a0)]:
        raise ValueError('Unexpected payload ranges')
    for r in ranges:
        raw = bytes.fromhex(r['hex'])
        if len(raw) != r['end'] - r['start'] or digest(raw) != r['sha256']:
            raise ValueError('Payload length or digest mismatch')
    if digest(payload_bytes) != '78f8a5e0dbad6ca5ed58b0984d61365045f6bf53755aa8a20ebdec9af9e4a20a':
        raise ValueError('Pinned payload file changed')
    return {'contract_passed': True, 'scope': 'local static input contract only',
            'manifest_sha256': support['sha'](ROOT / 'src/source-build-manifest.json'),
            'payload_file_sha256': digest(payload_bytes), 'source_files': len(manifest['files']),
            'code_units': len(manifest['native_units']), 'data_units': len(manifest['native_data_units']),
            'opaque_payload_bytes': sum(r['end'] - r['start'] for r in ranges),
            'fragment_files': len(snapshot['fragments']),
            'tool_and_configuration_files': len(snapshot['tools_and_configuration']),
            'snapshot_provenance': 'local bytes; not authenticated historical evidence',
            'historical_replay': False, 'build_performed': False, 'hardware_validated': False,
            'firmware_ready_proved': False}


if __name__ == '__main__':
    try:
        print(json.dumps(check(), sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(json.dumps({'contract_passed': False, 'error': str(exc)}), file=sys.stderr)
        sys.exit(1)
