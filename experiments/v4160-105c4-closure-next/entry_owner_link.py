#!/usr/bin/env python3
"""Bridge the closure-checked objects into the existing conditional selected link."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.dont_write_bytecode = True
import real_contract_gap as gap

OTHER = Path(__file__).resolve().parents[1] / 'v4160-105c4-real-object-contract-next'
sys.path.insert(0, str(OTHER))
import aggregate_insert_probe as aggregate
import entry_owner_observer as selected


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
    grid = [u['name'] for u in units if u['curated_unit'] == 'src/native/receive/grid_read_windows.c']
    require(len(grid) == 1 and sum(u['name'] == grid[0] for u in units) == 1, 'grid unit inventory')
    require(sha(aggregate.PARSER.read_bytes()) == aggregate.PARSER_SHA, 'parser pin')
    ELF = runpy.run_path(str(aggregate.PARSER))['ELF']
    reference = snapshot['bin'][0x19ed8 - 0x8000:0x1a088 - 0x8000]
    require(len(reference) == 432, 'grid reference bounds')
    grid_inputs = {}
    for mode in triples:
        folder = baseline / mode / grid[0]
        path = folder / 'localized.o'
        path = path if path.is_file() else folder / 'unit.o'
        require(path.is_file(), mode + ': grid baseline input missing')
        raw = path.read_bytes()
        obj = ELF(path)
        sections = [s for s in obj.sections if s['name'] == selected.TRIPLE_DATA]
        owners = [s for s in obj.symbols if s['name'] == selected.TRIPLE_OWNER]
        require(len(sections) == len(owners) == 1, mode + ': grid input owner inventory')
        section, symbol = sections[0], owners[0]
        require((symbol['index'], symbol['value'], symbol['size'], symbol['info'], symbol['other']) ==
                (section['index'], 0, 432, 0x11, 0) and section['size'] == 432,
                mode + ': grid input owner attributes')
        require(obj.data(section) == reference and path.read_bytes() == raw,
                mode + ': grid input bytes differ from BIN or changed')
        grid_inputs[mode] = {'path': path, 'bytes': raw, 'uses': []}
    consumed = {mode: set() for mode in triples}
    injected = {}
    baseline_uses = {mode: 0 for mode in triples}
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
            if '-r' in texts and '--no-relax' in texts and '-o' in texts:
                out = Path(args[texts.index('-o') + 1])
                mode = out.parent.name
                if mode in triples and out.name == 'baseline.o':
                    folder = baseline / mode / owner[0]
                    old = folder / 'localized.o'
                    old = old if old.is_file() else folder / 'unit.o'
                    require(baseline_uses[mode] == 0, mode + ': duplicate baseline link')
                    require(sum(Path(str(x)) == old for x in args) == 1,
                            mode + ': baseline owner input missing or duplicated')
                    require(originals[mode].read_bytes() == triples[mode]['original'],
                            mode + ': closure original tempfile changed')
                    args = [originals[mode] if Path(str(x)) == old else x for x in args]
                    baseline_uses[mode] += 1
            # Check the actual input at each baseline/candidate aggregate invocation,
            # before the linker reads it; the manifest identifies the selected unit.
            if '-r' in texts and '--no-relax' in texts:
                for mode, item in grid_inputs.items():
                    count = sum(Path(str(x)) == item['path'] for x in args)
                    if count:
                        require(count == 1 and item['path'].read_bytes() == item['bytes'],
                                mode + ': grid aggregate input changed or duplicated')
                        out = Path(args[texts.index('-o') + 1])
                        if out.parent.name == mode and out.name in ('baseline.o', 'candidate.o'):
                            require(out.name not in item['uses'], mode + ': duplicate grid aggregate link')
                            item['uses'].append(out.name)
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
    require(all(count == 1 for count in baseline_uses.values()), 'baseline owner replacement incomplete')
    require(all(v == {'split.o', 'leaf.o'} for v in consumed.values()), 'incomplete object use')
    require(all(set(item['uses']) == {'baseline.o', 'candidate.o'} and item['path'].read_bytes() == item['bytes']
                for item in grid_inputs.values()), 'grid aggregate input use incomplete or changed')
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
            'grid_pool_baseline_inputs': {mode: {'manifest_unit': grid[0], 'path': str(item['path']),
                'sha256': sha(item['bytes']), 'aggregate_invocations': item['uses'],
                'owner': selected.TRIPLE_OWNER, 'section': selected.TRIPLE_DATA,
                'section_offset': 0, 'size': 432, 'bin_address': 0x19ed8,
                'bin_bytes_equal': True} for mode, item in grid_inputs.items()},
            'limitations': ['Saved other aggregate inputs are locally trusted, not closure-verified.',
                            'Three numeric witnesses (0x40000, 0x1a69c and entry dependency 0x9c4a), four linker-defined aliases and GP are artificial; strict undefined links fail.',
                            'The 0x1a078 alias has only 16 bytes remaining in its pool; wider access is not validated.',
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
