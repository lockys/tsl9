"""Compare one compiler flag in the offline 105c4 aggregate; never a gate."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/v4160-105c4-real-object-contract-next'))
import aggregate_insert_probe as a
from selected_link_probe import CALLERS, WITNESSES, decode_pcrel_pair
import selected_layout_inventory as inventory
import dispatcher_full_direct as dispatcher

COMMENT = ('$d', '.comment', 0, 0, 0, 0)
ABS = ('$d', '<SPECIAL:fff1>', 0, 0, 0, 0)


def identities(elf):
    return [tuple(e[key] for key in ('name', 'section', 'value', 'size', 'info', 'other'))
            for e in a.linked_input_entries(elf)]


def attribute_marker(elf):
    attrs = elf.byname['.riscv.attributes']
    matches = [(sec, i, row) for sec, table in elf.symbol_tables.items()
               for i, row in enumerate(table) if row['index'] == attrs['index']
               and row['info'] == row['other'] == row['value'] == row['size'] == 0
               and re.fullmatch(r'\$d(?:\.[0-9]+)?', row['name'])]
    a.require(len(matches) == 1, 'attribute marker inventory')
    return matches[0]


def restore_leaf_addrsig(elf, before, stripped, directory):
    """Restore one fixed-width entry in a trusted, freshly built leaf only."""
    sig = stripped.byname['.llvm_addrsig']
    a.require(len(stripped.symbol_tables) == 1 and sig['size'] == 1 and sig['link'] == 0,
              'unexpected stripped leaf tables')
    table_index, table = next(iter(stripped.symbol_tables.items()))
    code = stripped.byname['.leaf']
    identity = identities(before)
    a.require(len(identity) == 1 and identity[0][:2] == (a.NAME, '.leaf'), 'leaf source identity')
    matches = [i for i, s in enumerate(table) if s['index'] == code['index'] and
               (s['name'], '.leaf', s['value'], s['size'], s['info'], s['other']) == identity[0]]
    a.require(len(matches) == 1 and 0 < matches[0] < 128, 'unique one-byte leaf ordinal required')
    new = matches[0]
    old = stripped.data(sig)[0]
    raw = bytearray(stripped.raw)
    shoff = struct.unpack_from('<I', raw, 32)[0]
    shentsize, shnum = struct.unpack_from('<HH', raw, 46)
    a.require(shentsize == 40 and shnum == len(stripped.sections) and 0 < sig['index'] < shnum and
              0 < table_index < shnum and shoff + 40 * shnum <= len(raw), 'ELF32 section headers')
    field = shoff + shentsize * sig['index'] + 24
    a.require(struct.unpack_from('<I', raw, field)[0] == 0, 'expected unlinked addrsig')
    struct.pack_into('<I', raw, field, table_index)
    wrong = directory / 'wrong-ordinal.o'
    raw[sig['offset']] = 0  # Null symbol, never the leaf definition.
    wrong.write_bytes(raw)
    a.require(identities(elf(wrong)) != identity, 'wrong ordinal not detected')
    raw[sig['offset']] = old
    link_only = directory / 'link-only.o'
    link_only.write_bytes(raw)
    observed_link_only = identities(elf(link_only)) == identity if old < len(table) else False
    a.require(observed_link_only == (old == new), 'link-only control verdict')
    raw[sig['offset']] = new
    repaired = directory / 'remapped.o'
    repaired.write_bytes(raw)
    a.require(identities(elf(repaired)) == identity, 'remapped identity mismatch')
    print(f'leaf addrsig ordinal {old} -> {new}; link-only identity match={observed_link_only}; wrong ordinal detected')
    return repaired, new


def run(baseline, objcopy=None, *, dispatcher_input=None):
    helper = a.survey.load_helper()
    data = helper.snapshot()
    manifest = json.loads(data['manifest'])
    units = manifest['native_units'] + manifest['native_data_units'] + [manifest['window'], manifest['opaque']]
    owners = [i for i, u in enumerate(units) if u['curated_unit'] == 'src/native/receive/feature_state_records.c']
    a.require(len(owners) == 1 and len(units) == 140, 'baseline inventory')
    index = owners[0]
    compact_path = ROOT / 'src/compact-layout.json'
    compact = compact_path.read_bytes()
    a.require(helper.sha(compact) == 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b', 'compact map pin')
    aliases = json.loads(compact)['candidate_aliases']
    a.require(len(aliases) == 72, 'alias inventory')
    a.require(hashlib.sha256(a.PARSER.read_bytes()).hexdigest() == a.PARSER_SHA, 'parser pin')
    elf = runpy.run_path(str(a.PARSER))['ELF']
    original_bin = data['bin']
    ref = original_bin[0x105c4-0x8000:0x105d0-0x8000].hex()
    a.require(data['owner'].count(helper.BLOCK) == 1, 'owner split is not unique')
    with tempfile.TemporaryDirectory(prefix='tsl9-aggregate-no-ident-') as temp:
        d = Path(temp)

        def command(*args):
            p = subprocess.run(args, cwd=d, capture_output=True, timeout=120)
            a.require(p.returncode == 0, p.stderr.decode(errors='replace')[-2000:])

        def direct_target(mode, tag, inputs, *, missing=False):
            # Root only this routine; other input sections are deliberately discarded.
            script, output = d / 'direct.ld', d / (tag + '-direct.elf')
            script.write_text(f'ENTRY({a.NAME})\nSECTIONS {{ .target 0x105c4 : '
                              f'{{ KEEP(*(.text.{a.NAME})) KEEP(*(.leaf)) }} }}\n'
                              f'ASSERT(DEFINED({a.NAME}), "missing 105c4 definition")\n', encoding='ascii')
            argv = (helper.LD, '-m', 'elf32lriscv', '--no-relax', '--gc-sections',
                    '--no-undefined', '--fatal-warnings', '-T', script, *inputs, '-o', output)
            if missing:
                p = subprocess.run(argv, cwd=d, capture_output=True, timeout=120)
                a.require(p.returncode != 0 and b'missing 105c4 definition' in p.stderr, 'unexpected omitted-leaf result: ' + p.stderr.decode(errors='replace')[-1500:])
                print(f'{mode} {tag}: missing entry rejected')
                return None
            command(*argv)
            result = elf(output)
            target = a.target(result)
            a.require(target['value'] == 0x105c4 and target['size'] == 12 and target['bytes'] == ref,
                      'direct target does not match BIN')
            print(f'{mode} {tag}: strict direct target at 0x105c4, 12 BIN bytes match')
            allocated = a.alloc_sections(result)
            a.require('.target' in allocated, 'missing allocated target section')
            print(f'{mode} {tag}: allocated sections {sorted(allocated)}')
            return allocated, target

        def direct_callers(mode, tag, inputs):
            script, output = d / 'callers.ld', d / (tag + '-callers.elf')
            layout = {'.target': (0x105c4, f'KEEP(*(.text.{a.NAME})) KEEP(*(.leaf))'),
                      '.dep107c6': (0x107c6, '*(.text.tsl9_feature_state_records_provider_107c6)'),
                      '.dep1083c': (0x1083c, '*(.text.tsl9_feature_external_1083c)'),
                      '.near': (0x10bbe, '*(.text.tsl9_feature_state_records_block_10bbe)')}
            for i, (name, offset, pc) in enumerate(CALLERS):
                layout[f'.caller{i}'] = (pc-offset, f'KEEP(*({name}))')
            lines = [f'ENTRY({a.NAME})', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
            lines.extend(f'{name} {addr:#x} : SUBALIGN(1) {{ {body} }} :NONE'
                         for name, (addr, body) in sorted(layout.items(), key=lambda item: item[1][0]))
            lines.append('}')
            script.write_text('\n'.join(lines) + '\n', encoding='ascii')
            argv = (helper.LD, '-m', 'elf32lriscv', '--no-relax', '--gc-sections',
                    '--no-undefined', '--error-limit=0', '-T', script, *inputs, '-o', output)
            command(*argv)
            result = elf(output)
            target = a.target(result)
            a.require(target['value'] == 0x105c4 and target['bytes'] == ref, 'direct caller target does not match BIN')
            pairs = []
            for i, (_, offset, pc) in enumerate(CALLERS):
                sec = result.byname[f'.caller{i}']
                pair = result.data(sec)[offset:offset+8]
                a.require(sec['address'] + offset == pc and decode_pcrel_pair(pair, pc) == 0x105c4 and
                          pair == original_bin[pc-0x8000:pc-0x8000+8], 'direct caller pair mismatch')
                pairs.append(pair.hex())
            allocated = a.alloc_sections(result)
            a.require(set(allocated) == set(layout) | ({'.eh_frame'} if mode == 'cpp' else set()),
                      f'unexpected retained sections: {sorted(allocated)}')
            matched = []
            for name, (addr, _) in sorted(layout.items(), key=lambda item: item[1][0]):
                sec = result.byname[name]
                code = result.data(sec)
                a.require(sec['address'] == addr and sec['flags'] & 4 and len(code) > 0 and
                          code == original_bin[addr-0x8000:addr-0x8000+len(code)],
                          f'full code mismatch at {addr:#x}: {code.hex()}')
                matched.append((hex(addr), len(code)))
            print(f'{mode} {tag}: original-position code {matched}, {sum(n for _, n in matched)} BIN bytes; no numeric witnesses')
            return pairs, allocated

        def direct_selected(mode, tag, inputs, selection):
            script, output = d / 'selected.ld', d / 'selected.elf'
            lines = [f'ENTRY({a.NAME})', 'PHDRS { evidence PT_NULL FLAGS(0); }', 'SECTIONS {']
            for i, row in enumerate(selection):
                name = inventory.LEAF if tag != 'stock' and row['name'] == inventory.TARGET else row['name']
                lines.append(f' .selected{i} {row["start"]:#x} : SUBALIGN(1) {{ KEEP(*({name})) }} :NONE')
            if dispatcher_input is not None:
                _, fragments, internal, external = dispatcher_input
                for i, f in enumerate(fragments):
                    lines.append(f' .piece{i} {f["start"]:#x} : SUBALIGN(1) {{ KEEP(*({f["section"]})) }} :NONE')
                lines.append(' .defaults 0x1a69c : { KEEP(*(.fixture_defaults)) } :NONE')
                for name, address in (internal | external | WITNESSES).items():
                    owners = [(f'.selected{i}', r['start']) for i, r in enumerate(selection)
                              if r['start'] <= address < r['start'] + r['size']]
                    owners += [(f'.piece{i}', f['start']) for i, f in enumerate(fragments)
                               if f['start'] <= address < f['start'] + f['size']]
                    if address == 0x1a69c:
                        owners.append(('.defaults', address))
                    a.require(len(owners) <= 1, 'ambiguous witness placement')
                    if owners:
                        section, base_addr = owners[0]
                        lines.append(f' {name} = ADDR({section}) + {address-base_addr};')
                fixture = d / 'defaults.S'
                fixture.write_text('.section .fixture_defaults,"a",@progbits\n.byte ' +
                                   ','.join(map(str, original_bin[0x1269c:0x126a0])) + '\n', encoding='ascii')
                provider = d / 'defaults.o'
                command(helper.CLANG, '--target=riscv32', '-march=rv32imac', '-c', fixture, '-o', provider)
                inputs = [*inputs, *(f['obj'] for f in fragments), provider]
            lines += [' /DISCARD/ : { *(.text*) *(.rodata*) *(.srodata*) *(.data*) *(.bss*) *(.sdata*) *(.sbss*) *(.eh_frame*) *(.comment) *(.note*) *(.riscv.attributes) *(.llvm_addrsig) }', '}']
            script.write_text('\n'.join(lines) + '\n', encoding='ascii')
            argv = (helper.LD, '-m', 'elf32lriscv', '--no-relax', '--no-undefined', '--error-limit=0',
                    '-T', script, *inputs, '-o', output)
            gp = '--defsym=__global_pointer$=0x20004000'
            alias_flags = tuple(f'--defsym={name}={value}' for name, value in aliases.items())
            def undefined(extra, link_argv=argv):
                strict = subprocess.run((*link_argv, gp, *extra), cwd=d, capture_output=True, timeout=120)
                errors = strict.stderr.decode(errors='replace')
                missing = set(re.findall(r'undefined (?:hidden )?symbol: ([^\r\n]+)', errors))
                a.require(strict.returncode != 0 and missing, 'direct selected strict diagnostic')
                return missing
            raw_missing = undefined(())
            missing = undefined(alias_flags)
            values = WITNESSES if dispatcher_input is None else external | WITNESSES
            expected_missing = {'tsl9_boot_resident_40000'} if dispatcher_input is not None else set(WITNESSES)
            a.require(missing == expected_missing and raw_missing - missing == aliases.keys(),
                      f'direct selected missing set: raw={len(raw_missing)}, after aliases={sorted(missing)}')
            command(*argv, gp, *alias_flags, *(f'--defsym={name}={values[name]:#x}' for name in sorted(missing)))
            if dispatcher_input is not None:
                checks = [(f'.piece{i}', f['start'], f['size']) for i, f in enumerate(fragments)]
                checks.append(('.defaults', 0x1a69c, 4))
            else:
                checks = []
            result = elf(output)
            def probe_direct_aliases(label, names):
                direct_inputs = list(inputs)
                by_input = {}
                for old in names:
                    for i, rel in locations[old]:
                        a.require(rel['symbol']['index'] == 0, 'direct input symbol must be undefined')
                        by_input.setdefault(i, {})[old] = aliases[old]
                def relocation_keys(obj, rename):
                    return Counter((r['owner'], r['offset'], r['type'], r['addend'],
                                    rename.get(r['symbol']['name'], r['symbol']['name'])) for r in obj.relocations)
                for i, renames in by_input.items():
                    before = elf(inputs[i])
                    edited = d / f'direct-alias-{label}-{i}.o'
                    a.require(len(set(renames.values())) == len(renames) and
                              not set(renames.values()) & {s['name'] for s in before.symbols}, 'direct symbol collision in owner')
                    command(objcopy, *(f'--redefine-sym={old}={new}' for old, new in renames.items()), inputs[i], edited)
                    after = elf(edited)
                    a.require(relocation_keys(before, renames) == relocation_keys(after, {}) and
                              a.alloc_sections(before) == a.alloc_sections(after), 'unexpected direct input changes')
                    direct_inputs[i] = edited
                remaining = tuple(f'--defsym={n}={v}' for n, v in aliases.items() if n not in names)
                a.require(undefined(remaining) == missing | set(names), 'omit-only undefined inventory mismatch')
                prefix = argv[:argv.index('-T')+2]
                direct_output = d / f'selected-direct-{label}.elf'
                if label == 'multi-reference':
                    old, = names
                    counts = Counter(i for i, rel in locations[old])
                    omitted = next(i for i, count in counts.items() if count == 1)
                    partial = list(direct_inputs)
                    partial[omitted] = inputs[omitted]
                    partial_argv = (*prefix, *partial, '-o', d / 'selected-direct-partial.elf')
                    witness_flags = tuple(f'--defsym={name}={values[name]:#x}' for name in sorted(missing))
                    a.require(undefined((*remaining, *witness_flags), partial_argv) == {old},
                              'one unchanged relocation must leave exactly the old alias unresolved')
                    print(f'{mode} {tag}: one unchanged relocation rejected: {old}')
                if label == 'same-object':
                    old, = names
                    new = aliases[old]
                    i, wanted = locations[old][0]
                    partial = list(direct_inputs)
                    mutant = d / 'same-object-partial.o'
                    command(objcopy, f'--add-symbol={old}=0,global', direct_inputs[i], mutant)
                    obj = elf(mutant)
                    old_entries = [(table, ordinal) for table, entries in obj.symbol_tables.items()
                                   for ordinal, sym in enumerate(entries) if sym['name'] == old and sym['index'] == 0xfff1]
                    a.require(len(old_entries) == 1, 'negative-control placeholder symbol')
                    table, old_ordinal = old_entries[0]
                    raw_mutant = bytearray(obj.raw)
                    struct.pack_into('<H', raw_mutant, obj.sections[table]['offset'] + 16 * old_ordinal + 14, 0)
                    sites = []
                    for sec in obj.sections:
                        if (sec['type'] != 4 or sec['link'] != table or
                                obj.sections[sec['info']]['name'] != wanted['owner']):
                            continue
                        for off in range(sec['offset'], sec['offset'] + sec['size'], 12):
                            site, info, addend = struct.unpack_from('<IIi', raw_mutant, off)
                            if ((site, info & 255, addend) == (wanted['offset'], wanted['type'], wanted['addend']) and
                                    obj.symbol_tables[table][info >> 8]['name'] == new):
                                sites.append(off + 4)
                    a.require(len(sites) == 1, 'negative-control relocation slot')
                    struct.pack_into('<I', raw_mutant, sites[0], (old_ordinal << 8) | wanted['type'])
                    mutant.write_bytes(raw_mutant)
                    src = elf(direct_inputs[i])
                    altered = elf(mutant)
                    expected = relocation_keys(src, {})
                    site_key = (wanted['owner'], wanted['offset'], wanted['type'], wanted['addend'])
                    expected[(*site_key, new)] -= 1
                    expected[(*site_key, old)] += 1
                    a.require(expected == relocation_keys(altered, {}) and a.alloc_sections(src) == a.alloc_sections(altered),
                              'negative control must change exactly one relocation reference')
                    partial[i] = mutant
                    partial_argv = (*prefix, *partial, '-o', d / 'same-object-partial.elf')
                    witness_flags = tuple(f'--defsym={name}={values[name]:#x}' for name in sorted(missing))
                    a.require(undefined((*remaining, *witness_flags), partial_argv) == {old},
                              'one restored same-object relocation must leave only old alias unresolved')
                    print(f'{mode} {tag}: same-object negative: one original reference at {wanted["owner"]}+{wanted["offset"]:#x}; rejected {old}')
                if label == 'batch-all':
                    a.require(not remaining and missing == {'tsl9_boot_resident_40000'}, 'unexpected all-direct dependencies')
                    unresolved_argv = (*prefix, *direct_inputs, '-o', d / 'all-direct-no-resident.elf')
                    a.require(undefined((), unresolved_argv) == missing, 'resident must be the only unresolved symbol')
                    print(f'{mode} {tag}: all-direct without resident witness: only {sorted(missing)} unresolved')
                command(*prefix, *direct_inputs, '-o', direct_output, gp, *remaining,
                        *(f'--defsym={name}={values[name]:#x}' for name in sorted(missing)))
                direct = elf(direct_output)
                a.require(not any(s['name'] in names and s['index'] != 0 for s in direct.symbols), 'removed alias still defined')
                a.verify_aliases(direct, {n: v for n, v in aliases.items() if n not in names})
                if label == 'batch-all':
                    resident_defs = [(s['index'], s['value']) for s in direct.symbols
                                     if s['name'] in missing and s['index'] != 0]
                    a.require(resident_defs == [(0xfff1, 0x40000)], 'all-direct resident must remain ABS 0x40000')
                a.require(a.alloc_sections(direct) == a.alloc_sections(result) and
                          all(direct.byname[n]['address'] == result.byname[n]['address']
                              for n in a.alloc_sections(result)), 'direct output drift')
                print(f'{mode} {tag}: direct {label}: {len(aliases)-len(names)} aliases; '
                      f'{sum(len(locations[n]) for n in names)} input relocations across {len(by_input)} objects; '
                      f'allocated projection equal; omit-only rejected; replaced {sorted(names)}')

            if dispatcher_input is not None:
                kept = {r['name'] for r in selection} | {f['section'] for f in fragments} | {'.fixture_defaults'}
                if tag != 'stock':
                    kept.remove(inventory.TARGET)
                    kept.add(inventory.LEAF)
                locations, input_names, definitions = {}, [], {}
                targets = set(aliases.values())
                for i, path in enumerate(inputs):
                    obj = elf(path)
                    input_names.append({s['name'] for s in obj.symbols})
                    for sym in obj.symbols:
                        idx, binding = sym['index'], sym['info'] >> 4
                        if sym['name'] in targets and idx and binding in (1, 2):
                            retained = 0 < idx < len(obj.sections) and obj.sections[idx]['name'] in kept
                            definitions.setdefault(sym['name'], []).append((binding, retained))
                    for rel in obj.relocations:
                        name = rel['symbol']['name']
                        if name in aliases:
                            locations.setdefault(name, []).append((i, rel))
                selected = []
                for rel_type in (23, 17, 45, 1):
                    choices = ['tsl9_boot_main_9008'] if rel_type == 23 else sorted(locations)
                    for old in choices:
                        refs = locations[old]
                        if len(refs) != 1:
                            continue
                        i, rel = refs[0]
                        if (rel['type'], rel['addend'], rel['symbol']['index']) != (rel_type, 0, 0):
                            continue
                        before = elf(inputs[i])
                        if any(s['name'] == aliases[old] for s in before.symbols):
                            continue
                        probe_direct_aliases(str(rel_type), [old])
                        selected.append(old)
                        break
                    else:
                        raise ValueError(f'no single-reference alias candidate for relocation type {rel_type}')
                a.require(len(set(selected)) == 4, 'expected four distinct aliases')
                probe_direct_aliases('batch-four', selected)
                for old, refs in sorted(locations.items()):
                    counts = Counter(i for i, _ in refs)
                    if len(counts) < 2 or 1 not in counts.values():
                        continue
                    if any(rel['symbol']['index'] != 0 for _, rel in refs):
                        continue
                    if any(s['name'] == aliases[old] for i in counts for s in elf(inputs[i]).symbols):
                        continue
                    probe_direct_aliases('multi-reference', [old])
                    selected.append(old)
                    break
                else:
                    raise ValueError('no multi-reference alias with an isolated single relocation')
                for old, refs in sorted(locations.items()):
                    counts = Counter(i for i, _ in refs)
                    if not any(n > 1 for n in counts.values()):
                        continue
                    if any(rel['symbol']['index'] != 0 for _, rel in refs):
                        continue
                    if any(s['name'] == aliases[old] for i in counts for s in elf(inputs[i]).symbols):
                        continue
                    probe_direct_aliases('same-object', [old])
                    selected.append(old)
                    print(f'{mode} {tag}: same-object replacement counts {sorted(counts.values())}')
                    break
                else:
                    raise ValueError('no eligible same-object alias')
                a.require(len(set(selected)) == 6 and sum(len(locations[n]) for n in selected) == 8,
                          'expected six distinct aliases and eight relocations')
                probe_direct_aliases('batch-six', selected)
                eligible, rejected = [], {}
                occupied = {(i, aliases[old]) for old in selected for i, _ in locations[old]}
                for old in sorted(aliases.keys() - set(selected)):
                    new = aliases[old]
                    refs = locations.get(old, ())
                    keys = {(i, new) for i, _ in refs}
                    reasons = set()
                    if not any(r['owner'] in kept for _, r in refs):
                        reasons.add('no-retained-reference')
                    if any(r['symbol']['index'] != 0 for _, r in refs):
                        reasons.add('defined-at-reference')
                    if definitions.get(new) != [(1, True)]:
                        reasons.add('not-one-strong-retained-definition')
                    if new in aliases:
                        reasons.add('target-is-alias')
                    if any(new in input_names[i] for i, _ in refs):
                        reasons.add('existing-name-in-owner')
                    if keys & occupied:
                        reasons.add('batch-target-collision')
                    if reasons:
                        rejected[old] = sorted(reasons)
                    else:
                        eligible.append(old)
                        occupied.update(keys)
                a.require(len(eligible) + len(rejected) == 66, 'remaining alias inventory incomplete')
                print(f'{mode} {tag}: remaining inventory: {len(eligible)} eligible, {len(rejected)} deferred: {rejected}')
                a.require(len(eligible) >= 12, 'expected twelve inventory-cleared aliases')
                probe_direct_aliases('batch-eighteen', [*selected, *eligible[:12]])
                all_names = [*selected, *eligible]
                a.require(set(all_names) == aliases.keys(), 'not all named aliases cleared the inventory')
                probe_direct_aliases('batch-all', all_names)
            raw = result.raw
            phoff = struct.unpack_from('<I', raw, 28)[0]
            entsize, count = struct.unpack_from('<HH', raw, 42)
            a.require(entsize >= 32 and phoff + entsize * count <= len(raw) and all(
                struct.unpack_from('<I', raw, phoff + i * entsize)[0] != 1 for i in range(count)), 'unexpected program headers')
            a.require(set(a.alloc_sections(result)) == ({f'.selected{i}' for i in range(len(selection))} | {n for n, _, _ in checks}), 'direct selected inventory')
            snapshots, differences = [], []
            for i, row in enumerate(selection):
                sec = result.byname[f'.selected{i}']
                address, size = row['start'], row['size']
                code = result.data(sec)
                a.require(sec['address'] == address and len(code) == sec['size'] == size, 'direct selected placement')
                snapshots.append((sec['flags'], sec['type'], code))
                expected = original_bin[address-0x8000:address-0x8000+size]
                differences.extend(address + j for j, (x, y) in enumerate(zip(code, expected)) if x != y)
            for name, address, size in checks:
                sec = result.byname[name]
                code = result.data(sec)
                a.require(sec['address'] == address and sec['size'] == size and
                          code == original_bin[address-0x8000:address-0x8000+size], 'added section mismatch ' + name)
                snapshots.append((sec['flags'], sec['type'], code))
            provider_audit = None
            if checks:
                named_defs, references = {}, {}
                resident = 'tsl9_boot_resident_40000'
                for path in inputs:
                    obj = elf(path)
                    for sym in obj.symbols:
                        idx = sym['index']
                        if (sym['info'] >> 4 in (1, 2) and 0 < idx < len(obj.sections) and
                                obj.sections[idx]['name'] in kept):
                            named_defs.setdefault(sym['name'], []).append((obj.sections[idx]['name'], sym['value']))
                    for rel in obj.relocations:
                        name = rel['symbol']['name']
                        if name in aliases or name == resident:
                            references.setdefault(name, []).append((rel['owner'], rel['offset'], rel['type'], rel['addend'], rel['owner'] in kept))
                a.require(all(len(named_defs.get(name, ())) == 1 for name in aliases.values()), 'alias target input provider not unique')
                a.require(resident not in named_defs and all(any(r[4] for r in references.get(name, ())) for name in aliases.keys() | {resident}),
                          'undefined reference inventory')
                a.verify_aliases(result, aliases)
                sym = [s for s in result.symbols if s['name'] == resident and s['index'] != 0]
                a.require(len(sym) == 1 and sym[0]['index'] == 0xfff1 and sym[0]['value'] == 0x40000,
                          'resident not represented by exact absolute witness')
                active = sorted(r for r in references[resident] if r[4])
                alias_types = Counter(r[2] for name in aliases for r in references[name] if r[4])
                print(f'{mode} {tag}: {len(aliases)} aliases backed by named inputs; '
                      f'{sum(alias_types.values())} retained alias relocations {sorted(alias_types.items())}; resident references {active}')
                provider_audit = alias_types, active
                extents = sorted([(r['start'], r['size']) for r in selection] + [(addr, size) for _, addr, size in checks])
                cursor = 0x8000
                for addr, size in extents:
                    a.require(addr == cursor and size > 0, 'full replay gap or overlap')
                    cursor += size
                a.require(cursor == 0x8000 + len(original_bin), 'full replay end')
                print(f'{mode} {tag}: full {len(extents)} sections / {len(original_bin)} BIN bytes; residual numeric witnesses: {sorted(missing)}')
            a.require(not differences, f'unexpected BIN differences: {len(differences)} {differences[:8]}')
            print(f'{mode} {tag}: direct selected {len(selection)} sections / {sum(r["size"] for r in selection)} bytes; '
                  f'{len(differences)} BIN differences, undefined {len(raw_missing)} -> {len(missing)} with aliases, zero PT_LOAD')
            return snapshots, differences, raw_missing, provider_audit

        split_src, leaf_src = d / 'feature_state_records.c', d / 'leaf.c'
        split_src.write_bytes(data['owner'].replace(helper.BLOCK, b'', 1))
        leaf_src.write_bytes(data['leaf'])
        for mode in ('c', 'cpp') if dispatcher_input is None else (dispatcher_input[0],):
            flags = manifest['code_profiles']['queue-consumer-a0-a5'][mode]
            objects = []
            for u in units:
                folder = baseline / mode / u['name']
                localized = folder / 'localized.o'
                objects.append(localized if localized.is_file() else folder / 'unit.o')
            split = d / 'split.o'
            command(helper.CLANG, *flags, '-c', split_src, '-o', split)
            base = d / 'base.o'
            shared = (helper.LD, '-m', 'elf32lriscv', '-r', '--no-relax')
            command(*shared, *objects, '-o', base)
            a.require(base.read_bytes() == (baseline / f'NOT-FLASHABLE-unplaced-{mode}.o').read_bytes(), 'baseline relink mismatch')
            base_alias = d / 'base-alias.o'
            alias_args = tuple(f'--defsym={name}={value}' for name, value in aliases.items())
            command(*shared, *alias_args, base, '-o', base_alias)
            a.require(base_alias.read_bytes() == (baseline / f'NOT-FLASHABLE-candidate-aliases-{mode}.o').read_bytes(), 'alias baseline relink mismatch')
            direct_base = direct_target(mode, 'stock', objects) if objcopy is not None else None
            callers_base = direct_callers(mode, 'stock', objects) if objcopy is not None else None
            selection = inventory.plan(elf(base).sections, json.loads(compact))['selected']
            a.require(len(selection) == 6278 and sum(r['size'] for r in selection) == 73672, 'selected plan inventory')
            selected_base = direct_selected(mode, 'stock', objects, selection) if objcopy is not None else None
            normal_leaf = None
            control_streams = {}
            variants = [('control', (), Counter([COMMENT, ABS])),
                        ('no-ident', ('-fno-ident',), Counter([ABS]))]
            if objcopy is not None:
                variants += [('strip-marker', ('-fno-ident',), Counter()),
                             ('clear-marker-name', ('-fno-ident',), Counter()),
                             ('remap-stripped', ('-fno-ident',), Counter())]
            for variant, extra, delta in variants:
                leaf, candidate, candidate_alias = (d / (variant + suffix) for suffix in ('-leaf.o', '-agg.o', '-alias.o'))
                command(helper.CLANG, *flags, *extra, '-Dleaf=' + a.NAME, '-nostdinc', '-c', leaf_src, '-o', leaf)
                leaf_elf = elf(leaf)
                if normal_leaf is None:
                    normal_leaf = leaf_elf
                expected_identity = identities(normal_leaf)
                a.require(identities(leaf_elf) == expected_identity and len(expected_identity) == 1, 'leaf addrsig identity drift')
                final_leaf_byte = 4
                if variant in ('strip-marker', 'clear-marker-name', 'remap-stripped'):
                    sec_index, ordinal, row = attribute_marker(leaf_elf)
                    before = leaf_elf
                    altered = d / (variant + '-altered.o')
                    if variant != 'clear-marker-name':
                        command(objcopy, '--strip-symbol=' + row['name'], leaf, altered)
                    else:
                        raw = bytearray(before.raw)
                        symtab = before.sections[sec_index]
                        a.require(symtab['entry_size'] == 16 and ordinal > 0, 'symbol entry format')
                        struct.pack_into('<I', raw, symtab['offset'] + 16 * ordinal, 0)
                        altered.write_bytes(raw)
                    leaf = altered
                    leaf_elf = elf(leaf)
                    attrs = '.riscv.attributes'
                    a.require(before.data(before.byname[attrs]) == leaf_elf.data(leaf_elf.byname[attrs]), 'leaf attribute bytes')
                    a.require(a.alloc_sections(before) == a.alloc_sections(leaf_elf) and
                              a.relocation_projection(before) == a.relocation_projection(leaf_elf), 'leaf alloc/reloc drift')
                    raw_sig, status = a.input_addrsig(leaf_elf)
                    a.require(raw_sig == a.input_addrsig(before)[0], 'leaf raw addrsig drift')
                    if variant != 'clear-marker-name':
                        a.require(status == 'unlinked', 'strip unexpectedly preserves symtab linkage')
                        if variant == 'remap-stripped':
                            leaf, final_leaf_byte = restore_leaf_addrsig(elf, before, leaf_elf, d)
                            leaf_elf = elf(leaf)
                            a.require(before.data(before.byname[attrs]) == leaf_elf.data(leaf_elf.byname[attrs]) and
                                      a.alloc_sections(before) == a.alloc_sections(leaf_elf) and
                                      a.relocation_projection(before) == a.relocation_projection(leaf_elf), 'remapped leaf projection drift')
                            status = a.input_addrsig(leaf_elf)[1]
                    else:
                        a.require(status == 'linked' and identities(leaf_elf) == expected_identity, 'clear-name lost identity')
                    print(f'{mode} {variant}: leaf attributes exact; leaf addrsig {status}')
                patched = [*objects[:index], split, leaf, *objects[index+1:]]
                a.require(len(patched) == 141, 'split input count')
                if variant == 'remap-stripped':
                    a.require(direct_target(mode, variant, patched) == direct_base, 'direct allocated target drift')
                    a.require(direct_callers(mode, variant, patched) == callers_base, 'direct caller/dependency drift')
                    a.require(direct_selected(mode, variant, patched, selection) == selected_base, 'direct selected baseline drift')
                    direct_target(mode, 'omitted-leaf', [*objects[:index], split, *objects[index+1:]], missing=True)
                command(*shared, *patched, '-o', candidate)
                command(*shared, *alias_args, candidate, '-o', candidate_alias)
                a.verify_aliases(elf(candidate_alias), aliases)
                for stage, left, right in [('unaliased', base, candidate), ('aliased', base_alias, candidate_alias)]:
                    left, right = elf(left), elf(right)
                    a.require(a.target(left)['bytes'] == a.target(right)['bytes'] == ref, 'target bytes')
                    for project in (a.alloc_sections, a.relocation_projection, a.relocation_headers):
                        a.require(project(left) == project(right), 'projection drift: ' + project.__name__)
                    attrs = '.riscv.attributes'
                    a.require(left.data(left.byname[attrs]) == right.data(right.byname[attrs]), 'merged attributes differ')
                    x, y = a.symbol_projection(left), a.symbol_projection(right)
                    if variant == 'clear-marker-name':
                        a.require(not x - y and y - x == Counter({('', '<SPECIAL:fff1>', 0, 0, 0, 0): 1}),
                                  'unexpected unnamed symbol drift: ' + repr(y - x))
                        delta = y - x
                    a.require(not x - y and y - x == delta, 'unexpected symbol drift: ' + repr(y - x))
                    x, y = a.addrsig_observation(left), a.addrsig_observation(right)
                    a.require(x['link_index'] == y['link_index'] == 0 and x['size'] > 0 and y['size'] > 0 and
                              x['sha256'] != y['sha256'], 'unexpected raw aggregate addrsig')
                    stream = right.data(right.byname['.llvm_addrsig'])
                    if variant == 'control':
                        control_streams[stage] = stream
                        change = ''
                    else:
                        prior = control_streams[stage]
                        edits = [(i, a0, a1) for i, (a0, a1) in enumerate(zip(prior, stream)) if a0 != a1]
                        a.require(len(stream) == len(prior) and len(edits) == 1 and edits[0][1:] == (5, final_leaf_byte),
                                  'unexpected raw stream effect of compiler flag')
                        change = f'; control to no-ident raw byte at {edits[0][0]}: 05 to {final_leaf_byte:02x}'
                    print(f'{mode} {variant} {stage}: +{sum(delta.values())} symbol rows; target/alloc/relocs match; '
                          f'addrsig {x["size"]}/{y["size"]} bytes, different, sh_link=0' + change)
    print('OBSERVED_NOT_A_GATE: aggregate addrsig identity unresolved')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--objcopy', type=Path, help='enable the attribute marker controls')
    parser.add_argument('--full', action='store_true', help='co-link compiled dispatcher fragments and diagnostic data')
    args = parser.parse_args()
    baseline = args.baseline.resolve(strict=True)
    objcopy = args.objcopy.resolve(strict=True) if args.objcopy else None
    if args.full:
        if objcopy is None:
            parser.error('--full requires --objcopy')
        def observe(mode, fragments, internal, external, out, ELF):
            run(baseline, objcopy, dispatcher_input=(mode, fragments, internal, external))
        dispatcher.experiment(observe)
    else:
        run(baseline, objcopy)
