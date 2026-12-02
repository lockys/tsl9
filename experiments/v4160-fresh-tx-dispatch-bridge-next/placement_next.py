#!/usr/bin/env python3
"""Informational, non-flashable baseline and split-leaf placement diagnostic."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'v4160-105c4-real-object-contract-next'))
import baseline_adapter as adapter
import dispatcher_full_selected as full


def require(ok, message):
    if not ok:
        raise ValueError(message)


def compare_image(image, reference):
    require(len(image) == len(reference), 'image length mismatch')
    differences = sum(a != b for a, b in zip(image, reference))
    require(differences == 0, 'image byte mismatch: %d differences' % differences)
    return differences


def validate_sections(e, rows):
    image = bytearray()
    for i, row in enumerate(rows):
        s = e.byname.get('.graph%d' % i)
        require(s is not None and s['address'] == row['start'] and s['size'] == row['size'] and s['type'] != 8, 'final placement')
        image.extend(e.data(s))
    return image


TARGET = 'tsl9_feature_state_records_provider_105c4'
STOCK = '.text.' + TARGET
LEAF_BYTES = bytes.fromhex('034535007115133515008280')


def validate_candidate(e):
    leaves = [s for s in e.sections if s['name'] == '.leaf']
    require(len(leaves) == 1, 'candidate leaf inventory')
    require(not any(s['name'] == STOCK for s in e.sections), 'candidate stock provider present')
    leaf = leaves[0]
    require((leaf['type'], leaf['flags'], leaf['size']) == (1, 6, 12), 'candidate leaf metadata')
    symbols = [s for s in e.symbols if s['name'] == TARGET]
    require(len(symbols) == 1, 'candidate target inventory')
    s = symbols[0]
    require((s['index'], s['value'], s['size'], s['info'], s['other']) == (leaf['index'], 0, 12, 0x12, 0), 'candidate target definition')
    require(e.data(leaf) == LEAF_BYTES, 'candidate leaf bytes')
    require(not any(s['type'] in (4, 9) and s['info'] == leaf['index'] and s['size'] for s in e.sections), 'candidate leaf relocations')


def validate_target(e, rows):
    i = next(i for i, row in enumerate(rows) if row['name'] == STOCK)
    sections = [s for s in e.sections if s['name'] == '.graph%d' % i]
    require(len(sections) == 1, 'target final section inventory')
    sec = sections[0]
    require((sec['address'], sec['size'], sec['type']) == (0x105c4, 12, 1), 'target final section placement')
    symbols = [s for s in e.symbols if s['name'] == TARGET]
    require(len(symbols) == 1, 'target final symbol inventory')
    s = symbols[0]
    require((s['index'], s['value'], s['size'], s['info'], s['other']) == (sec['index'], 0x105c4, 12, 0x12, 0), 'target final definition')


def validate_ram(e):
    ram = e.byname.get('.txram')
    require(ram is not None and (ram['address'], ram['size'], ram['type']) == (0x2000b18c, 2124, 8), 'TX RAM placement')
    return ram


def validate_aliases(e, backed):
    symbols = {s['name']: s for s in e.symbols if s['name']}
    for name, (i, _, addr) in backed.items():
        require(name in symbols and symbols[name]['value'] == addr and symbols[name]['index'] == e.byname['.graph%d' % i]['index'], 'alias binding: '+name)


def expect_rejection(fn, reason):
    try:
        fn()
    except ValueError as exc:
        require(str(exc) == reason, 'unexpected rejection: ' + str(exc))
        return True
    raise ValueError('control accepted: ' + reason)


def validate_loads(raw):
    phoff = struct.unpack_from('<I', raw, 28)[0]
    ent, count = struct.unpack_from('<HH', raw, 42)
    require(ent >= 32 and phoff + ent * count <= len(raw), 'program headers')
    loads = [struct.unpack_from('<IIIIIIII', raw, phoff+i*ent) for i in range(count) if struct.unpack_from('<I', raw, phoff+i*ent)[0] == 1]
    require(not loads, 'PT_LOAD present')
    return loads


def fragment_provenance(mode, fragments, commands):
    result = []
    for fragment in fragments:
        path = str(fragment['obj'])
        command = commands.get(path)
        require(command is not None and command[0] == str(full.pair.CLANG) and '-c' in command and
                '-x' in command and command[command.index('-x') + 1] == ('c' if mode == 'c' else 'c++'),
                'fragment compile provenance: ' + path)
        result.append({'object': path, 'command': command})
    return result


def placement(item, mapping, fragments):
    obj = item['ELF'](item['path'])
    rows = full.inventory.plan(obj.sections, mapping)['selected']
    old = {r['name'] for r in item['report']['sections']}
    require(len(old) == 13 and not old.intersection(r['name'] for r in rows), 'old TX rows present')
    require(obj.byname['.text.tx']['size'] == 280, 'TX span size')
    rows += [{'name': '.text.tx', 'start': 0x8a56, 'size': 280},
             {'name': '.selected_default', 'start': 0x1a69c, 'size': 4}]
    require(len(fragments) == 85, 'dispatcher object count')
    rows += [{'name': f['section'], 'start': f['start'], 'size': f['size']} for f in fragments]
    rows.sort(key=lambda r: (r['start'], r['name']))
    require(len({r['name'] for r in rows}) == len(rows), 'duplicate section')
    require(rows[0]['start'] == 0x8000 and rows[-1]['start'] + rows[-1]['size'] == 0x1ac00 and
            all(a['start'] + a['size'] == b['start'] for a, b in zip(rows, rows[1:])), 'image coverage gap or overlap')
    require(sum(r['size'] for r in rows) == 76800, 'image size')
    return rows


EXPECTED_FAILURES = {mode + '.' + key for mode in ('c', 'cpp') for key in
                     ('symbol_projections_equal', 'alias_symbol_projections_equal', 'owner_equals_split_plus_leaf')}


def classify_parent(assessment, complete):
    failures = set(assessment['comparison_failures'])
    expected = sorted(failures & EXPECTED_FAILURES)
    unexpected = sorted(failures - EXPECTED_FAILURES)
    resolved = sorted(EXPECTED_FAILURES - failures)
    if not complete or assessment['status'] == 'INCOMPLETE_FAIL_CLOSED':
        status = 'INCOMPLETE_FAIL_CLOSED'
    elif unexpected:
        status = 'UNEXPECTED_PARENT_MISMATCH_FAIL_CLOSED'
    elif resolved:
        status = 'CHANGED_PARENT_COMPARISONS_FAIL_CLOSED'
    else:
        status = 'INFORMATIONAL_FAIL_CLOSED'
    return status, expected, unexpected, resolved


def validate_injection(receipt, mode):
    require(receipt.get('mode') == mode and receipt.get('kind') == 'validated-typed' and
            receipt.get('verified_before_candidate_link') is True and
            receipt.get('original_owner_binding_verified') is True and
            receipt.get('original_matches_selected_baseline_owner_bytes') is True,
            'typed injection receipt mismatch or unbound baseline owner: ' + mode)


def _run_lane(baseline, tools, object_supplier=None, *, diagnostic_observer=None):
    mapping_path = full.aggregate.ROOT / 'src/compact-layout.json'
    raw = mapping_path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == full.inventory.MAP_SHA, 'map identity')
    mapping = json.loads(raw)
    reference = full.aggregate.survey.load_helper().snapshot()['bin']
    require(hashlib.sha256(reference).hexdigest() == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667', 'BIN identity')
    capture_args = {} if object_supplier is None else {'object_supplier': object_supplier}
    with adapter.capture(baseline, tools, **capture_args) as (items, parent_result, parent):
        assessment = __import__('runpy').run_path(str(HERE / 'preflight.py'))['assess'](parent_result)
        failures = assessment['comparison_failures']
        if object_supplier is not None:
            for mode in ('c', 'cpp'):
                validate_injection(parent_result['cases'][mode]['object_injection'], mode)
        compile_commands = {}
        def observer(mode, fragments, internal, external, work, ELF):
            baseline_item = items[mode]
            return {label: observe(mode, fragments, internal, external, work, ELF, baseline_item, label)
                    for label in ('baseline', 'candidate')}

        def observe(mode, fragments, internal, external, work, ELF, baseline_item, label):
            require(mode in ('c', 'cpp'), 'unexpected dispatcher profile')
            item = baseline_item if label == 'baseline' else baseline_item['candidate']
            adapter.verify_captured(baseline_item, parent)
            adapter.verify_captured(item, parent)
            rows = placement(baseline_item, mapping, fragments)
            if label == 'candidate':
                validate_candidate(ELF(item['path']))
            provenance = fragment_provenance(mode, fragments, compile_commands)
            aliases = dict(internal)
            for name, addr in external.items():
                require(name not in aliases, 'dispatcher alias collision')
                aliases[name] = addr
            for name, addr in full.selected.WITNESSES.items():
                if name not in (full.defaults.DEFAULT, full.ENTRY):
                    require(name not in aliases or aliases[name] == addr, 'aggregate alias collision')
                    aliases[name] = addr
            require(full.ENTRY not in aliases, 'entry alias collision')
            aliases[full.ENTRY] = full.dispatcher.START
            backed, assumed = {}, {}
            for name, addr in aliases.items():
                matches = [(i, r) for i, r in enumerate(rows) if r['start'] <= addr < r['start'] + r['size']]
                require(len(matches) <= 1, 'ambiguous alias')
                if matches:
                    i, row = matches[0]
                    backed[name] = (i, addr - row['start'], addr)
                else:
                    assumed[name] = addr
            definitions = {s['name'] for s in ELF(item['path']).symbols if s['name'] and s['info'] >> 4 in (1, 2) and s['index'] != 0}
            fragdefs = set()
            for f in fragments:
                for s in ELF(f['obj']).symbols:
                    if s['name'] and s['info'] >> 4 in (1, 2) and s['index'] != 0:
                        require(s['name'] not in definitions and s['name'] not in fragdefs, 'duplicate definition')
                        fragdefs.add(s['name'])
            require(not fragdefs.intersection(aliases), 'fragment alias collision')
            lines = ['OUTPUT_ARCH(riscv)', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
            for i, row in enumerate(rows):
                lines.append(' .graph%d 0x%x : SUBALIGN(1) { KEEP(*(%s)) } :NONE' % (i, row['start'], '.leaf' if label == 'candidate' and row['name'] == STOCK else row['name']))
            lines.append(' .txram 0x2000b18c (NOLOAD) : { KEEP(*(.bss.tsl9_tx_storage)) } :NONE')
            for name, (index, offset, _) in backed.items():
                if name not in definitions:
                    lines.append(' %s = ADDR(.graph%d) + %d;' % (name, index, offset))
            lines += [' /DISCARD/ : { *(.text*) *(.rodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}']
            script = work / 'bridge-next.ld'
            script.write_text('\n'.join(lines) + '\n', encoding='ascii')
            (work / 'bridge-default.bin').write_bytes(reference[0x1a69c-0x8000:0x1a6a0-0x8000])
            source = work / 'bridge-default.S'
            source.write_text('.section .selected_default,"a",@progbits\n.globl ' + full.defaults.DEFAULT + '\n.type ' + full.defaults.DEFAULT + ',@object\n' + full.defaults.DEFAULT + ':\n.incbin "bridge-default.bin"\n.size ' + full.defaults.DEFAULT + ',.-' + full.defaults.DEFAULT + '\n', encoding='ascii')
            default = work / 'bridge-default.o'
            p = subprocess.run([str(full.pair.CLANG), '--target=riscv32-unknown-elf', '-march=rv32imac_zicsr', '-mabi=ilp32', '-mno-relax', '-c', str(source), '-o', str(default)], cwd=work, capture_output=True, text=True, timeout=120)
            require(p.returncode == 0, 'default compile: ' + p.stderr)
            dest = work / 'bridge-next.elf'
            cmd = [str(full.pair.LINKER), '--no-undefined', '--no-relax', '--error-limit=0', '-T', str(script), str(item['path']), str(default), *[str(f['obj']) for f in fragments], '--defsym=__global_pointer$=0x20004000', *['--defsym='+n+'='+hex(v) for n,v in assumed.items()], '-o', str(dest)]
            plan = {'profile': mode, 'label': label, 'captured_object_sha256': item['inventory']['sha256'], 'input_role': 'stock-baseline' if label == 'baseline' else ('typed-candidate' if object_supplier is not None else 'candidate'), 'rows': len(rows), 'bytes': sum(r['size'] for r in rows), 'exact_coverage': True, 'tx_span': [0x8a56, 0x8b6e], 'removed_tx_rows': sorted(item['inventory']['removed_tx_sections']), 'dispatcher_objects': len(fragments), 'fragment_provenance': provenance, 'backed_aliases': len(backed), 'assumed': assumed}
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            if p.returncode:
                return {'plan': plan, 'link_succeeded': False, 'link_error': p.stderr[-6000:]}
            e = ELF(dest)
            validate_target(e, rows)
            image = validate_sections(e, rows)
            differences = compare_image(image, reference)
            ram = validate_ram(e)
            loads = validate_loads(dest.read_bytes())
            symbols = {s['name']: s for s in e.symbols if s['name']}
            ram_symbol = symbols.get('__tsl9v4160_data_2000b18c')
            require(ram_symbol is not None and (ram_symbol['index'], ram_symbol['value'], ram_symbol['size']) == (ram['index'], 0x2000b18c, 2124) and ram['flags'] & 3 == 3, 'TX RAM ownership')
            validate_aliases(e, backed)
            tx_index = next(i for i,r in enumerate(rows) if r['name'] == '.text.tx')
            for name, (offset, size, info, other) in item['report']['projected_symbols'].items():
                s = symbols.get(name)
                require(s is not None and (s['index'], s['value'], s['size'], s['info'], s['other']) == (e.byname['.graph%d' % tx_index]['index'], 0x8a56 + offset, size, info, other), 'final TX definition: ' + name)
            controls = {}
            if diagnostic_observer is not None:
                # Use copies for any relink: the original artifacts are still needed by the controls below.
                diagnostic_observer(mode=mode, label=label, elf=ELF, dest=dest, script=script,
                                    aggregate=item['path'], command=tuple(cmd), backed=dict(backed),
                                    rows=tuple(dict(row) for row in rows), fragments=tuple(dict(f) for f in fragments),
                                    image=bytes(image))
            wrong_ram = work / 'bridge-wrong-ram.ld'
            wrong_ram.write_text(script.read_text(encoding='ascii').replace('.txram 0x2000b18c', '.txram 0x2000b190'), encoding='ascii')
            q = subprocess.run([str(wrong_ram) if x == str(script) else x for x in cmd], capture_output=True, text=True, timeout=120)
            require(q.returncode == 0, 'wrong RAM control link failed: ' + q.stderr[-1000:])
            controls['wrong_ram_address'] = expect_rejection(lambda: validate_ram(ELF(dest)), 'TX RAM placement')
            strict = [x for x in cmd if x != '--defsym=tsl9_boot_resident_40000=0x40000']
            q = subprocess.run(strict, capture_output=True, text=True, timeout=120)
            require(q.returncode != 0 and 'undefined symbol: tsl9_boot_resident_40000' in q.stderr, 'missing witness undetected')
            controls['missing_witness'] = True
            missing = [x for x in cmd if x != str(fragments[-1]['obj'])]
            q = subprocess.run(missing, capture_output=True, text=True, timeout=120)
            require(q.returncode == 0, 'missing fragment control link failed: ' + q.stderr[-1000:])
            controls['missing_fragment'] = expect_rejection(lambda: validate_sections(ELF(dest), rows), 'final placement')
            mutated = bytearray(item['path'].read_bytes())
            mutated[ELF(item['path']).byname['.text.tx']['offset']] ^= 1
            bad = work / 'bridge-mutated.o'
            bad.write_bytes(mutated)
            q = subprocess.run([str(bad) if x == str(item['path']) else x for x in cmd], capture_output=True, text=True, timeout=120)
            require(q.returncode == 0, 'TX mutation link failed: '+q.stderr[-1000:])
            changed = ELF(dest)
            controls['tx_byte_mutation_detected'] = expect_rejection(lambda: compare_image(validate_sections(changed, rows), reference), 'image byte mismatch: 1 differences')
            frag = fragments[-1]
            frag_raw = bytearray(frag['obj'].read_bytes())
            frag_raw[ELF(frag['obj']).byname[frag['section']]['offset']] ^= 1
            bad_frag = work / 'bridge-mutated-fragment.o'
            bad_frag.write_bytes(frag_raw)
            q = subprocess.run([str(bad_frag) if x == str(frag['obj']) else x for x in cmd], capture_output=True, text=True, timeout=120)
            require(q.returncode == 0, 'fragment mutation link failed')
            changed = ELF(dest)
            controls['fragment_mutation_detected'] = expect_rejection(lambda: compare_image(validate_sections(changed, rows), reference), 'image byte mismatch: 1 differences')
            for alias_label, name in [('internal_alias', 'tsl9_dispatch27_reject_1491a'), ('external_alias', 'tsl9_dispatch_provider_13ba6')]:
                require(name in backed and name not in definitions, 'alias control setup')
                index, offset, _ = backed[name]
                line = ' %s = ADDR(.graph%d) + %d;' % (name, index, offset)
                text = script.read_text(encoding='ascii')
                require(text.count(line) == 1, 'alias control line')
                bad_script = work / ('bridge-bad-' + alias_label + '.ld')
                bad_script.write_text(text.replace(line, ' %s = ADDR(.graph%d) + %d;' % (name, index, offset+2)), encoding='ascii')
                q = subprocess.run([str(bad_script) if x == str(script) else x for x in cmd], capture_output=True, text=True, timeout=120)
                require(q.returncode == 0, 'bad alias link failed')
                altered = ELF(dest)
                controls[alias_label + '_detected'] = expect_rejection(lambda: validate_aliases(altered, backed), 'alias binding: ' + name)
            if label == 'candidate':
                # Remove the leaf from the script: the real target definition is discarded.
                text = script.read_text(encoding='ascii')
                missing_script = work / 'bridge-missing-leaf.ld'
                missing_script.write_text(text.replace('KEEP(*(.leaf))', '').replace('/DISCARD/ : {', '/DISCARD/ : { *(.leaf)'), encoding='ascii')
                q = subprocess.run([str(missing_script) if x == str(script) else x for x in cmd], capture_output=True, text=True, timeout=120)
                if q.returncode:
                    reasons = ('undefined symbol: ' + TARGET, 'relocation refers to a symbol in a discarded section: ' + TARGET)
                    require(any(reason in q.stderr for reason in reasons), 'missing leaf unexpected link failure: ' + q.stderr[-1000:])
                    controls['missing_leaf'] = next(reason for reason in reasons if reason in q.stderr)
                else:
                    expect_rejection(lambda: validate_target(ELF(dest), rows), 'target final section inventory')
                    controls['missing_leaf'] = 'target final section inventory'
                # A real second full provider must be rejected by the linker.
                duplicate = cmd[:]
                duplicate.insert(duplicate.index(str(item['path'])) + 1, str(baseline_item['path']))
                q = subprocess.run(duplicate, capture_output=True, text=True, timeout=120)
                require(q.returncode != 0 and 'duplicate symbol: ' + TARGET in q.stderr, 'duplicate provider not detected: ' + q.stderr[-1000:])
                controls['duplicate_stock_provider'] = 'duplicate symbol: ' + TARGET
                wrong = work / 'bridge-wrong-target.ld'
                index = next(i for i, r in enumerate(rows) if r['name'] == STOCK)
                needle = '.graph%d 0x105c4' % index
                require(text.count(needle) == 1, 'target script inventory')
                wrong.write_text(text.replace(needle, '.graph%d 0x1ac00' % index), encoding='ascii')
                q = subprocess.run([str(wrong) if x == str(script) else x for x in cmd], capture_output=True, text=True, timeout=120)
                require(q.returncode == 0, 'wrong target control link failed: ' + q.stderr[-1000:])
                expect_rejection(lambda: validate_target(ELF(dest), rows), 'target final section placement')
                controls['wrong_target_address'] = 'target final section placement'
                changed_raw = bytearray(item['path'].read_bytes())
                changed_raw[ELF(item['path']).byname['.leaf']['offset']] ^= 1
                changed_obj = work / 'bridge-mutated-leaf.o'
                changed_obj.write_bytes(changed_raw)
                expect_rejection(lambda: validate_candidate(ELF(changed_obj)), 'candidate leaf bytes')
                controls['leaf_input_mutation'] = 'candidate leaf bytes'
                q = subprocess.run([str(changed_obj) if x == str(item['path']) else x for x in cmd], capture_output=True, text=True, timeout=120)
                require(q.returncode == 0, 'leaf mutation link failed: ' + q.stderr[-1000:])
                expect_rejection(lambda: compare_image(validate_sections(ELF(dest), rows), reference), 'image byte mismatch: 1 differences')
                controls['leaf_image_mutation'] = 'image byte mismatch: 1 differences'
            return {'plan': plan, 'link_succeeded': True, 'different_bytes': differences, 'compared_bytes': len(image), 'pt_load': loads, 'tx_definitions_checked': len(item['report']['projected_symbols']), 'tx_nobits': {'address': ram['address'], 'size': ram['size']}, 'controls': controls}
        original_run = subprocess.run
        def record_run(args, *a, **kw):
            result = original_run(args, *a, **kw)
            command = [str(x) for x in args]
            if result.returncode == 0 and '-c' in command and '-o' in command:
                compile_commands[command[command.index('-o') + 1]] = command
            return result
        subprocess.run = record_run
        try:
            dispatch = full.dispatcher.experiment(placed_observer=observer)
        finally:
            subprocess.run = original_run
        require(set(dispatch['profiles']) == {'c', 'cpp'}, 'unexpected dispatcher profiles')
        complete = assessment['status'] != 'INCOMPLETE_FAIL_CLOSED' and all(dispatch['profiles'][mode]['placed_observation'][label]['link_succeeded'] for mode in ('c', 'cpp') for label in ('baseline', 'candidate'))
        status, expected, unexpected, resolved = classify_parent(assessment, complete)
        result = {'status': status, 'passed': False, 'flashable': False, 'parent_comparison_failures': failures, 'expected_parent_failures': expected, 'unexpected_parent_failures': unexpected, 'resolved_expected_failures': resolved, 'parent_comparisons': assessment['comparisons'], 'dispatcher': dispatch}
        if object_supplier is not None:
            result['object_injection'] = {mode: parent_result['cases'][mode]['object_injection'] for mode in ('c', 'cpp')}
            for mode in ('c', 'cpp'):
                validate_injection(result['object_injection'][mode], mode)
                for label in ('baseline', 'candidate'):
                    item = items[mode] if label == 'baseline' else items[mode]['candidate']
                    observation = dispatch['profiles'][mode]['placed_observation'][label]
                    observation['plan']['aggregate_input_sha256'] = item['inventory']['input_sha256']
            result['lane'] = 'typed-object-injection'
        return result


def run(baseline, tools, *, object_supplier=None, diagnostic_observer=None):
    """Run unchanged acceptance checks; optionally observe each positive stock-lane link."""
    result = _run_lane(baseline, tools, diagnostic_observer=diagnostic_observer)
    if object_supplier is not None:
        result['typed_lane'] = _run_lane(baseline, tools, object_supplier)
        if result['typed_lane']['status'] != 'INFORMATIONAL_FAIL_CLOSED' and result['status'] == 'INFORMATIONAL_FAIL_CLOSED':
            result['status'] = result['typed_lane']['status']
        if result['typed_lane']['status'] == 'INCOMPLETE_FAIL_CLOSED':
            result['status'] = 'INCOMPLETE_FAIL_CLOSED'
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--baseline', required=True, type=Path)
    p.add_argument('--tool-dir', required=True, type=Path)
    p.add_argument('--typed', action='store_true', help='also run the typed-object injection lane')
    args = p.parse_args()
    try:
        supplier = (lambda mode, original, typed, leaf: {'mode': mode, 'typed': typed, 'leaf': leaf}) if args.typed else None
        result = run(args.baseline, args.tool_dir, object_supplier=supplier)
    except Exception as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'flashable': False, 'error_type': type(exc).__name__, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
