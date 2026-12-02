#!/usr/bin/env python3
"""Fail-closed saved-aggregate TX substitution probe, not a direct graph link."""
import argparse
from collections import Counter
import ast
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SURVEY = runpy.run_path(str(HERE / 'survey_tx.py'))
COMPAT = runpy.run_path(str(ROOT / 'experiments/v4160-tx-split-symbol-compat-next/verify.py'))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def relocations(obj):
    """Decode r_info's symbol-table ordinal, not a name-based lookup."""
    result = []
    for sec in obj.sections:
        if sec['type'] != 4:
            continue
        table = obj.symbol_tables[sec['link']]
        for pos in range(sec['offset'], sec['offset'] + sec['size'], 12):
            offset, info, addend = struct.unpack_from('<IIi', obj.raw, pos)
            ordinal = info >> 8
            require(ordinal < len(table), 'relocation ordinal out of range')
            result.append((obj.sections[sec['info']]['name'], offset, info & 255,
                           addend, ordinal, table[ordinal]))
    return result


def fingerprint(obj, record):
    owner, offset, kind, addend, _, symbol = record
    index = symbol['index']
    section = obj.sections[index]['name'] if 0 < index < len(obj.sections) else None
    return (owner, offset, kind, addend, symbol['name'], symbol['value'],
            symbol['size'], symbol['info'], symbol['other'], section)


def check_ram_relocations(obj, resolved):
    require(obj.kind == 1, 'RAM relocation object not ET_REL')
    records = [r for r in relocations(obj) if r[0] == '.text.tx']
    require([(r[1], r[2], r[3], r[5]['name']) for r in records] ==
            [(128, 23, 0, COMPAT['NAME']), (132, 24, 0, '.Lpcrel_tx_ram')],
            'TX RAM relocation inventory')
    hi, lo = (r[5] for r in records)
    tx = obj.byname['.text.tx']
    require((lo['index'], lo['value']) == (tx['index'], 128), 'TX LO12 target')
    if resolved:
        ram = obj.byname['.bss.tsl9_tx_storage']
        require((ram['type'], ram['size'], ram['alignment']) == (8, 2124, 4) and
                (hi['index'], hi['value'], hi['size'], hi['info'], hi['other']) ==
                (ram['index'], 0, 2124, 17, 0), 'TX HI20 RAM resolution')
        require(len([s for s in obj.symbols if s['name'] == COMPAT['NAME']]) == 1,
                'RAM provider count')
    else:
        require((hi['index'], hi['value']) == (0, 0), 'TX HI20 input target')


def check_incoming(obj, expected, tx_sections, resolved):
    records = relocations(obj)
    actual = [r for r in records if r[0] not in tx_sections and
              ((r[5]['index'] == obj.byname['.text.tx']['index']) if resolved else
               (r[5]['index'] == 0 and r[5]['name'] in {x[4] for x in expected}))]
    require(expected == sorted((r[0], r[1], r[2], r[3], r[5]['name']) for r in actual),
            'incoming relocation changed')


def check_preserved(before, out, projected):
    """Require exact retained allocated content and semantic symbols/relocations.

    Only the new TX/RAM sections and their symbols/relocations may be added;
    projected undefined TX symbols may become definitions. Section indices may change.
    """
    added = {'.text.tx', '.bss.tsl9_tx_storage'}
    require({s['name'] for s in out.sections if s['flags'] & 2} ==
            {s['name'] for s in before.sections if s['flags'] & 2} | added,
            'unexpected allocated sections')
    for sec in before.sections:
        if not sec['flags'] & 2:
            continue
        require(sec['name'] not in added and sec['name'] in out.byname,
                'retained section missing or collides: ' + sec['name'])
        dst = out.byname[sec['name']]
        require(all(sec[k] == dst[k] for k in ('type', 'flags', 'size', 'alignment')) and
                (sec['type'] == 8 or before.data(sec) == out.data(dst)),
                'retained section changed: ' + sec['name'])
    def symbols(obj):
        result = []
        for s in obj.symbols:
            idx = s['index']
            if not (0 < idx < len(obj.sections)) or not obj.sections[idx]['flags'] & 2:
                continue
            sec = obj.sections[idx]['name']
            if sec in added:
                continue
            result.append((sec, s['name'], s['value'], s['size'], s['info'], s['other']))
        return Counter(result)
    require(symbols(before) == symbols(out), 'retained allocated symbols changed')
    def other(obj):
        return Counter(fingerprint(obj, r) for r in relocations(obj)
                       if r[0] not in added and r[5]['name'] not in projected)
    require(other(before) == other(out), 'retained relocations changed')


def mutate_relocation(obj, path, predicate, field, value=None):
    raw = bytearray(obj.raw)
    for sec in obj.sections:
        if sec['type'] != 4:
            continue
        table = obj.symbol_tables[sec['link']]
        for pos in range(sec['offset'], sec['offset'] + sec['size'], 12):
            offset, info, addend = struct.unpack_from('<IIi', raw, pos)
            symbol = table[info >> 8]
            if predicate(obj.sections[sec['info']]['name'], offset, info & 255, symbol):
                if field == 'ordinal':
                    struct.pack_into('<I', raw, pos + 4, (value << 8) | (info & 255))
                elif field == 'addend':
                    struct.pack_into('<i', raw, pos + 8, addend + 1)
                elif field == 'remove':
                    end = sec['offset'] + sec['size']
                    raw[pos:end - 12] = raw[pos + 12:end]
                    shoff = struct.unpack_from('<I', raw, 32)[0]
                    struct.pack_into('<I', raw, shoff + sec['index'] * 40 + 20, sec['size'] - 12)
                path.write_bytes(raw)
                return
    raise ValueError('mutation target not found')


def rejected(label, action, expected):
    try:
        action()
    except (ValueError, KeyError) as exc:
        require(expected in str(exc), label + ' rejected for wrong reason: ' + str(exc))
    else:
        raise ValueError('mutation accepted: ' + label)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--baseline', required=True, type=Path)
    ap.add_argument('--tool-dir', required=True, type=Path)
    args = ap.parse_args()
    survey = SURVEY['survey'](args.baseline)
    ELF = runpy.run_path(str(COMPAT['PARSER']))['ELF']
    tree = ast.parse(COMPAT['PROFILE'].read_text(encoding='utf-8'))
    assigns = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)}
    env = {'__builtins__': {}, 'range': range, 'str': str}
    env['allowed'] = eval(compile(ast.Expression(assigns['allowed']), '<profile>', 'eval'), env)
    common = eval(compile(ast.Expression(assigns['common']), '<profile>', 'eval'), env)
    def tool(name):
        p = args.tool_dir / (name + '.exe')
        require(p.is_file(), 'missing tool: ' + str(p))
        return str(p.resolve())
    def run(args):
        p = subprocess.run(list(map(str, args)), capture_output=True, text=True)
        require(p.returncode == 0, 'tool failed: ' + p.stderr[-3000:])
    results = {}
    with tempfile.TemporaryDirectory(prefix='strip-probe-', dir=HERE) as tmp:
        d = Path(tmp)
        for filename, case in survey['cases'].items():
            obj = ELF(args.baseline / filename)
            require(hashlib.sha256(obj.raw).hexdigest() == case['sha256'], 'reopened aggregate identity mismatch')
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
            targets = {i for i, _ in globals_}
            require(all(r[4] in targets for r in incoming), 'incoming relocation targets non-global ordinal')
            require(all(r[5]['index'] in indices for r in rel if r[0] in names), 'unexpected TX outgoing relocation')
            raw = bytearray(obj.raw)
            for i, sym in globals_:
                pos = tab['offset'] + i * 16
                struct.pack_into('<I', raw, pos + 4, 0)
                struct.pack_into('<H', raw, pos + 14, 0)
            editable, stripped = d / 'editable.o', d / 'stripped.o'
            editable.write_bytes(raw)
            run([tool('llvm-objcopy'), *['--remove-section=' + n for n in sorted(names)], editable, stripped])
            after = ELF(stripped)
            require(not any(n in after.byname for n in names), 'TX section remains')
            for sec in obj.sections:
                if sec['name'] in names or not (sec['flags'] & 2):
                    continue
                require(sec['name'] in after.byname, 'allocated section removed: ' + sec['name'])
                preserved = after.byname[sec['name']]
                keys = ('type', 'flags', 'size', 'alignment')
                require(all(sec[k] == preserved[k] for k in keys) and
                        (sec['type'] == 8 or obj.data(sec) == after.data(preserved)),
                        'allocated section changed: ' + sec['name'])
            before_other = sorted(fingerprint(obj, r) for r in rel if r[0] not in names and r[5]['index'] not in indices)
            after_rel = relocations(after)
            after_other = sorted(fingerprint(after, r) for r in after_rel if not (r[5]['index'] == 0 and r[5]['name'] in {s['name'] for _, s in globals_}))
            require(before_other == after_other, 'non-TX relocation changed')
            projected = COMPAT['projected'](case)
            actual_in = [r for r in after_rel if r[5]['index'] == 0 and r[5]['name'] in projected]
            before_in = sorted((r[0], r[1], r[2], r[3], r[5]['name']) for r in incoming)
            require(before_in == sorted((r[0], r[1], r[2], r[3], r[5]['name']) for r in actual_in), 'incoming relocation changed')
            mode = 'cpp' if 'cpp' in filename else 'c'
            flags = [*common, '-x', 'c++' if mode == 'cpp' else 'c', '-std=c++17' if mode == 'cpp' else '-std=c11'] + (['-fno-exceptions'] if mode == 'cpp' else [])
            tx, ram, combined = d / 'tx.o', d / 'ram.o', d / 'combined.o'
            run([tool('clang'), *flags, '-c', COMPAT['SOURCE'], '-o', tx])
            run([tool('clang'), *flags, '-c', COMPAT['RAM'], '-o', ram])
            txobj, ramobj = ELF(tx), ELF(ram)
            COMPAT['check_symbols'](txobj, projected)
            check_ram_relocations(txobj, False)
            ram_input = ramobj.byname['.bss.tsl9_tx_storage']
            ram_symbols = [s for s in ramobj.symbols if s['name'] == COMPAT['NAME']]
            require(len(ram_symbols) == 1 and
                    (ram_input['type'], ram_input['size'], ram_input['alignment'],
                     ram_symbols[0]['index'], ram_symbols[0]['value'], ram_symbols[0]['size'],
                     ram_symbols[0]['info'], ram_symbols[0]['other']) ==
                    (8, 2124, 4, ram_input['index'], 0, 2124, 17, 0), 'RAM input provider')
            run([tool('ld.lld'), '-r', stripped, tx, ram, '-o', combined])
            out = ELF(combined)
            check_ram_relocations(out, True)
            check_preserved(after, out, projected)
            txsec = out.byname['.text.tx']
            for name, (offset, size, info, other) in projected.items():
                found = [s for s in out.symbols if s['name'] == name]
                require(len(found) == 1 and (found[0]['index'], found[0]['value'], found[0]['size'], found[0]['info'], found[0]['other']) == (txsec['index'], offset, size, info, other), 'combined alias: ' + name)
            check_incoming(out, before_in, names | {'.text.tx'}, True)
            ramsec = out.byname['.bss.tsl9_tx_storage']
            ramdefs = [s for s in out.symbols if s['name'] == COMPAT['NAME']]
            require(len(ramdefs) == 1 and (ramsec['type'], ramsec['size'], ramdefs[0]['index'], ramdefs[0]['size']) == (8, 2124, ramsec['index'], 2124), 'combined RAM provider')
            mutant = d / 'mutant.o'
            inbound = lambda owner, offset, kind, symbol: owner not in names | {'.text.tx'} and symbol['index'] == txsec['index']
            for field in ('ordinal', 'addend'):
                mutate_relocation(out, mutant, inbound, field, 0)
                rejected('inbound ' + field, lambda: check_incoming(ELF(mutant), before_in, names | {'.text.tx'}, True), 'incoming relocation changed')
            retained = lambda owner, offset, kind, symbol: owner not in {'.text.tx', '.bss.tsl9_tx_storage'} and symbol['name'] not in projected
            mutate_relocation(out, mutant, retained, 'remove')
            rejected('retained relocation', lambda: check_preserved(after, ELF(mutant), projected), 'retained relocations changed')
            mutate_relocation(txobj, mutant, lambda owner, offset, kind, symbol: owner == '.text.tx' and offset == 128, 'ordinal', 0)
            rejected('wrong RAM reference', lambda: check_ram_relocations(ELF(mutant), False), 'TX RAM relocation inventory')
            missing = d / 'missing.o'
            run([tool('ld.lld'), '-r', stripped, tx, '-o', missing])
            rejected('missing RAM', lambda: check_ram_relocations(ELF(missing), True), '.bss.tsl9_tx_storage')
            missing_tx = d / 'missing-tx.o'
            run([tool('ld.lld'), '-r', stripped, ram, '-o', missing_tx])
            rejected('missing TX', lambda: check_incoming(ELF(missing_tx), before_in, names | {'.text.tx'}, True), '.text.tx')
            for label, inputs, symbol in [('RAM', [ram, ram], COMPAT['NAME']), ('TX', [tx, tx], 'duplicate symbol')]:
                dup = subprocess.run([tool('ld.lld'), '-r', str(stripped), *map(str, inputs), '-o', str(d / 'duplicate.o')], capture_output=True, text=True)
                require(dup.returncode != 0 and 'duplicate symbol' in dup.stderr and symbol in dup.stderr, 'duplicate ' + label + ' not rejected by linker')
            results[filename] = {'input_sha256': case['sha256'], 'stripped_sections': len(names), 'incoming_preserved_and_resolved': len(incoming), 'removed_internal': len(internal), 'section_backed_aliases': len(projected), 'conditional_ram_bytes': ramsec['size'], 'mutations_rejected': ['incoming ordinal', 'incoming addend', 'retained relocation', 'wrong RAM reference', 'missing RAM', 'duplicate RAM', 'missing TX', 'duplicate TX'], 'combined_et_rel_sha256': hashlib.sha256(out.raw).hexdigest()}
    print(json.dumps({'status': 'SAVED_AGGREGATE_ET_REL_PROBE_ONLY', 'passed': False, 'results': results, 'limitations': ['Not a freshly generated aggregate or 85-fragment direct graph.', 'No full image link, BIN identity, PT_LOAD or runtime claim.']}, indent=2))
    return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'error': str(exc)}))
        sys.exit(1)
