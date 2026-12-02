#!/usr/bin/env python3
"""Fresh aggregate ET_REL substitution observer; not a placed graph or firmware build."""
import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'experiments/v4160-105c4-real-object-contract-next'))
import aggregate_insert_probe as aggregate
P = runpy.run_path(str(HERE / 'strip_tx_probe.py'))
S = P['SURVEY']
C = P['COMPAT']
require = P['require']
relocations = P['relocations']


def retained_symbols(obj, excluded):
    return Counter((obj.sections[s['index']]['name'], s['name'], s['value'], s['size'], s['info'], s['other'])
                   for s in obj.symbols if 0 < s['index'] < len(obj.sections)
                   and obj.sections[s['index']]['flags'] & 2
                   and obj.sections[s['index']]['name'] not in excluded)


def check_strip_symbols(before, after, excluded):
    require(retained_symbols(before, excluded) == retained_symbols(after, excluded),
            'retained allocated symbols changed during strip')


def execute(baseline, tools):
    def tool(name):
        path = tools / (name + '.exe')
        require(path.is_file(), 'missing tool: ' + str(path))
        return str(path.resolve())
    def run(*args):
        p = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=120)
        require(p.returncode == 0, 'tool failed: ' + p.stderr[-3000:])
    tree = ast.parse(C['PROFILE'].read_text(encoding='utf-8'))
    assigns = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assigns['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assigns['common']), '<profile>', 'eval'), env)

    def observer(mode, baseline_obj, candidate_obj, directory, ELF, ld, mapping):
        flags = [*common, '-x', 'c++' if mode == 'cpp' else 'c', '-std=c++17' if mode == 'cpp' else '-std=c11'] + (['-fno-exceptions'] if mode == 'cpp' else [])
        tx, ram = directory / 'fresh-tx.o', directory / 'fresh-ram.o'
        run(tool('clang'), *flags, '-c', C['SOURCE'], '-o', tx)
        run(tool('clang'), *flags, '-c', C['RAM'], '-o', ram)
        txobj = ELF(tx)
        P['check_ram_relocations'](txobj, False)
        reports = {}
        # The candidate intentionally owns .leaf instead of the stock 105c4
        # section, so the whole-layout planner rejects it. Select the TX rows
        # from the fresh stock plan, then independently validate the candidate.
        stock_case = S['inventory'](ELF(baseline_obj), mapping)
        for label, path in [('baseline', baseline_obj), ('candidate', candidate_obj)]:
            obj = ELF(path)
            require(obj.kind == 1, 'aggregate is not ET_REL')
            rows = []
            for original in stock_case['sections']:
                row = dict(original)
                sec = obj.byname[row['name']]
                require(sec['type'] == 1 and sec['size'] == row['size'], 'TX section type/size')
                row['input_sha256'] = hashlib.sha256(obj.data(sec)).hexdigest()
                rows.append(row)
            selected_indices = {obj.byname[r['name']]['index'] for r in rows}
            symbols = [{'section': obj.sections[s['index']]['name'], **s} for s in obj.symbols if s['index'] in selected_indices]
            require(all(s['value'] <= obj.sections[s['index']]['size'] for s in symbols), 'TX symbol out of bounds')
            case = {'sections': rows, 'symbols': symbols, 'incoming': [], 'internal': [], 'outgoing': []}
            for r in obj.relocations:
                source, target = r['owner'] in {x['name'] for x in rows}, r['symbol']['index'] in selected_indices
                if source or target:
                    case['internal' if source and target else 'outgoing' if source else 'incoming'].append({'owner': r['owner'], 'offset': r['offset'], 'type': r['type'], 'addend': r['addend'], 'symbol': r['symbol']})
            names = {r['name'] for r in case['sections']}
            indices = {obj.byname[n]['index'] for n in names}
            tables = [s for s in obj.sections if s['type'] == 2]
            require(len(tables) == 1, 'expected one symbol table')
            tab = tables[0]
            syms = obj.symbol_tables[tab['index']]
            globals_ = [(i, s) for i, s in enumerate(syms) if s['index'] in indices and s['info'] >> 4 == 1]
            require(len(globals_) == 13, 'expected 13 global definitions')
            rel = relocations(obj)
            incoming = [r for r in rel if r[0] not in names and r[5]['index'] in indices]
            internal = [r for r in rel if r[0] in names and r[5]['index'] in indices]
            require(len(incoming) == 8 and len(internal) == 9, 'unexpected TX relocation inventory')
            require(all(r[4] in {i for i, _ in globals_} for r in incoming), 'incoming relocation targets non-global ordinal')
            require(all(r[5]['index'] in indices for r in rel if r[0] in names), 'unexpected TX outgoing relocation')
            raw = bytearray(obj.raw)
            for i, _ in globals_:
                pos = tab['offset'] + i * 16
                struct.pack_into('<I', raw, pos + 4, 0)
                struct.pack_into('<H', raw, pos + 14, 0)
            editable, stripped, combined = (directory / (label + '-' + n + '.o') for n in ('editable', 'stripped', 'combined'))
            editable.write_bytes(raw)
            run(tool('llvm-objcopy'), *['--remove-section=' + n for n in sorted(names)], editable, stripped)
            after = ELF(stripped)
            require(not any(n in after.byname for n in names), 'TX section remains')
            for sec in obj.sections:
                if sec['name'] in names or not sec['flags'] & 2:
                    continue
                require(sec['name'] in after.byname, 'allocated section removed')
                dst = after.byname[sec['name']]
                require(all(sec[k] == dst[k] for k in ('type', 'flags', 'size', 'alignment')) and (sec['type'] == 8 or obj.data(sec) == after.data(dst)), 'allocated section changed')
            check_strip_symbols(obj, after, names)
            retained_ordinals = [i for i, s in enumerate(after.symbol_tables[after.byname['.symtab']['index']])
                                 if 0 < s['index'] < len(after.sections)
                                 and after.sections[s['index']]['flags'] & 2]
            require(retained_ordinals, 'no retained symbol for strip mutation')
            mutated = bytearray(after.raw)
            struct.pack_into('<I', mutated, after.byname['.symtab']['offset'] + retained_ordinals[0] * 16 + 4,
                             (after.symbol_tables[after.byname['.symtab']['index']][retained_ordinals[0]]['value'] + 1) & 0xffffffff)
            strip_mutant = directory / (label + '-strip-symbol-mutant.o')
            strip_mutant.write_bytes(mutated)
            P['rejected']('retained strip symbol', lambda: check_strip_symbols(obj, ELF(strip_mutant), names),
                          'retained allocated symbols changed during strip')
            projected = C['projected'](case)
            require(set(projected) == {s['name'] for _, s in globals_}, 'projected symbol inventory mismatch')
            before_other = sorted(P['fingerprint'](obj, r) for r in rel if r[0] not in names and r[5]['index'] not in indices)
            after_other = sorted(P['fingerprint'](after, r) for r in relocations(after) if not (r[5]['index'] == 0 and r[5]['name'] in projected))
            require(before_other == after_other, 'non-TX relocation changed')
            before_in = sorted((r[0], r[1], r[2], r[3], r[5]['name']) for r in incoming)
            P['check_incoming'](after, before_in, names, False)
            C['check_symbols'](txobj, projected)
            run(tool('ld.lld'), '-r', stripped, tx, ram, '-o', combined)
            out = ELF(combined)
            P['check_ram_relocations'](out, True)
            P['check_preserved'](after, out, projected)
            txsec = out.byname['.text.tx']
            for name, (offset, size, info, other) in projected.items():
                found = [s for s in out.symbols if s['name'] == name]
                require(len(found) == 1 and (found[0]['index'], found[0]['value'], found[0]['size'], found[0]['info'], found[0]['other']) == (txsec['index'], offset, size, info, other), 'combined alias: ' + name)
            P['check_incoming'](out, before_in, names | {'.text.tx'}, True)
            mutant = directory / (label + '-mutant.o')
            inbound = lambda owner, offset, kind, symbol: owner not in names | {'.text.tx'} and symbol['index'] == txsec['index']
            for field in ('ordinal', 'addend'):
                P['mutate_relocation'](out, mutant, inbound, field, 0)
                P['rejected']('incoming ' + field, lambda: P['check_incoming'](ELF(mutant), before_in, names | {'.text.tx'}, True), 'incoming relocation changed')
            retained = lambda owner, offset, kind, symbol: owner not in {'.text.tx', '.bss.tsl9_tx_storage'} and symbol['name'] not in projected
            P['mutate_relocation'](out, mutant, retained, 'remove')
            P['rejected']('retained relocation', lambda: P['check_preserved'](after, ELF(mutant), projected), 'retained relocations changed')
            P['mutate_relocation'](txobj, mutant, lambda owner, offset, kind, symbol: owner == '.text.tx' and offset == 128, 'ordinal', 0)
            P['rejected']('RAM reference', lambda: P['check_ram_relocations'](ELF(mutant), False), 'TX RAM relocation inventory')
            for missing, inputs, check, message in [('ram', [stripped, tx], lambda e: P['check_ram_relocations'](e, True), '.bss.tsl9_tx_storage'), ('tx', [stripped, ram], lambda e: P['check_incoming'](e, before_in, names | {'.text.tx'}, True), '.text.tx')]:
                missing_path = directory / (label + '-missing-' + missing + '.o')
                run(tool('ld.lld'), '-r', *inputs, '-o', missing_path)
                P['rejected']('missing ' + missing, lambda: check(ELF(missing_path)), message)
            for name, inputs, symbol in [('ram', [ram, ram], C['NAME']), ('tx', [tx, tx], sorted(projected)[0])]:
                p = subprocess.run([tool('ld.lld'), '-r', str(stripped), *map(str, inputs), '-o', str(directory / (label + '-dup.o'))], capture_output=True, text=True)
                require(p.returncode != 0 and 'duplicate symbol' in p.stderr and symbol in p.stderr, 'duplicate ' + name + ' not rejected')
            reports[label] = {'input_sha256': hashlib.sha256(obj.raw).hexdigest(), 'sections': case['sections'], 'original_symbols': case['symbols'], 'incoming': case['incoming'], 'internal': case['internal'], 'outgoing': case['outgoing'], 'retained_allocated_sections': sum(bool(s['flags'] & 2) for s in after.sections), 'retained_relocations': len(before_other), 'retained_allocated_symbols': sum(retained_symbols(obj, names).values()), 'projected_symbols': projected, 'ram_relocations': [P['fingerprint'](out, r) for r in relocations(out) if r[0] == '.text.tx'], 'combined_sha256': hashlib.sha256(out.raw).hexdigest(), 'negatives': ['retained strip symbol changed', 'incoming ordinal', 'incoming addend', 'retained relocation removed', 'wrong RAM reference', 'missing RAM', 'missing TX', 'duplicate RAM', 'duplicate TX']}
        a, b = reports['baseline'], reports['candidate']
        reports['comparison'] = {
            'tx_sections_equal': a['sections'] == b['sections'],
            'tx_symbol_inventory_equal': a['original_symbols'] == b['original_symbols'],
            'incoming_equal': a['incoming'] == b['incoming'],
            'internal_equal': a['internal'] == b['internal'],
            'outgoing_equal': a['outgoing'] == b['outgoing'],
            'projected_symbols_equal': a['projected_symbols'] == b['projected_symbols'],
            'ram_relocations_equal': a['ram_relocations'] == b['ram_relocations'],
            'retained_section_count_equal': a['retained_allocated_sections'] == b['retained_allocated_sections'],
            'retained_relocation_count_equal': a['retained_relocations'] == b['retained_relocations'],
        }
        return reports
    return aggregate.experiment(baseline.resolve(), observer)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', required=True, type=Path)
    parser.add_argument('--tool-dir', required=True, type=Path)
    args = parser.parse_args()
    try:
        result = execute(args.baseline, args.tool_dir)
        parent_keys = ('target_bytes_equal', 'other_allocated_sections_equal', 'target_incoming_relocations_equal',
                       'all_relocation_projections_equal', 'relocation_header_projections_equal', 'symbol_projections_equal',
                       'alias_target_bytes_equal', 'alias_other_allocated_sections_equal', 'alias_relocation_projection_equal',
                       'alias_relocation_header_projection_equal', 'alias_undefined_names_equal', 'alias_symbol_projections_equal',
                       'owner_equals_split_plus_leaf', 'input_addrsig_other_projection_equal',
                       'other_input_addrsig_streams_equal', 'global_weak_undefined_names_equal')
        tx_keys = ('tx_sections_equal', 'tx_symbol_inventory_equal', 'incoming_equal', 'internal_equal',
                   'outgoing_equal', 'projected_symbols_equal', 'ram_relocations_equal',
                   'retained_section_count_equal', 'retained_relocation_count_equal')
        comparisons = {}
        for mode in ('c', 'cpp'):
            case = result['cases'][mode]
            comparisons[mode] = {key: case.get(key) for key in parent_keys}
            tx_comparison = case['placed_observation']['comparison']
            comparisons[mode].update({'tx.' + key: tx_comparison.get(key) for key in tx_keys})
        failures = [mode + '.' + key for mode, values in comparisons.items() for key, value in values.items() if value is not True]
        result['comparison_outcome'] = 'MISMATCH' if failures else 'ALL_EQUAL'
        result['comparison_failures'] = failures
        result['status'] = 'COMPARISON_MISMATCH_FAIL_CLOSED' if failures else 'FRESH_AGGREGATE_ET_REL_OBSERVER_ONLY'
        helper = aggregate.survey.load_helper()
        result['tool_sources'] = {'observer_clang': str((args.tool_dir / 'clang.exe').resolve()),
                                  'observer_objcopy': str((args.tool_dir / 'llvm-objcopy.exe').resolve()),
                                  'observer_linker': str((args.tool_dir / 'ld.lld.exe').resolve()),
                                  'parent_clang': str(helper.CLANG), 'parent_linker': str(helper.LD)}
        result['limitations'].extend(['No 85-fragment graph, image placement, flashability or runtime claim.', 'Relocation projections do not prove indirect or fixed-offset references.', 'Nonallocated and undefined symbols are not exhaustively compared.'])
    except (OSError, ValueError, KeyError, IndexError, struct.error, subprocess.SubprocessError) as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
