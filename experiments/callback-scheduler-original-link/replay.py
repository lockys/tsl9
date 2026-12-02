#!/usr/bin/env python3
"""Replay the existing aggregate input list with two freshly compiled objects, offline."""
import argparse
import copy
import hashlib
from collections import Counter
import json
import re
import struct
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
if not __debug__:
    sys.exit('Do not use python -O')
p = argparse.ArgumentParser()
p.add_argument('--base', type=Path, required=True, help='Output of build-compact-source-layout.py')
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--spans-baseline', type=Path, help='Optional build-source-spans output directory')
p.add_argument('--baseline-sha256-c', required=True)
p.add_argument('--baseline-sha256-cpp', required=True)
a = p.parse_args()
base = a.base.resolve() / 'source'
tools = {n: a.tool_dir / (n + '.exe' if (a.tool_dir / (n + '.exe')).is_file() else n)
         for n in ('clang', 'ld.lld')}
for path in tools.values():
    if not path.is_file():
        sys.exit('Missing tool: ' + str(path))
support = runpy.run_path(str(ROOT / 'scripts/source-build-support.py'))
manifest = support['metadata']()
ELF = runpy.run_path(str(support['PARSER']))['ELF']
span_tools = runpy.run_path(str(ROOT / 'experiments/callback-scheduler-original-link/selected_spans.py'))
proof = runpy.run_path(str(ROOT / 'experiments/callback-scheduler-original-link/check.py'))
names = proof['NAMES']
map_path = ROOT / 'src/compact-layout.json'
if hashlib.sha256(map_path.read_bytes()).hexdigest() != 'af2aec2d6b88b40c72c4f7ddc1c696630ac65f25462d3173c18d53d140896b4b':
    raise ValueError('Pinned compact mapping changed')
compact = json.loads(map_path.read_text(encoding='utf-8'))
if compact['schema'] != 'tsl9-selected-source-layout-compact-v1':
    raise ValueError('Unknown compact mapping')
aliases = compact['candidate_aliases']
if len(aliases) != 72:
    raise ValueError('Unexpected alias count')
targets = {'callback-table', 'scheduler'}
units = [u for u in manifest['native_units'] if u['name'] in targets]
assert {u['name'] for u in units} == targets and len(units) == 2
replay = copy.deepcopy(manifest)
replay['native_units'] = [u for u in replay['native_units'] if u['name'] not in targets]
assert len(replay['native_units']) == len(manifest['native_units']) - 2

def run(args, success=True):
    result = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if success and result.returncode:
        raise ValueError(result.stdout + result.stderr)
    return result

def check_baseline(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError('Baseline aggregate hash mismatch: ' + str(path))
    return actual

def definitions(elf):
    return {s['name']: s for s in elf.symbols if s['name'] and 0 < s['index'] < len(elf.sections) and s['info'] >> 4 in (1, 2)}

def validate(elf):
    found = definitions(elf)
    for name in names:
        if name not in found or elf.sections[found[name]['index']]['name'] != '.text.' + name:
            raise ValueError('Missing or incorrectly owned symbol: ' + name)

def relocation_table(elf, sections):
    rows = []
    for r in elf.relocations:
        if r['owner'] not in sections:
            continue
        s = r['symbol']
        # Section symbols have no name; identify them by their actual section.
        symbol = s['name']
        if not symbol and s['info'] & 15 == 3:
            symbol = 'SECTION:' + elf.sections[s['index']]['name']
        rows.append((r['owner'], r['offset'], r['type'], symbol, r['addend']))
    return Counter(rows)


def compare_relocations(actual, original, sections):
    got, expected = relocation_table(actual, sections), relocation_table(original, sections)
    if got != expected:
        raise ValueError('Relocation mismatch: extra=%s missing=%s' % (got - expected, expected - got))
    return got


def cross_bindings(inputs, result, owned):
    # Check actual references from other input objects, not a fabricated call.
    count = 0
    result_defs = definitions(result)
    output_refs = Counter((r['symbol']['name'], r['type'], r['addend']) for r in result.relocations)
    input_refs = Counter()
    for label, path in inputs:
        elf = ELF(path)
        for r in elf.relocations:
            s = r['symbol']; name = s['name']
            if name not in owned or label == owned[name]:
                continue
            if s['index'] != 0 or s['info'] >> 4 not in (1, 2):
                raise ValueError('Cross-object reference not undefined global/weak: ' + name)
            bound = result_defs.get(name)
            if not bound or result.sections[bound['index']]['name'] != '.text.' + name:
                raise ValueError('Cross-object binding mismatch: ' + name)
            input_refs[(name, r['type'], r['addend'])] += 1
            count += 1
    if input_refs - output_refs:
        raise ValueError('Cross-object relocations missing from output: %s' % (input_refs - output_refs))
    return count

with tempfile.TemporaryDirectory(prefix='aggregate-replay-') as tmp:
    d = Path(tmp)
    (d / 'replay-manifest.json').write_text(json.dumps(replay, indent=2), encoding='utf-8')
    resource = Path(run([tools['clang'], '-print-resource-dir']).stdout.strip()).resolve()
    for mode in ('c', 'cpp'):
        fresh = {}
        for u in units:
            folder = d / mode / u['name']; folder.mkdir(parents=True)
            run(support['command']({'clang': tools['clang']}, u, mode, 'curated', folder))
            support['dependencies'](folder, 'curated', resource)
            fresh[u['name']] = folder / 'unit.o'
        # Preserve the original manifest order and original localized helper and TX handling.
        objects = []
        for u in replay['native_units'] + replay['native_data_units'] + [replay['window'], replay['opaque']]:
            if u['name'] == 'transport-frame':
                continue
            folder = base / mode / u['name']
            path = folder / ('localized.o' if u['name'] in ('adc', 'resident-memory') else 'unit.o')
            if not path.is_file():
                raise ValueError('Missing original aggregate input: ' + str(path))
            objects.append(path)
        tx = base / ('NOT-FLASHABLE-tx-composite-' + mode + '.o')
        if not tx.is_file():
            raise ValueError('Missing original TX composite: ' + str(tx))
        objects.append(tx)
        assert len(objects) == 138
        # Establish that no remaining object supplies any of the selected definitions.
        owned = {}
        for label, path in fresh.items():
            for name in set(names) & definitions(ELF(path)).keys():
                assert name not in owned
                owned[name] = label
        assert set(owned) == set(names) and set(owned.values()) == targets
        for path in objects:
            assert not (set(names) & definitions(ELF(path)).keys()), str(path)
        cmd = [tools['ld.lld'], '-m', 'elf32lriscv', '-r', '--no-relax',
               '--defsym=tsl9_filter_external_8a56=__tsl9v4160_call_8a56']
        output = d / (mode + '.o')
        run([*cmd, *objects, *fresh.values(), '-o', output])
        result = ELF(output); validate(result)
        baseline = base / ('NOT-FLASHABLE-unplaced-' + mode + '.o')
        expected_hash = getattr(a, 'baseline_sha256_' + mode)
        check_baseline(baseline, expected_hash)
        original = ELF(baseline)
        validate(original)
        for name in names:
            section = '.text.' + name
            assert result.data(result.byname[section]) == original.data(original.byname[section]), section
            x, y = definitions(result)[name], definitions(original)[name]
            assert (x['value'], x['size']) == (y['value'], y['size']), name
        sections = {'.text.' + name for name in names}
        relocs = compare_relocations(result, original, sections)
        bindings = cross_bindings([(str(path), path) for path in objects] + list(fresh.items()), result, owned)
        # Run the verifier's actual alias postpass on both pinned input and replay.
        postcmd = [tools['ld.lld'], '-r', '--no-relax',
                   *['--defsym=' + k + '=' + v for k, v in aliases.items()]]
        post = d / (mode + '-post.o')
        baseline_post = d / (mode + '-baseline-post.o')
        check_baseline(baseline, expected_hash)
        run([*postcmd, baseline, '-o', baseline_post])
        run([*postcmd, output, '-o', post])
        check_baseline(baseline, expected_hash)
        actual_post, original_post = ELF(post), ELF(baseline_post)
        validate(actual_post); validate(original_post)
        for name in names:
            section = '.text.' + name
            if actual_post.data(actual_post.byname[section]) != original_post.data(original_post.byname[section]):
                raise ValueError('Postpass section mismatch: ' + section)
            x, y = definitions(actual_post)[name], definitions(original_post)[name]
            if (x['value'], x['size']) != (y['value'], y['size']):
                raise ValueError('Postpass symbol mismatch: ' + name)
        post_relocs = compare_relocations(actual_post, original_post, sections)
        for elf in (actual_post, original_post):
            syms = {s['name']: s for s in elf.symbols if s['name']}
            for alias, target in aliases.items():
                x, y = syms[alias], syms[target]
                if x['index'] in (0, 0xfff1) or (x['index'], x['value']) != (y['index'], y['value']):
                    raise ValueError('Postpass alias mismatch: ' + alias)
        unresolved = lambda elf: {s['name'] for s in elf.symbols if s['name'] and s['index'] == 0 and s['info'] >> 4 in (1, 2)}
        if unresolved(actual_post) != unresolved(original_post):
            raise ValueError('Postpass unresolved inventory mismatch')
        print(mode, 'postpass: 48 sections,', sum(post_relocs.values()), 'relocations and 72 aliases matched')
        # Reuse the compact generator's exact script and baseline ELF, not a
        # separately reconstructed layout. All links and mutations stay temporary.
        layout = a.base / ('diagnostic-' + mode + '.ld')
        text = layout.read_text(encoding='utf-8')
        placements = {name: (outname, int(addr, 16)) for outname, addr, name in
                      re.findall(r'\s*(\.output_\d+) (0x[0-9a-f]+) : SUBALIGN\(1\) \{ KEEP\(\*\(([^)]+)\)\) \}', text)}
        if not sections <= placements.keys():
            raise ValueError('Missing selected section in generated layout')
        witnesses = {'tsl9_boot_resident_40000': 0x40000, 'tsl9_incoming_external_14056': 0x14056,
                     'tsl9_input_state_decoders_static_data_1ab48': 0x1ab48,
                     'tsl9_record_field_transitions_static_data_1a078': 0x1a078,
                     'tsl9_registered_callbacks_static_data_1a638': 0x1a638,
                     'tsl9_settings_default_data_1a69c': 0x1a69c, '__tsl9v4160_data_2000b18c': 0x2000b18c}
        final_cmd = [tools['ld.lld'], '--no-undefined', '--no-relax', '-T', layout,
                     *['--defsym=' + k + '=' + hex(v) for k, v in witnesses.items()]]
        final_path = d / (mode + '-layout.elf')
        run([*final_cmd, post, '-o', final_path])
        baseline_layout = ELF(a.base / ('NOT-FLASHABLE-compact-source-layout-' + mode + '.elf'))
        final = ELF(final_path)
        def layout_gate(actual, original, source):
            actual_defs, baseline_defs = definitions(actual), definitions(original)
            def allocated(elf):
                rows = [s for s in elf.sections if s['flags'] & 2]
                inventory = {s['name']: s for s in rows}
                if len(inventory) != len(rows):
                    raise ValueError('Duplicate allocated section name')
                return inventory
            got, expected = allocated(actual), allocated(original)
            if got.keys() != expected.keys():
                raise ValueError('Allocated section inventory mismatch: extra=%s missing=%s' %
                                 (sorted(got.keys() - expected.keys()), sorted(expected.keys() - got.keys())))
            for outname in got:
                x, y = got[outname], expected[outname]
                if (x['address'], x['size'], x['type'], x['flags'], None if x['type'] == 8 else actual.data(x)) != (y['address'], y['size'], y['type'], y['flags'], None if y['type'] == 8 else original.data(y)):
                    raise ValueError('Allocated section mismatch: ' + outname)
            for section, (outname, address) in placements.items():
                if outname not in got or outname not in expected or section not in source.byname:
                    raise ValueError('Missing layout section: ' + section)
                x, y = got[outname], expected[outname]
                def contents(elf, s):
                    return None if s['type'] == 8 else elf.data(s)
                if (x['address'], x['size'], x['type'], x['flags'], contents(actual, x)) != (address, y['size'], y['type'], y['flags'], contents(original, y)) or y['address'] != address:
                    raise ValueError('Layout section mismatch: ' + section)
            def symbols(elf, inventory):
                return Counter((s['name'], elf.sections[s['index']]['name'], s['value'], s['size'], s['info'], s['other'])
                               for s in elf.symbols if s['name'] and 0 < s['index'] < len(elf.sections)
                               and elf.sections[s['index']]['name'] in inventory and s['info'] >> 4 in (1, 2))
            if symbols(actual, got) != symbols(original, expected):
                raise ValueError('Layout allocated symbol mismatch')
            refs = {r['symbol']['name'] for r in source.relocations if r['owner'] in sections and r['symbol']['name']}
            for name in refs:
                if name not in actual_defs or name not in baseline_defs or actual_defs[name]['value'] != baseline_defs[name]['value']:
                    raise ValueError('Missing or changed resolved relocation symbol: ' + name)
            return len(refs)
        resolved = layout_gate(final, baseline_layout, actual_post)
        # The generated linker script is the explicit input-to-output manifest;
        # collect only those sections, using source sizes rather than all alloc sections.
        collect, compare = span_tools['collect'], span_tools['compare']
        selected = collect(final, actual_post, placements)
        baseline_selected = collect(baseline_layout, original_post, placements)
        artifact = None
        if a.spans_baseline is not None:
            artifact = (a.spans_baseline / ('NOT-FLASHABLE-selected-spans-' + mode + '.bin')).read_bytes()
        compare(selected, baseline_selected, compact['selected_linked_sha256'], artifact)
        missing = dict(placements)
        missing.pop(next(iter(missing)))
        try:
            collect(final, actual_post, missing)
        except ValueError:
            pass
        else:
            raise ValueError('Missing mapping passed selected coverage gate')
        changed = bytearray(selected); changed[0] ^= 1
        try:
            compare(bytes(changed), baseline_selected, compact['selected_linked_sha256'], artifact)
        except ValueError:
            pass
        else:
            raise ValueError('Selected byte mutation passed span gate')
        print(mode, 'selected spans: 73672 bytes matched baseline ELF' +
              (' and build-source-spans artifact' if artifact is not None else '') +
              '; nonflashable, not a full image')
        # Negative controls exercise the same gate with real ELF mutations.
        objcopy = a.tool_dir / ('llvm-objcopy.exe' if (a.tool_dir / 'llvm-objcopy.exe').is_file() else 'llvm-objcopy')
        for kind, args in [('section', ['--remove-section=.output_' + placements['.text.' + names[0]][0].split('_')[-1]]),
                           ('symbol', ['--strip-symbol=' + names[0]])]:
            bad = d / (mode + '-missing-' + kind + '.elf')
            run([objcopy, *args, final_path, bad])
            try:
                layout_gate(ELF(bad), baseline_layout, actual_post)
            except ValueError:
                pass
            else:
                raise ValueError('Missing ' + kind + ' passed layout gate')
        # Mutate a selected non-window section's actual bytes, and add an allocated
        # orphan, to exercise comparison beyond the 48 freshly compiled sections.
        other = next(out for sec, (out, _) in placements.items()
                     if sec not in sections and final.byname[out]['type'] != 8 and final.byname[out]['size'])
        raw = bytearray(final.raw); raw[final.byname[other]['offset']] ^= 1
        bad = d / (mode + '-changed-byte.elf'); bad.write_bytes(raw)
        extra_data = d / (mode + '-extra.bin'); extra_data.write_bytes(b'X')
        extra = d / (mode + '-extra.elf')
        run([objcopy, '--add-section=.extra=' + str(extra_data),
             '--set-section-flags=.extra=alloc,readonly', final_path, extra])
        for kind, path in [('byte', bad), ('extra section', extra)]:
            try:
                layout_gate(ELF(path), baseline_layout, actual_post)
            except ValueError:
                pass
            else:
                raise ValueError(kind + ' mutation passed layout gate')
        print(mode, 'diagnostic layout:', len(placements), 'selected sections and allocated global/weak symbols matched;', resolved,
              'relocation symbol values matched; missing, extra and byte mutations rejected')
        # Alter one real RELA addend in a temporary fresh input; link and require
        # the same semantic gate to reject it, even though section bytes are unchanged.
        mutated = None
        for label, path in fresh.items():
            elf = ELF(path)
            for sec in elf.sections:
                if sec['type'] == 4 and sec['size'] and elf.sections[sec['info']]['name'] in sections:
                    raw = bytearray(elf.raw)
                    off = sec['offset'] + 8
                    addend = struct.unpack_from('<i', raw, off)[0]
                    struct.pack_into('<i', raw, off, addend + 1 if addend < 0x7fffffff else addend - 1)
                    mutated = d / (mode + '-mutated.o'); mutated.write_bytes(raw)
                    mutation_label = label
                    break
            if mutated:
                break
        if mutated is None:
            raise ValueError('No selected relocation available for mutation')
        bad_output = d / (mode + '-mutated-linked.o')
        run([*cmd, *objects, *(mutated if k == mutation_label else v for k, v in fresh.items()), '-o', bad_output])
        try:
            compare_relocations(ELF(bad_output), original, sections)
        except ValueError as error:
            if not str(error).startswith('Relocation mismatch:'):
                raise
        else:
            raise ValueError('Relocation mutation passed semantic gate')
        for missing in targets:
            bad = d / ('missing-' + mode + '.o')
            run([*cmd, *objects, *(v for k, v in fresh.items() if k != missing), '-o', bad])
            try:
                validate(ELF(bad))
            except ValueError as error:
                assert any(n in str(error) for n, owner in owned.items() if owner == missing), str(error)
            else:
                raise ValueError('Missing object passed ownership gate: ' + missing)
        # A private byte mutation must be rejected by the same hash gate.
        mutated_baseline = d / (mode + '-baseline-mutated.o')
        baseline_bytes = bytearray(baseline.read_bytes())
        baseline_bytes[-1] ^= 1
        mutated_baseline.write_bytes(baseline_bytes)
        try:
            check_baseline(mutated_baseline, expected_hash)
        except ValueError as error:
            if not str(error).startswith('Baseline aggregate hash mismatch:'):
                raise
        else:
            raise ValueError('Baseline mutation passed hash gate')
        check_baseline(baseline, expected_hash)
        print(mode, 'baseline SHA-256 unchanged:', expected_hash, '; baseline mutation rejected')
        duplicate = run([*cmd, *objects, *fresh.values(), fresh['callback-table'], '-o', d / 'duplicate.o'], False)
        assert duplicate.returncode and 'duplicate symbol' in (duplicate.stdout + duplicate.stderr)
        print(mode, '48 sections matched;', sum(relocs.values()), 'semantic relocations matched;', bindings,
              'cross-object references bound; relocation mutation, missing and duplicate rejected')
print('Partial links only; missing-object rejection is an ownership gate, not ld -r failure.')
