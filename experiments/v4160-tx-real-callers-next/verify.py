#!/usr/bin/env python3
"""Bounded offline inventory and private target-symbol mutation; not a link proof."""
import hashlib
import json
from pathlib import Path
import runpy
import struct
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SURVEY = ROOT / 'experiments/v4160-symbolic-direct-full-next/survey_tx.py'
PARSER = ROOT / 'src/native/tx_candidate/postpass/elf32.py'
BASE = ROOT / 'experiments/v4160-a968-formal-sandbox/run-02/aggregate-baseline'
TARGET = 'tsl9_filter_external_8a56'
EXPECTED = [
    ('.text.tsl9_filter_emit_8358', 16, 45, 0, TARGET),
    ('.text.tsl9_events_13b2c', 4, 17, 0, TARGET),
    ('.text.tsl9_events_13b78', 8, 17, 0, TARGET),
    ('.text.tsl9_events_13c2a', 4, 17, 0, TARGET),
    ('.text.tsl9_callback_flow_block_13598', 16, 17, 0, TARGET),
    ('.text.tsl9_ota_replies_block_9bd6', 10, 17, 0, TARGET),
    ('.text.tsl9_ota_replies_block_13ea4', 8, 17, 0, TARGET),
    ('.text.tsl9_callback_completion_block_840c', 16, 45, 0, TARGET),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tuples(obj, owners):
    return [(r['owner'], r['offset'], r['type'], r['addend'], r['symbol']['name'])
            for r in obj.relocations if r['owner'] in owners and r['symbol']['name'] == TARGET]


def main():
    survey_module = runpy.run_path(str(SURVEY))
    pins = survey_module['PINS']
    ELF = runpy.run_path(str(PARSER))['ELF']
    survey = survey_module['survey'](BASE)
    inputs = [SURVEY, PARSER, ROOT / 'src/compact-layout.json',
              ROOT / 'experiments/v4160-tx-split-symbol-compat-next/tx.c'] + [BASE / name for name in pins]
    before = {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in inputs}
    results = {}
    with tempfile.TemporaryDirectory(prefix='private-', dir=HERE) as temp:
        private = Path(temp) / 'aggregate.o'
        for name, pin in pins.items():
            raw = (BASE / name).read_bytes()
            require(sha(raw) == pin, 'aggregate identity mismatch: ' + name)
            private.write_bytes(raw)
            original = ELF(private)
            case = survey['cases'][name]
            rows = [(r['owner'], r['offset'], r['type'], r['addend'], r['symbol']['name']) for r in case['incoming']]
            require(rows == EXPECTED, 'incoming inventory mismatch')
            names = {r['name'] for r in case['sections']}
            require(len(names) == 13, 'TX section count')
            matches = [s for s in original.symbols if s['name'] == TARGET]
            require(len(matches) == 1 and original.sections[matches[0]['index']]['name'] in names, 'target definition ownership')
            symtab = [s for s in original.sections if s['type'] == 2]
            require(len(symtab) == 1, 'expected one symbol table')
            entries = original.symbol_tables[symtab[0]['index']]
            positions = [i for i, s in enumerate(entries) if s['name'] == TARGET]
            require(len(positions) == 1, 'target symbol table entry')
            at = symtab[0]['offset'] + positions[0] * 16
            modified = bytearray(raw)
            # ELF32 st_value and st_shndx only; preserve name, size, binding/type, visibility.
            struct.pack_into('<I', modified, at + 4, 0)
            struct.pack_into('<H', modified, at + 14, 0)
            require(all(raw[i] == modified[i] for i in range(len(raw)) if not (at + 4 <= i < at + 8 or at + 14 <= i < at + 16)), 'out-of-scope mutation')
            private.write_bytes(modified)
            changed = ELF(private)
            changed_target = [s for s in changed.symbols if s['name'] == TARGET]
            require(len(changed_target) == 1 and changed_target[0]['index'] == 0 and changed_target[0]['value'] == 0, 'target not undefined')
            owners = {r[0] for r in EXPECTED}
            require(tuples(original, owners) == EXPECTED and tuples(changed, owners) == EXPECTED, 'caller relocation mismatch')
            require(all(original.data(original.byname[n]) == changed.data(changed.byname[n]) for n in owners), 'caller bytes changed')
            # Negative attribution: relocation mutation must fail the tuple comparison itself.
            relsec = next(s for s in original.sections if s['type'] == 4 and original.sections[s['info']]['name'] == EXPECTED[0][0])
            bad = bytearray(modified)
            # Find the actual target relocation via the symbol index, then alter only its addend.
            hits = [off for off in range(relsec['offset'], relsec['offset'] + relsec['size'], 12)
                    if struct.unpack_from('<I', bad, off)[0] == EXPECTED[0][1]
                    and struct.unpack_from('<I', bad, off + 4)[0] >> 8 == positions[0]]
            require(len(hits) == 1, 'negative relocation selection')
            struct.pack_into('<i', bad, hits[0] + 8, 1)
            private.write_bytes(bad)
            require(tuples(ELF(private), owners) != EXPECTED, 'mutated relocation accepted')
            results[name] = {'aggregate_sha256': pin, 'target_undefined_private_sha256': sha(modified),
                             'tx_sections_retained': len(names), 'incoming_before_after': rows,
                             'caller_bytes_unchanged': len(owners), 'negative': 'addend mismatch detected'}
    require(before == {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in inputs}, 'input identity changed')
    print(json.dumps({'status': 'PARTIAL_NOT_LINK_PROOF', 'passed': False, 'results': results,
                      'inputs_sha256_before_after': before}, indent=2))


if __name__ == '__main__':
    main()
