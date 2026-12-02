#!/usr/bin/env python3
"""Capture the observer's actual baseline and candidate ET_REL objects while they exist.

Offline diagnostic only. The returned paths live until the context exits.
The parent observer is patched only for the duration of this single-threaded call.
"""
import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'v4160-symbolic-direct-full-next/fresh_aggregate_tx_probe_v2.py'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def validate(path, expected_sha, report, ELF, parent):
    """Check identity against a trusted digest and selected structural invariants.

    A digest computed from the object being checked does not authenticate TX bytes.
    """
    raw = path.read_bytes()
    require(sha(raw) == expected_sha, 'combined SHA-256 mismatch')
    obj = ELF(path)
    require(obj.kind == 1, 'combined object is not ET_REL')
    names = {row['name'] for row in report['sections']}
    require(len(names) == 13, 'expected 13 original TX sections')
    require(not names.intersection(obj.byname), 'original TX section remains')
    tx = obj.byname['.text.tx']
    require((tx['type'], tx['size']) == (1, 280), 'TX section inventory mismatch')
    parent['P']['check_ram_relocations'](obj, True)
    projected = report['projected_symbols']
    require(len(projected) == 13, 'expected 13 projected definitions')
    for name, (offset, size, info, other) in projected.items():
        matches = [s for s in obj.symbols if s['name'] == name]
        require(len(matches) == 1 and (matches[0]['index'], matches[0]['value'], matches[0]['size'], matches[0]['info'], matches[0]['other']) == (tx['index'], offset, size, info, other), 'projected definition mismatch: ' + name)
    expected = sorted((r['owner'], r['offset'], r['type'], r['addend'], r['symbol']['name']) for r in report['incoming'])
    require(len(expected) == 8, 'expected 8 incoming relocations')
    parent['P']['check_incoming'](obj, expected, names | {'.text.tx'}, True)
    return {'sha256': sha(raw), 'size': len(raw), 'elf_type': obj.kind,
            'sections': len(obj.sections), 'allocated_sections': sum(bool(s['flags'] & 2) for s in obj.sections),
            'relocations': len(obj.relocations), 'removed_tx_sections': sorted(names),
            'tx_size': tx['size'], 'projected_definitions': len(projected), 'incoming': expected}


def check_stripped(source, before, report, parent):
    names = {row['name'] for row in report['sections']}
    require(source.kind == 1 and before.kind == 1, 'source or stripped object is not ET_REL')
    require(len(names) == 13 and not names.intersection(before.byname), 'stripped TX inventory mismatch')
    for sec in source.sections:
        if sec['name'] in names or not sec['flags'] & 2:
            continue
        require(sec['name'] in before.byname, 'allocated section removed')
        dst = before.byname[sec['name']]
        require(all(sec[k] == dst[k] for k in ('type', 'flags', 'size', 'alignment')) and
                (sec['type'] == 8 or source.data(sec) == before.data(dst)), 'allocated section changed')
    parent['check_strip_symbols'](source, before, names)
    indices = {source.byname[name]['index'] for name in names}
    projected = report['projected_symbols']
    fingerprint, relocations = parent['P']['fingerprint'], parent['relocations']
    original = sorted(fingerprint(source, r) for r in relocations(source)
                      if r[0] not in names and r[5]['index'] not in indices)
    stripped = sorted(fingerprint(before, r) for r in relocations(before)
                      if not (r[5]['index'] == 0 and r[5]['name'] in projected))
    require(original == stripped, 'non-TX relocation changed')
    expected = sorted((r['owner'], r['offset'], r['type'], r['addend'], r['symbol']['name']) for r in report['incoming'])
    require(len(expected) == 8, 'expected 8 incoming relocations')
    parent['P']['check_incoming'](before, expected, names, False)


def verify_captured(item, parent):
    """Revalidate both mutable paths immediately before a consumer uses them."""
    require(sha(item['stripped_path'].read_bytes()) == item['inventory']['stripped_sha256'],
            'stripped SHA-256 mismatch')
    return validate(item['path'], item['inventory']['sha256'], item['report'], item['ELF'], parent)


@contextmanager
def capture(baseline, tools, observer_record=None, *, object_supplier=None):
    parent = runpy.run_path(str(PARENT))
    aggregate = parent['aggregate']
    original = aggregate.experiment
    captured = {}
    with tempfile.TemporaryDirectory(prefix='baseline-tx-bridge-') as tmp:
        directory = Path(tmp)
        def experiment(base, observer):
            def wrapped(mode, baseline_obj, candidate_obj, work, ELF, ld, mapping):
                reports = observer(mode, baseline_obj, candidate_obj, work, ELF, ld, mapping)
                if observer_record is not None:
                    observer_record(mode, baseline_obj, candidate_obj, work)
                require(mode not in captured, 'duplicate observer mode')
                # Copy both while the parent's temporary directory still exists.
                items = {}
                for label, input_obj in (('baseline', baseline_obj), ('candidate', candidate_obj)):
                    report = reports[label]
                    data = (work / (label + '-combined.o')).read_bytes()
                    require(sha(data) == report['combined_sha256'], 'observer SHA-256 mismatch')
                    dest = directory / (mode + '-' + label + '-combined.o')
                    dest.write_bytes(data)
                    stripped = directory / (mode + '-' + label + '-stripped.o')
                    stripped.write_bytes((work / (label + '-stripped.o')).read_bytes())
                    source, before, out = ELF(input_obj), ELF(stripped), ELF(dest)
                    require(sha(source.raw) == report['input_sha256'], label + ' input SHA-256 mismatch')
                    check_stripped(source, before, report, parent)
                    parent['P']['check_preserved'](before, out, report['projected_symbols'])
                    inventory = validate(dest, report['combined_sha256'], report, ELF, parent)
                    inventory['input_sha256'] = sha(source.raw)
                    inventory['stripped_sha256'] = sha(before.raw)
                    inventory['stripped_sections'] = len(before.sections)
                    items[label] = {'path': dest, 'stripped_path': stripped, 'inventory': inventory, 'report': report, 'ELF': ELF}
                captured[mode] = items['baseline']
                captured[mode]['candidate'] = items['candidate']
                return reports
            if object_supplier is None:
                return original(base, wrapped)
            return original(base, wrapped, object_supplier=object_supplier)
        aggregate.experiment = experiment
        try:
            result = parent['execute'](baseline, tools)
        finally:
            aggregate.experiment = original
        require(set(captured) == {'c', 'cpp'}, 'missing baseline observer mode')
        assessment = runpy.run_path(str(HERE / 'preflight.py'))['assess'](result)
        # Paths are diagnostic-only regardless of the parent assessment.
        for item in captured.values():
            item['diagnostic_only'] = True
            item['parent_assessment'] = assessment
        # Confirm the files outlived the parent and can be passed to a later linker.
        for item in captured.values():
            verify_captured(item, parent)
            verify_captured(item['candidate'], parent)
        yield captured, result, parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baseline', required=True, type=Path)
    ap.add_argument('--tool-dir', required=True, type=Path)
    args = ap.parse_args()
    try:
        with capture(args.baseline, args.tool_dir) as (items, parent_result, _):
            preflight = runpy.run_path(str(HERE / 'preflight.py'))
            status = preflight['assess'](parent_result)
            result = {'status': status['status'], 'diagnostic_only': True, 'passed': False,
                      'flashable': False, 'co_link_performed': False,
                      'parent_comparison_failures': status['comparison_failures'],
                      'parent_comparisons': status['comparisons'],
                      'baseline': {mode: item['inventory'] for mode, item in items.items()},
                      'candidate': {mode: item['candidate']['inventory'] for mode, item in items.items()}}
    except Exception as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'diagnostic_only': True, 'passed': False, 'flashable': False,
                  'co_link_performed': False, 'error_type': type(exc).__name__, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
