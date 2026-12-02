#!/usr/bin/env python3
"""Fresh offline paired compile observation; does not link or run target code."""
import importlib.util
import json
import os
import re
from pathlib import Path
import subprocess
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

fresh = decoder = prior = None
NAME = None
TYPED = b'ENTRY unsigned tsl9_feature_state_records_provider_105c4(const volatile unsigned char *);'


def project(data):
    parsed = decoder.decode(data)
    names = parsed['section_names']
    def sym(s):
        idx = s['section']
        section = names[idx] if idx < len(names) else str(idx)
        if s['name'] == NAME:
            return (NAME, 'TARGET')
        name = re.sub(r'^\$([xd])\.\d+$', r'$\1', s['name']) if s['binding'] == 0 else s['name']
        return (name, s['type'], s['binding'], s['other'], section, s['value'], s['size'])
    symbols = sorted((sym(s) for s in parsed['symbols'] if s['name'] != NAME and not (s['section'] < len(names) and names[s['section']] == fresh.TARGET)), key=repr)
    relocs = sorted(((r['source_name'], r['offset'], r['type'], sym(r['target']), r['addend']) for r in parsed['relocations'] if r['source_name'] != fresh.TARGET), key=repr)
    return symbols, relocs, parsed


def accept_owners(raw):
    comparisons = {v: fresh.split_compare(raw['original'], raw[v]) for v in ('old', 'typed')}
    fresh.require(all(v['equal'] for v in comparisons.values()), 'non-target allocated section mismatch')
    original, old, typed = (project(raw[v]) for v in ('original', 'old', 'typed'))
    fresh.require(original[:2] == old[:2] == typed[:2], 'symbol or relocation projection mismatch')
    refs = [r for r in typed[2]['relocations'] if r['target']['name'] == NAME]
    fresh.require(len(refs) == 2 and all(r['type'] == 23 and r['addend'] == 0 for r in refs), 'unexpected target HI20 references')
    fresh.require({(r['source_name'], r['offset']) for r in refs} == {('.text.tsl9_feature_external_10944', 8), ('.text.tsl9_feature_state_records_block_10bde', 6)}, 'unexpected 1094c/10be4 reference locations')
    for r in refs:
        lows = [x for x in typed[2]['relocations'] if x['source_name'] == r['source_name'] and x['type'] == 24 and x['offset'] == r['offset'] + 4]
        fresh.require(len(lows) == 1 and lows[0]['addend'] == 0 and lows[0]['target']['section'] == r['source'] and lows[0]['target']['value'] == r['offset'], 'unpaired LO12 relocation')
    ref = bytes.fromhex(comparisons['typed']['target_original_bytes_hex'])
    for variant in ('original', 'old', 'typed'):
        prior.check_target(prior.inspect(raw[variant]), 'original' if variant == 'original' else 'split', ref)
    return comparisons, typed, refs, ref


def accept_leaf(raw, ref):
    prior.check_target(prior.inspect(raw), 'leaf', ref)


def rejected(check, reason, *args):
    try:
        check(*args)
    except ValueError as exc:
        if str(exc) == reason:
            return True
        raise
    return False


def run(observer=None, *, _report=None, _context=None):
    """Observe validated bytes via observer(mode, original, typed, leaf).

    Callbacks run in C, C++ order after both modes and input pins pass, while
    temporary files still exist. Exceptions propagate; earlier callbacks cannot
    be rolled back. The immutable bytes remain usable after cleanup.
    """
    global fresh, decoder, prior, NAME
    report = _report if _report is not None else {'passed': False, 'modes': {}}
    context = _context if _context is not None else {}
    context.update(stage='helper_load', mode=None)
    fresh = load('fresh', 'experiments/v4160-105c4-fresh-split-compare-turn/observe.py')
    decoder = load('decoder', 'experiments/v4160-105c4-owner-symbol-reloc-next/check.py')
    prior = load('prior', 'experiments/v4160-105c4-addrsig-remap-next/probe.py')
    NAME = prior.NAME
    context['stage'] = 'input_pins'
    paths = {'owner': fresh.SOURCE, 'baseline': fresh.BASELINE, 'header': fresh.HEADER, 'clang': fresh.CLANG, 'receipt': fresh.RECEIPT, 'manifest': fresh.CURATED, 'leaf': ROOT / 'experiments/v4160-new-leaf-turn/leaf.c'}
    data = {k: p.read_bytes() for k, p in paths.items()}
    expected = {'owner': fresh.SRC_HASH, 'baseline': fresh.SRC_HASH, 'header': fresh.HEADER_HASH, 'clang': fresh.CLANG_HASH, 'receipt': fresh.RECEIPT_HASH, 'manifest': fresh.CURATED_HASH, 'leaf': 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'}
    need = fresh.require
    need({k: fresh.digest(v) for k, v in data.items()} == expected, 'input pin mismatch')
    need(data['owner'] == data['baseline'] and data['owner'].count(fresh.BLOCK) == 1, 'original definition mismatch')
    need(not any(os.environ.get(k) for k in fresh.BLOCKED_ENV), 'injected environment')
    receipt = json.loads(data['receipt'])
    sources = {'original': data['owner'], 'old': data['owner'].replace(fresh.BLOCK, fresh.DECL, 1), 'typed': data['owner'].replace(fresh.BLOCK, TYPED, 1), 'leaf': data['leaf'], 'negative': data['leaf'].replace(b'== 4', b'== 5')}
    need(sources['negative'] != sources['leaf'], 'negative predicate transformation failed')
    report['pins'] = expected
    handoffs = []
    with tempfile.TemporaryDirectory(prefix='typed-split-') as td:
        temp = Path(td)
        inc = temp / 'include'; inc.mkdir(); (inc / 'stdint.h').write_bytes(data['header'])
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=td, TMP=td, TMPDIR=td)
        for mode in ('c', 'cpp'):
            context.update(stage='profile', mode=mode)
            argv = receipt['modes'][mode]['commands'][0]['argv']
            need(argv[-4] == '-c' and argv[-2] == '-o', 'unexpected compile profile')
            flags = argv[1:-9]
            raw = {}; commands = {}
            for variant, source in sources.items():
                context['stage'] = 'compile_' + variant
                folder = temp / (mode + '-' + variant); folder.mkdir()
                src = folder / ('leaf.c' if variant in ('leaf', 'negative') else 'feature_state_records.c')
                obj = folder / 'unit.o'; dep = folder / 'unit.d'; src.write_bytes(source)
                extra = ['-Dleaf=' + NAME] if variant in ('leaf', 'negative') else []
                cmd = [str(fresh.CLANG), *flags, '-nostdinc', '-isystem', str(inc), *extra, '-MD', '-MF', str(dep), '-MT', 'unit.o', '-c', str(src), '-o', str(obj)]
                proc = subprocess.run(cmd, cwd=temp, env=env, capture_output=True, timeout=120)
                commands[variant] = {'argv': cmd, 'exit': proc.returncode, 'stderr': proc.stderr.decode('utf8', 'replace')}
                need(proc.returncode == 0, mode + ' ' + variant + ': ' + commands[variant]['stderr'])
                context['stage'] = 'dependencies_' + variant
                target, deps = fresh.parse_depfile(dep.read_text(encoding='utf8'))
                wanted = {fresh.canonical(src)} | ({fresh.canonical(inc / 'stdint.h')} if variant not in ('leaf', 'negative') else set())
                need(target == 'unit.o' and {fresh.canonical(p) for p in deps} == wanted, 'unexpected dependencies')
                need(src.read_bytes() == source and (inc / 'stdint.h').read_bytes() == data['header'], 'temporary input changed')
                raw[variant] = obj.read_bytes()
            context['stage'] = 'owner_validation'
            comparisons, typed, refs, ref = accept_owners(raw)
            context['stage'] = 'leaf_validation'
            accept_leaf(raw['leaf'], ref)
            context['stage'] = 'mutation_controls'
            negative = prior.inspect(raw['negative'])
            # Change the first target HI20 to the null symbol without changing its type.
            rel = refs[0]
            mutated = bytearray(raw['typed'])
            shoff = struct.unpack_from('<I', mutated, 32)[0]
            rela_offset = struct.unpack_from('<I', mutated, shoff + 40 * rel['section'] + 16)[0]
            info_offset = rela_offset + 12 * rel['index'] + 4
            struct.pack_into('<I', mutated, info_offset, rel['type'])
            need(rejected(accept_owners, 'symbol or relocation projection mismatch', {**raw, 'typed': bytes(mutated)}), 'relocation target mutant not detected')
            bad = bytes.fromhex(next(s['raw'] for s in negative['sections'] if s['name'] == '.leaf'))
            need(rejected(accept_leaf, 'target bytes', raw['negative'], ref), 'predicate mutant not detected')
            name, mutant = fresh.mutate_non_target(raw['typed'])
            need(rejected(accept_owners, 'non-target allocated section mismatch', {**raw, 'typed': mutant}), 'byte mutant not detected')
            context['stage'] = 'conflict_control'
            conflict = temp / ('conflict-' + mode + '.c')
            conflict.write_bytes(data['owner'].replace(fresh.BLOCK, TYPED + b'\n' + fresh.BLOCK, 1))
            cmd = [str(fresh.CLANG), *flags, '-nostdinc', '-isystem', str(inc), '-fsyntax-only', str(conflict)]
            proc = subprocess.run(cmd, cwd=temp, env=env, capture_output=True, timeout=120)
            diagnostic = proc.stderr.decode('utf8', 'replace')
            need(proc.returncode != 0 and ('conflicting types' in diagnostic or 'different return type' in diagnostic or 'functions that differ only in their return type' in diagnostic), 'conflicting declaration control did not fail as expected: ' + diagnostic)
            handoffs.append((mode, raw['original'], raw['typed'], raw['leaf']))
            report['modes'][mode] = {'profile': {'receipt_flags': flags, 'include_flags': ['-nostdinc', '-isystem', str(inc)], 'leaf_flags': ['-Dleaf=' + NAME]}, 'handoff_sha256': {v: fresh.digest(raw[v]) for v in ('original', 'typed', 'leaf')}, 'conflict_exit': proc.returncode, 'conflict_diagnostic': diagnostic, 'relocation_mutant_rejected': True, 'predicate_mutant_rejected': True, 'byte_mutant_rejected': True, 'object_sha256': {v: fresh.digest(b) for v, b in raw.items()}, 'comparisons': comparisons, 'symbol_projection_equal': True, 'relocation_projection_equal': True, 'target_checks_passed': True, 'commands': commands, 'non_target_alloc_match': True, 'symbols_projected': len(typed[0]), 'relocations_projected': len(typed[1]), 'references': [{'source': r['source_name'], 'offset': r['offset'], 'type': r['type'], 'addend': r['addend']} for r in refs], 'target_hex': ref.hex(), 'negative_target_hex': bad.hex(), 'byte_mutant_section': name}
        context.update(stage='input_recheck', mode=None)
        need(all(paths[k].read_bytes() == v for k, v in data.items()), 'input changed')
        if observer is not None:
            for handoff in handoffs:
                context.update(stage='observer', mode=handoff[0])
                observer(*handoff)
    report['passed'] = True
    return report


def main():
    report = {'passed': False, 'modes': {}}
    context = {'stage': 'initialization', 'mode': None}
    try:
        run(_report=report, _context=context)
    except Exception as exc:
        report['error'] = {'type': type(exc).__name__, 'message': str(exc), **context}
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1

if __name__ == '__main__':
    sys.exit(main())
