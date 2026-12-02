#!/usr/bin/env python3
"""Offline diagnostic using a previously built stock aggregate object set.

Never approves firmware: the baseline directory, compiler environment and input
closure are locally trusted; this is an unplaced ET_REL experiment only.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
import re
from pathlib import Path
import runpy
import subprocess
import tempfile

import compare_actual as survey

ROOT = Path(__file__).resolve().parents[2]
NAME = survey.NAME
PARSER = ROOT / 'src/native/tx_candidate/postpass/elf32.py'
PARSER_SHA = '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(command):
    proc = subprocess.run([str(x) for x in command], capture_output=True, text=True, timeout=120)
    if proc.returncode:
        raise ValueError('command failed: ' + proc.stderr[:2000])


def alloc_sections(elf):
    output = {}
    for s in elf.sections:
        if not s['flags'] & 2 or s['name'] in ('.text.' + NAME, '.leaf'):
            continue
        require(s['name'] not in output, 'duplicate allocated section')
        # NOBITS has no file-backed data.
        output[s['name']] = (s['type'], s['flags'], s['size'], s['alignment'],
                             None if s['type'] == 8 else elf.data(s).hex())
    return output


def target(elf):
    matches = [s for s in elf.symbols if s['name'] == NAME and s['index'] not in (0, 0xfff1)]
    require(len(matches) == 1, 'target definition count')
    symbol = matches[0]
    return {'size': symbol['size'], 'value': symbol['value'], 'info': symbol['info'],
            'other': symbol['other'], 'bytes': elf.function_bytes(symbol).hex(),
            'section': elf.sections[symbol['index']]['name']}


def incoming(elf):
    return sorted((r['owner'], r['offset'], r['type'], r['addend'])
                  for r in elf.relocations if r['symbol']['name'] == NAME)


def undefined(elf):
    return sorted(s['name'] for s in elf.symbols if s['name'] and s['index'] == 0 and s['info'] >> 4 in (1, 2))


def relocation_projection(elf):
    """Compare RELA meaning after narrow section-name and mapping-label normalization.

    This is a multiset projection, not an ELF verifier: indistinguishable symbols
    and section-name collisions cannot be distinguished by these fields.
    """
    section_counts = Counter(section['name'] for section in elf.sections)

    def section_name(index):
        if index == 0:
            return '<UND>'
        if index >= 0xff00:
            return '<SPECIAL:%04x>' % index
        require(index < len(elf.sections), 'bad symbol section index')
        name = elf.sections[index]['name']
        require(section_counts[name] == 1, 'ambiguous symbol section name: ' + name)
        return '.target-105c4' if name in ('.leaf', '.text.' + NAME) else name

    rows = []
    for r in elf.relocations:
        s = r['symbol']
        name = s['name']
        if s['info'] == 0 and re.fullmatch(r'\$[xd]\.[0-9]+', name):
            name = name[:2]
        owner = '.target-105c4' if r['owner'] in ('.leaf', '.text.' + NAME) else r['owner']
        require(section_counts[r['owner']] == 1, 'ambiguous relocation owner: ' + r['owner'])
        rows.append((owner, r['offset'], r['type'], r['addend'], name,
                     section_name(s['index']), s['value'], s['size'], s['info'], s['other']))
    return Counter(rows)


def relocation_headers(elf):
    """Project RELA headers while resolving index-valued link and info fields."""
    counts = Counter(section['name'] for section in elf.sections)
    def canonical(name):
        if name in ('.leaf', '.text.' + NAME):
            return '.target-105c4'
        if name in ('.rela.leaf', '.rela.text.' + NAME):
            return '.rela.target-105c4'
        return name

    rows = []
    owners = set()
    linked_tables = set()
    for s in elf.sections:
        if s['type'] != 4:
            continue
        require(counts[s['name']] == 1, 'ambiguous relocation section name')
        require(s['link'] < len(elf.sections) and s['info'] < len(elf.sections),
                'relocation header index out of bounds')
        require(s['info'] not in owners, 'multiple relocation sections for one owner')
        owners.add(s['info'])
        linked_tables.add(s['link'])
        symbols, owner = elf.sections[s['link']], elf.sections[s['info']]
        require(symbols['type'] == 2 and symbols['entry_size'] == 16,
                'relocation header does not link a symbol table')
        require(counts[symbols['name']] == 1 and counts[owner['name']] == 1,
                'ambiguous relocation header link or owner')
        rows.append((canonical(s['name']), s['type'], s['flags'], s['address'], s['size'],
                     s['alignment'], s['entry_size'],
                     symbols['name'], symbols['type'], symbols['flags'], symbols['entry_size'],
                     canonical(owner['name'])))
    require(len(linked_tables) == 1, 'relocations do not share a single symbol table')
    return Counter(rows)


def symbol_projection(elf):
    """Inventory symbols, omitting local STT_FILE and mapping-label ordinals."""
    counts = Counter(section['name'] for section in elf.sections)
    rows = []
    for s in elf.symbols:
        if s['info'] == 4:  # local STT_FILE: split creates an additional source file
            continue
        index = s['index']
        require(index != 0xffff, 'extended symbol section indices unsupported')
        if index == 0:
            section = '<UND>'
        elif index >= 0xff00:
            section = '<SPECIAL:%04x>' % index
        else:
            require(index < len(elf.sections), 'bad symbol section index')
            section = elf.sections[index]['name']
            require(counts[section] == 1, 'ambiguous symbol owner: ' + section)
            if section in ('.text.' + NAME, '.leaf'):
                section = '.target-105c4'
        name = s['name']
        if s['info'] == 0 and re.fullmatch(r'\$[xd]\.[0-9]+', name):
            name = name[:2]
        rows.append((name, section, s['value'], s['size'], s['info'], s['other']))
    return Counter(rows)


def addrsig_observation(elf):
    """Raw section identity only; a symtab link alone does not validate entries."""
    sections = [s for s in elf.sections if s['name'] == '.llvm_addrsig']
    require(len(sections) == 1, 'expected exactly one addrsig section')
    section = sections[0]
    require(section['type'] == 0x6fff4c03, 'unexpected addrsig section type')
    link = section['link']
    require(link < len(elf.sections), 'addrsig link out of bounds')
    link_type = elf.sections[link]['type'] if link else None
    return {'size': section['size'], 'sha256': hashlib.sha256(elf.data(section)).hexdigest(),
            'link_index': link, 'linked_section_type': link_type,
            'linked_to_symtab': link != 0 and link_type == 2,
            'entry_identity_verified': False}


def input_addrsig(elf):
    """Return raw input stream and header-link status, without decoding entries."""
    sections = [s for s in elf.sections if s['name'] == '.llvm_addrsig']
    require(len(sections) <= 1, 'duplicate input addrsig sections')
    if not sections:
        return b'', 'absent'
    section = sections[0]
    require(section['type'] == 0x6fff4c03, 'unexpected input addrsig section type')
    link = section['link']
    require(link < len(elf.sections), 'input addrsig link out of bounds')
    return elf.data(section), 'linked' if link in elf.symbol_tables and link != 0 else 'unlinked'


def decode_uleb32(raw):
    """Decode bounded canonical ULEB32, retaining each entry's raw bytes."""
    entries, pos = [], 0
    while pos < len(raw):
        start, value = pos, 0
        for i in range(5):
            require(pos < len(raw), 'truncated ULEB')
            byte = raw[pos]
            pos += 1
            require(i != 4 or (byte & 0xf0) == 0, 'ULEB32 overflow')
            value |= (byte & 0x7f) << (7 * i)
            if not byte & 0x80:
                require(i == 0 or byte != 0, 'noncanonical ULEB')
                entries.append((value, raw[start:pos]))
                break
        else:
            raise ValueError('ULEB32 overflow')
    return entries


def linked_input_entries(elf):
    raw, status = input_addrsig(elf)
    require(status == 'linked', 'input addrsig not linked to symtab')
    section = next(s for s in elf.sections if s['name'] == '.llvm_addrsig')
    symbols = elf.symbol_tables[section['link']]
    entries = []
    for index, encoding in decode_uleb32(raw):
        require(index < len(symbols), 'addrsig symbol index out of range')
        symbol = symbols[index]
        owner = symbol['index']
        if owner < 0xff00:
            require(owner < len(elf.sections), 'addrsig symbol section out of range')
            owner = elf.sections[owner]['name']
        else:
            owner = '<SPECIAL:%04x>' % owner
        entries.append({'index': index, 'encoding': encoding.hex(), 'name': symbol['name'],
                        'section': owner, 'value': symbol['value'], 'size': symbol['size'],
                        'info': symbol['info'], 'other': symbol['other']})
    return entries


def verify_aliases(elf, aliases):
    names = {}
    for symbol in elf.symbols:
        if symbol['name'] and symbol['info'] >> 4 in (1, 2):
            names.setdefault(symbol['name'], []).append(symbol)
    for key, value in aliases.items():
        require(len(names.get(key, [])) == 1 and len(names.get(value, [])) == 1,
                'alias or target not unique: ' + key)
        alias, target_symbol = names[key][0], names[value][0]
        require(alias['index'] not in (0, 0xfff1) and alias['index'] == target_symbol['index']
                and alias['value'] == target_symbol['value'], 'alias target mismatch: ' + key)


def experiment(baseline, placed_observer=None, *, object_supplier=None):
    """Optionally supply the exact validated typed objects for each mode.

    object_supplier(mode, original, typed, leaf) must return a mapping with
    mode, typed and leaf. The bytes are checked against this run's observer.
    """
    typed_inputs = {}
    typed_report = None
    if object_supplier is not None:
        spec = importlib.util.spec_from_file_location(
            'typed_split_probe', ROOT / 'experiments/v4160-105c4-typed-split-next/probe.py')
        typed_probe = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(typed_probe)

        def capture(mode, original, typed, leaf):
            require(mode in ('c', 'cpp') and mode not in typed_inputs, 'invalid typed observer mode')
            typed_inputs[mode] = (original, typed, leaf)

        typed_report = typed_probe.run(observer=capture)
        require(typed_report['passed'] and set(typed_inputs) == {'c', 'cpp'},
                'incomplete typed observer')
    helper = survey.load_helper()
    data = helper.snapshot()
    require(data['owner'].count(helper.BLOCK) == 1, 'owner split not unique')
    require(hashlib.sha256(PARSER.read_bytes()).hexdigest() == PARSER_SHA, 'parser pin')
    elf_class = runpy.run_path(str(PARSER))['ELF']
    manifest = json.loads(data['manifest'])
    units = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
    owner = [u['name'] for u in units if u['curated_unit'] == 'src/native/receive/feature_state_records.c']
    require(len(owner) == 1 and len(units) == 140, 'unit inventory')
    profiles = manifest['code_profiles']['queue-consumer-a0-a5']
    compact_path = ROOT / 'src/compact-layout.json'
    compact_raw = compact_path.read_bytes()
    require(helper.sha(compact_raw) == 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b',
            'compact map pin')
    compact = json.loads(compact_raw)
    require(compact['schema'] == 'tsl9-selected-source-layout-compact-v1', 'compact map schema')
    aliases = compact['candidate_aliases']
    require(len(aliases) == 72, 'alias inventory')
    result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'flashable': False,
              'limitations': ['unplaced ET_REL only', 'baseline object provenance trusted',
                              'compiler includes and environment not fully pinned', 'no runtime ABI evidence'],
              'owner': owner[0], 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='tsl9-105c4-aggregate-insert-') as temp:
        temp = Path(temp)
        for mode in ('c', 'cpp'):
            directory = temp / mode
            directory.mkdir()
            split_src = directory / 'feature_state_records.c'
            leaf_src = directory / 'leaf.c'
            split_src.write_bytes(data['owner'].replace(helper.BLOCK, b'', 1))
            leaf_src.write_bytes(data['leaf'])
            split_obj, leaf_obj = directory / 'split.o', directory / 'leaf.o'
            flags = profiles[mode]
            supplied = None
            if object_supplier is None:
                run([helper.CLANG, *flags, '-c', split_src, '-o', split_obj])
                run([helper.CLANG, *flags, '-Dleaf=' + NAME, '-nostdinc', '-c', leaf_src, '-o', leaf_obj])
            else:
                original_raw, typed_raw, leaf_raw = typed_inputs[mode]
                supplied = object_supplier(mode, original_raw, typed_raw, leaf_raw)
                require(isinstance(supplied, dict) and set(supplied) == {'mode', 'typed', 'leaf'},
                        'incomplete object supplier')
                require(supplied['mode'] == mode, 'object supplier mode mismatch')
                for key, expected in (('typed', typed_raw), ('leaf', leaf_raw)):
                    require(type(supplied[key]) is bytes and supplied[key] == expected,
                            'object supplier bytes mismatch: ' + key)
                    require(helper.sha(expected) == typed_report['modes'][mode]['handoff_sha256'][key],
                            'typed observer hash mismatch: ' + key)
                split_obj.write_bytes(supplied['typed'])
                leaf_obj.write_bytes(supplied['leaf'])
            reference = data['bin'][0x105c4-0x8000:0x105d0-0x8000]
            helper.check_target(helper.inspect(split_obj.read_bytes()), 'split', reference)
            helper.check_target(helper.inspect(leaf_obj.read_bytes()), 'leaf', reference)
            objects = []
            for unit in units:
                folder = baseline / mode / unit['name']
                localized = folder / 'localized.o'
                path = localized if localized.is_file() else folder / 'unit.o'
                require(path.is_file(), 'missing baseline input: ' + str(path))
                objects.append(path)
            index = next(i for i, unit in enumerate(units) if unit['name'] == owner[0])
            original_objects = list(objects)
            if supplied is not None:
                baseline_owner_raw = objects[index].read_bytes()
                original_matches_baseline_owner = original_raw == baseline_owner_raw
            rebuilt = directory / 'baseline.o'
            candidate = directory / 'candidate.o'
            run([helper.LD, '-m', 'elf32lriscv', '-r', '--no-relax', *objects, '-o', rebuilt])
            original = baseline / ('NOT-FLASHABLE-unplaced-' + mode + '.o')
            require(original.is_file() and rebuilt.read_bytes() == original.read_bytes(), 'baseline relink differs')
            objects[index:index + 1] = [split_obj, leaf_obj]
            require(len(objects) == 141, 'candidate input count')
            if supplied is not None:
                for key, path in (('typed', split_obj), ('leaf', leaf_obj)):
                    require(path.read_bytes() == typed_inputs[mode][1 if key == 'typed' else 2],
                            'materialized object changed before aggregate: ' + key)
            run([helper.LD, '-m', 'elf32lriscv', '-r', '--no-relax', *objects, '-o', candidate])
            a, b = elf_class(rebuilt), elf_class(candidate)
            base_target, candidate_target = target(a), target(b)
            require('.leaf' not in a.byname and '.text.' + NAME not in b.byname,
                    'unexpected target section inventory')
            require(a.byname['.text.' + NAME]['size'] == 12 and b.byname['.leaf']['size'] == 12,
                    'target section has additional contents')
            require(all(t['size'] == 12 and t['value'] == 0 and t['info'] == 0x12 and t['other'] == 0
                        for t in (base_target, candidate_target)), 'target symbol does not cover section')
            missing = directory / 'missing.o'
            run([helper.LD, '-m', 'elf32lriscv', '-r', '--no-relax',
                 *objects[:index + 1], *objects[index + 2:], '-o', missing])
            missing_elf = elf_class(missing)
            missing_detected = NAME in undefined(missing_elf)
            bad_leaf, bad_aggregate = directory / 'bad-leaf.o', directory / 'bad.o'
            run([helper.CLANG, *flags, '-Dleaf=' + NAME, '-DNEGATIVE', '-nostdinc',
                 '-c', leaf_src, '-o', bad_leaf])
            bad_objects = list(objects)
            bad_objects[index + 1] = bad_leaf
            run([helper.LD, '-m', 'elf32lriscv', '-r', '--no-relax', *bad_objects, '-o', bad_aggregate])
            wrong_predicate_detected = target(elf_class(bad_aggregate))['bytes'] != base_target['bytes']
            require(missing_detected and wrong_predicate_detected, 'negative control not detected')
            rel_a, rel_b = relocation_projection(a), relocation_projection(b)
            headers_a, headers_b = relocation_headers(a), relocation_headers(b)
            symbols_a, symbols_b = symbol_projection(a), symbol_projection(b)
            alias_args = ['--defsym=' + key + '=' + value for key, value in aliases.items()]
            alias_baseline, alias_candidate = directory / 'aliases-baseline.o', directory / 'aliases-candidate.o'
            for src, dst in ((rebuilt, alias_baseline), (candidate, alias_candidate)):
                run([helper.LD, '-r', '--no-relax', *alias_args, src, '-o', dst])
            saved_aliases = baseline / ('NOT-FLASHABLE-candidate-aliases-' + mode + '.o')
            require(saved_aliases.is_file() and saved_aliases.read_bytes() == alias_baseline.read_bytes(),
                    'baseline alias relink differs')
            final_a, final_b = elf_class(alias_baseline), elf_class(alias_candidate)
            for final in (final_a, final_b):
                verify_aliases(final, aliases)
            omitted = directory / 'omitted-alias.o'
            run([helper.LD, '-r', '--no-relax', *alias_args[1:], candidate, '-o', omitted])
            try:
                verify_aliases(elf_class(omitted), aliases)
            except ValueError:
                omitted_alias_detected = True
            else:
                omitted_alias_detected = False
            require(omitted_alias_detected, 'omitted alias control not detected')
            first_key = next(iter(aliases))
            global_symbols = {s['name']: s for s in final_a.symbols
                              if s['name'] and s['info'] >> 4 in (1, 2)}
            expected_symbol = global_symbols[aliases[first_key]]
            wrong_target = next((name for name in aliases.values()
                                 if (global_symbols[name]['index'], global_symbols[name]['value']) !=
                                    (expected_symbol['index'], expected_symbol['value'])), None)
            require(wrong_target is not None, 'no distinct alias target for negative control')
            bad_aliases = dict(aliases)
            bad_aliases[first_key] = wrong_target
            wrong_output = directory / 'wrong-alias.o'
            bad_args = ['--defsym=' + key + '=' + value for key, value in bad_aliases.items()]
            run([helper.LD, '-r', '--no-relax', *bad_args, candidate, '-o', wrong_output])
            try:
                verify_aliases(elf_class(wrong_output), aliases)
            except ValueError:
                wrong_alias_detected = True
            else:
                wrong_alias_detected = False
            require(wrong_alias_detected, 'wrong alias control not detected')
            alias_rel_a, alias_rel_b = relocation_projection(final_a), relocation_projection(final_b)
            alias_header_a, alias_header_b = relocation_headers(final_a), relocation_headers(final_b)
            alias_symbols_a, alias_symbols_b = symbol_projection(final_a), symbol_projection(final_b)
            sig_a, sig_b = addrsig_observation(a), addrsig_observation(b)
            sig_final_a, sig_final_b = addrsig_observation(final_a), addrsig_observation(final_b)
            inputs_a = [input_addrsig(elf_class(path)) for path in original_objects]
            inputs_b = [input_addrsig(elf_class(path)) for path in objects]
            stream_a = b''.join(raw for raw, _ in inputs_a)
            stream_b = b''.join(raw for raw, _ in inputs_b)
            owner_raw, owner_status = inputs_a[index]
            split_raw, split_status = inputs_b[index]
            leaf_raw, leaf_status = inputs_b[index + 1]
            owner_entries = linked_input_entries(elf_class(original_objects[index]))
            split_entries = linked_input_entries(elf_class(objects[index]))
            leaf_entries = linked_input_entries(elf_class(objects[index + 1]))
            unlinked_inputs = []
            for path, (raw, status) in zip(original_objects, inputs_a):
                if status != 'unlinked':
                    continue
                source = path.parent / 'unit.o'
                require(source.is_file(), 'missing pre-localization unit')
                source_raw, source_status = input_addrsig(elf_class(source))
                unlinked_inputs.append({'unit': path.parent.name, 'selected': path.name,
                                        'size': len(raw), 'sha256': helper.sha(raw),
                                        'unit_status': source_status, 'unit_size': len(source_raw),
                                        'unit_sha256': helper.sha(source_raw),
                                        'raw_equal_to_unit': raw == source_raw})
            def projected(entries):
                return Counter((e['name'], e['section'], e['value'], e['size'], e['info'], e['other'])
                               for e in entries if e['name'] != NAME)
            result['cases'][mode] = {'baseline_relink_exact': True, 'baseline_inputs': 140,
                                     'candidate_inputs': len(objects),
                                     'baseline_target': base_target, 'candidate_target': candidate_target,
                                     'target_bytes_equal': base_target['bytes'] == candidate_target['bytes'],
                                     'other_allocated_sections_equal': alloc_sections(a) == alloc_sections(b),
                                     'target_incoming_relocations': incoming(a),
                                     'target_incoming_relocations_equal': incoming(a) == incoming(b),
                                     'all_relocation_projection_count': sum(rel_a.values()),
                                     'all_relocation_projections_equal': rel_a == rel_b,
                                     'relocation_header_projection_count': sum(headers_a.values()),
                                     'relocation_header_projections_equal': headers_a == headers_b,
                                     'baseline_only_headers': list((headers_a - headers_b).items())[:5],
                                     'candidate_only_headers': list((headers_b - headers_a).items())[:5],
                                     'symbol_projection_count': sum(symbols_a.values()),
                                     'symbol_projections_equal': symbols_a == symbols_b,
                                     'baseline_only_symbols': list((symbols_a - symbols_b).items())[:8],
                                     'candidate_only_symbols': list((symbols_b - symbols_a).items())[:8],
                                     'alias_baseline_relink_exact': True,
                                     'alias_count_verified_each': len(aliases),
                                     'omitted_alias_detected': omitted_alias_detected,
                                     'wrong_alias_detected': wrong_alias_detected,
                                     'alias_target_bytes_equal': target(final_a)['bytes'] == target(final_b)['bytes'],
                                     'alias_other_allocated_sections_equal': alloc_sections(final_a) == alloc_sections(final_b),
                                     'alias_relocation_projection_equal': alias_rel_a == alias_rel_b,
                                     'alias_relocation_header_projection_equal': alias_header_a == alias_header_b,
                                     'alias_undefined_names_equal': undefined(final_a) == undefined(final_b),
                                     'alias_undefined_count_baseline': len(undefined(final_a)),
                                     'alias_symbol_projections_equal': alias_symbols_a == alias_symbols_b,
                                     'alias_baseline_only_symbols': list((alias_symbols_a - alias_symbols_b).items())[:8],
                                     'alias_candidate_only_symbols': list((alias_symbols_b - alias_symbols_a).items())[:8],
                                     'addrsig_baseline': sig_a, 'addrsig_candidate': sig_b,
                                     'alias_addrsig_baseline': sig_final_a, 'alias_addrsig_candidate': sig_final_b,
                                     'input_addrsig_link_status_baseline': dict(Counter(status for _, status in inputs_a)),
                                     'input_addrsig_link_status_candidate': dict(Counter(status for _, status in inputs_b)),
                                     'unlinked_baseline_inputs': unlinked_inputs,
                                     'baseline_output_equals_input_concat': stream_a == a.data(a.byname['.llvm_addrsig']),
                                     'candidate_output_equals_input_concat': stream_b == b.data(b.byname['.llvm_addrsig']),
                                     'owner_addrsig': {'size': len(owner_raw), 'sha256': helper.sha(owner_raw), 'link': owner_status},
                                     'split_addrsig': {'size': len(split_raw), 'sha256': helper.sha(split_raw), 'link': split_status},
                                     'leaf_addrsig': {'size': len(leaf_raw), 'sha256': helper.sha(leaf_raw), 'link': leaf_status},
                                     'owner_equals_split_plus_leaf': owner_raw == split_raw + leaf_raw,
                                     'input_addrsig_entry_counts': [len(owner_entries), len(split_entries), len(leaf_entries)],
                                     'input_addrsig_encoding_widths': [dict(Counter(len(e['encoding']) // 2 for e in entries)) for entries in (owner_entries, split_entries, leaf_entries)],
                                     'input_addrsig_target_entries': [[e for e in entries if e['name'] == NAME] for entries in (owner_entries, split_entries, leaf_entries)],
                                     'input_addrsig_other_projection_equal': projected(owner_entries) == projected(split_entries) + projected(leaf_entries),
                                     'other_input_addrsig_streams_equal': ([r for r, _ in inputs_a[:index]] == [r for r, _ in inputs_b[:index]] and [r for r, _ in inputs_a[index + 1:]] == [r for r, _ in inputs_b[index + 2:]]),
                                     'baseline_only_relocations': list((rel_a - rel_b).items())[:5],
                                     'candidate_only_relocations': list((rel_b - rel_a).items())[:5],
                                     'global_weak_undefined_names_equal': undefined(a) == undefined(b),
                                     'missing_leaf_detected': missing_detected,
                                     'wrong_predicate_detected': wrong_predicate_detected,
                                     'baseline_sha256': helper.sha(rebuilt.read_bytes()),
                                     'candidate_sha256': helper.sha(candidate.read_bytes())}
            if supplied is not None:
                result['cases'][mode]['object_injection'] = {
                    'mode': mode, 'kind': 'validated-typed',
                    'sha256': dict(typed_report['modes'][mode]['handoff_sha256']),
                    'typed_profile': typed_report['modes'][mode]['profile'],
                    'aggregate_profile_flags': flags,
                    'original_matches_selected_baseline_owner_bytes': original_matches_baseline_owner,
                    'selected_baseline_owner_sha256': helper.sha(baseline_owner_raw),
                    'original_owner_binding_verified': original_matches_baseline_owner,
                    'verified_before_candidate_link': True}
            if placed_observer is not None:
                result['cases'][mode]['placed_observation'] = placed_observer(
                    mode, alias_baseline, alias_candidate, directory, elf_class, helper.LD, compact)
        require(helper.snapshot() == data, 'pinned inputs changed during experiment')
        require(compact_path.read_bytes() == compact_raw, 'compact map changed during experiment')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--baseline', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = experiment(args.baseline.resolve())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
