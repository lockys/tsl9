#!/usr/bin/env python3
"""Bridge the closure-checked objects into the existing conditional selected link."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.dont_write_bytecode = True
import real_contract_gap as gap

OTHER = Path(__file__).resolve().parents[1] / 'v4160-105c4-real-object-contract-next'
sys.path.insert(0, str(OTHER))
import aggregate_insert_probe as aggregate
import aggregate_dual_owner_observer as selected


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(baseline):
    temp_root = Path(tempfile.gettempdir()).resolve(strict=True)
    require(not temp_root.is_relative_to(gap.closure.ROOT.resolve()), 'temporary directory inside worktree')
    baseline = Path(baseline).resolve(strict=True)
    triples = {}
    original_check = gap.check_triple
    def capture(actual, helper, raw):
        result = original_check(actual, helper, raw)
        language = ('c', 'cpp')[len(triples)]
        triples[language] = dict(raw)
        return result
    with patch.object(gap, 'check_triple', side_effect=capture):
        closure_report = gap.run()
    require(set(triples) == {'c', 'cpp'}, 'closure triple inventory')
    helper = aggregate.survey.load_helper()
    snapshot = helper.snapshot()
    manifest = json.loads(snapshot['manifest'])
    units = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
    owner = [u['name'] for u in units if u['curated_unit'] == 'src/native/receive/feature_state_records.c']
    require(len(owner) == 1, 'owner inventory')
    consumed = {mode: set() for mode in triples}
    injected = {}
    original_run = aggregate.run
    with tempfile.TemporaryDirectory(prefix='same-object-105c4-') as tmp:
        temp = Path(tmp)
        originals = {}
        for mode, triple in triples.items():
            p = temp / (mode + '-original.o')
            p.write_bytes(triple['original'])
            originals[mode] = p
            folder = baseline / mode / owner[0]
            old = folder / 'localized.o'
            old = old if old.is_file() else folder / 'unit.o'
            require(old.is_file() and old.read_bytes() == triple['original'],
                    mode + ': saved baseline owner differs from closure-checked original')
        def inject(command):
            args = list(command)
            texts = [str(x) for x in args]
            if '-c' in texts:
                out = Path(args[texts.index('-o') + 1])
                mode, name = out.parent.name, out.name
                if name in ('split.o', 'leaf.o'):
                    require(mode in triples and name not in consumed[mode], 'duplicate compile interception')
                    content = triples[mode][name[:-2]]
                    out.write_bytes(content)
                    require(out.read_bytes() == content, 'injected object mismatch')
                    consumed[mode].add(name)
                    injected[out] = content
                    return
            for path, content in injected.items():
                require(path.read_bytes() == content, 'injected object changed')
            # Replace the original owner in the baseline aggregate link by the exact
            # closure-captured bytes, not merely a separately compiled equivalent.
            for mode in triples:
                folder = baseline / mode / owner[0]
                old = folder / 'localized.o'
                old = old if old.is_file() else folder / 'unit.o'
                args = [originals[mode] if Path(str(x)) == old else x for x in args]
            return original_run(args)
        def observe(mode, old, new, work, ELF, linker, mapping):
            require(consumed[mode] == {'split.o', 'leaf.o'}, 'captured objects not consumed')
            for path, content in injected.items():
                require(path.read_bytes() == content, 'injected object changed')
            result = selected.observe(mode, old, new, work, ELF, linker, mapping)
            require(result['bin_comparison']['different_bytes'] == 0, 'selected BIN differences')
            require(result['linker_sha256'] == 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f', 'linker pin')
            return result
        with patch.object(aggregate, 'run', side_effect=inject):
            result = aggregate.experiment(baseline, placed_observer=observe)
    require(all(v == {'split.o', 'leaf.o'} for v in consumed.values()), 'incomplete object use')
    fields = ('other_allocated_sections_equal', 'target_incoming_relocations_equal',
              'all_relocation_projections_equal', 'relocation_header_projections_equal',
              'global_weak_undefined_names_equal', 'alias_other_allocated_sections_equal',
              'alias_relocation_projection_equal', 'alias_relocation_header_projection_equal',
              'alias_undefined_names_equal')
    require(isinstance(result, dict) and isinstance(result.get('cases'), dict), 'aggregate cases missing')
    for mode in ('c', 'cpp'):
        case = result['cases'].get(mode)
        require(isinstance(case, dict), mode + ': aggregate case missing')
        for field in fields:
            require(case.get(field) is True, mode + ': aggregate comparison failed: ' + field)
    return {'status': 'CONDITIONAL_SELECTED_LINK_PASS', 'passed': False, 'flashable': False,
            'closure_contract': closure_report, 'selected_link': result,
            'limitations': ['Saved other aggregate inputs are locally trusted, not closure-verified.',
                            'Four witness addresses, two linker-defined aliases and GP are artificial; strict undefined links fail.',
                            'The 0x1a638 owner proves only a 48-byte window.',
                            'Closure captures object bytes and recreates files; it does not preserve the same file or object identity.',
                            'No PT_LOAD, complete image, runtime or ABI approval.',
                            'Hashes and local pins do not establish source/tool provenance.']}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', required=True, type=Path)
    args = p.parse_args()
    try:
        result = run(args.baseline)
        code = 0
    except Exception as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False,
                  'error_type': type(exc).__name__, 'error': str(exc)}
        code = 1
    print(json.dumps(result, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
