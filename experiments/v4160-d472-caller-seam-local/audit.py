#!/usr/bin/env python3
"""Bounded source-graph audit; does not compile or run target code."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
EVENT = 'tsl9_events_external_d472'
LEAF = 'tsl9_state_leaf_entry_d472'
DISPATCH = 'tsl9_dispatch21_leaf_d472'
INPUTS = frozenset(('src/source-build-manifest.json', 'src/compact-layout.json',
    'src/native/receive/state_events.c', 'src/native/receive/state_leaf_reads.c',
    'src/native/receive/ota_dispatch_146ac.inc', 'scripts/source-ota-epilogue.py',
    'scripts/source-build-support.py', 'scripts/verify-source-aggregate.py',
    'scripts/build-compact-source-layout.py', 'scripts/build-v4160-source-candidate.py'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(files, pins):
    require(set(files) == set(pins) == INPUTS, 'input inventory mismatch')
    for path, expected in pins.items():
        require(hashlib.sha256(files[path]).hexdigest() == expected, 'input changed: ' + path)
    text = {path: data.decode('utf-8') for path, data in files.items()}
    manifest = json.loads(text['src/source-build-manifest.json'])
    mapping = json.loads(text['src/compact-layout.json'])
    units = manifest['native_units']
    for name, path, profile in [
        ('state-events', 'src/native/receive/state_events.c', 'ring-bank'),
        ('state-leaf-reads', 'src/native/receive/state_leaf_reads.c', 'queue-consumer-a0-a5'),
    ]:
        matches = [u for u in units if u['name'] == name]
        require(len(matches) == 1 and matches[0]['curated_unit'] == path and matches[0]['profile'] == profile,
                'selected unit mismatch: ' + name)
    require(mapping['candidate_aliases'].get(EVENT) == LEAF, 'event alias mismatch')
    require(DISPATCH not in mapping['candidate_aliases'], 'unexpected dispatcher alias')
    require('.reloc .-4, R_RISCV_JAL, ' + EVENT in text['src/native/receive/state_events.c'], 'event relocation missing')
    require('void ' + LEAF + '(void)' in text['src/native/receive/state_leaf_reads.c'], 'leaf missing')
    require('jal ra, ' + DISPATCH in text['src/native/receive/ota_dispatch_146ac.inc'], 'dispatcher call missing')
    helper = text['scripts/source-ota-epilogue.py']
    require("(0x16,17,'" + DISPATCH + "',0)" in helper and '--defsym=' + DISPATCH + '=0xd472' in helper,
            'standalone witness changed')
    aggregate = text['scripts/verify-source-aggregate.py']
    require("manifest['native_units']" in aggregate and "compact['candidate_aliases']" in aggregate and
            "'--defsym=' + k + '=' + v" in aggregate and "symbols[k]['index'] == symbols[v]['index']" in aggregate,
            'aggregate linkage evidence changed')
    compact = text['scripts/build-compact-source-layout.py']
    require('(0x14056, 0x14c8a)' in compact and '--compact-map' in compact, 'compact exclusion changed')
    candidate = text['scripts/build-v4160-source-candidate.py']
    require('dispatch21 = compile_dispatch21(args.tool_dir, out, mode, reader)' in candidate and
            'dispatch21 != raw[0][0x656:0x692]' in candidate and 'dispatch20 + dispatch21 + dispatch22' in candidate,
            'formal candidate fragment path changed')
    require(not any(u.get('curated_unit') == 'src/native/receive/ota_dispatch_146ac.inc' for u in units),
            'dispatcher unexpectedly a native unit')
    return {
        'verification': 'textual fingerprints and selected manifest fields only; no semantic verification or observed link',
        'event': {'caller': EVENT, 'selected_unit': 'state-events', 'provider': LEAF,
                  'provider_unit': 'state-leaf-reads', 'resolution': 'candidate symbol alias in relocatable aggregate'},
        'dispatcher': {'caller': DISPATCH, 'resolution': 'standalone numeric defsym witness, not provider binding',
                       'formal_candidate': 'linked fragment bytes spliced into candidate; compact region excluded'},
        'scope': 'ten pinned inputs; literal fragments are not semantic checks; no build or target execution; excluded and other graphs unknown',
    }


def load():
    pins = json.loads((HERE / 'pins.json').read_text(encoding='utf-8'))
    require(set(pins) == INPUTS, 'input inventory mismatch')
    return {path: (ROOT / path).read_bytes() for path in pins}, pins


if __name__ == '__main__':
    inputs, expected = load()
    print(json.dumps(validate(inputs, expected), indent=2))
