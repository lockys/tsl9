#!/usr/bin/env python3
"""Offline fresh 105c4 original/split/leaf object survey; never firmware approval.

The compiler, its environment/includes and this script are trusted locally.
Object comparisons are limited to the fields described in the JSON report.
"""
import hashlib
import json
from collections import Counter
import os
import re
import subprocess
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / 'experiments/v4160-105c4-addrsig-remap-next/probe.py'
HELPER_SHA = '2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529'
NAME = 'tsl9_feature_state_records_provider_105c4'


def load_helper():
    raw = HELPER.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HELPER_SHA:
        raise ValueError('helper pin mismatch')
    module = types.ModuleType('pinned_105c4_parser')
    module.__file__ = str(HELPER)
    exec(compile(raw, str(HELPER), 'exec'), module.__dict__)
    return module


def semantic_sections(obj):
    ignored = {0, 2, 3, 4, 9, 0x6fff4c03}  # null, metadata tables, relocations, addrsig
    target = '.text.' + NAME
    sections = {}
    for s in obj['sections']:
        if s['type'] in ignored or s['name'] == target:
            continue
        name = s['name']
        if name in sections:
            raise ValueError('duplicate section name: ' + name)
        sections[name] = {k: s[k] for k in ('type', 'flags', 'address', 'size', 'align', 'entsize', 'raw')}
    return sections


def checked_section_header_inventory(obj):
    """Narrow observed-profile check; unknown section forms are not interpreted."""
    names = semantic_sections(obj)
    allowed = {(1, 0), (1, 6), (1, 48), (0x70000003, 0)}
    result = {}
    for s in obj['sections']:
        if s['name'] not in names:
            continue
        if (s['type'], s['flags']) not in allowed:
            raise ValueError('unsupported selected section type or flags: ' + s['name'])
        if s['link'] != 0 or s['info'] != 0:
            raise ValueError('nonzero selected section link or info: ' + s['name'])
        result[s['name']] = (s['type'], s['flags'], s['link'], s['info'])
    return result


def relocation_header_inventory(obj):
    """Compare the observed RELA profile using unique resolved target names."""
    result = {}
    sections = obj['sections']
    name_counts = Counter(section['name'] for section in sections)
    for relocation in obj['relocations']:
        header = sections[relocation['section']]
        target = sections[relocation['target']]
        if name_counts[target['name']] != 1:
            raise ValueError('ambiguous relocation target name')
        if (header['type'], header['flags'], header['align'], header['entsize']) != (4, 64, 4, 12):
            raise ValueError('unsupported relocation header profile')
        if header['link'] != obj['symtab_index']:
            raise ValueError('relocation does not link to symtab')
        if header['name'] != '.rela' + target['name']:
            raise ValueError('relocation target name mismatch')
        if header['name'] in result:
            raise ValueError('duplicate relocation section name')
        result[header['name']] = (header['type'], header['flags'], header['address'],
                                  header['size'], header['align'], header['entsize'],
                                  target['name'])
    return result


def relocation_rows(obj):
    rows = []
    for section in obj['relocations']:
        target = obj['sections'][section['target']]['name']
        for e in section['entries']:
            symbol = obj['symbols'][e['symbol_index']]
            # Symbol table indices can change after removing a definition.
            identity = (symbol['name'], symbol['section'], symbol['value'], symbol['size'], symbol['bind'], symbol['type'], symbol['other'])
            if symbol['name'] == NAME:
                identity = (NAME,)
            rows.append((target, e['offset'], e['type'], e.get('addend'), identity))
    return rows


def non_target_symbols(obj, normalize_mapping=False):
    """Compare resolved fields; optionally ignore numeric local mapping suffixes."""
    target = '.text.' + NAME
    rows = []
    for s in obj['symbols']:
        if s['name'] == NAME or s['section'] == target:
            continue
        name = s['name']
        if normalize_mapping and s['bind'] == 0 and s['type'] == 0:
            match = re.fullmatch(r'(\$[xd])\.([0-9]+)', name)
            if match:
                name = match.group(1) + '.<ordinal>'
        rows.append((name, s['section'], s['value'], s['size'], s['bind'], s['type'], s['other']))
    return Counter(rows)


def unexpected_target_section_symbols(obj):
    """Inventory symbols lost with the target section, except target and local mappings."""
    section = '.text.' + NAME
    result = []
    for s in obj['symbols']:
        if s['section'] != section or s['name'] == NAME:
            continue
        is_mapping = (s['bind'] == 0 and s['type'] == 0 and
                      re.fullmatch(r'\$[xd]\.[0-9]+', s['name']) is not None)
        if not is_mapping:
            result.append((s['name'], s['value'], s['size'], s['bind'], s['type'], s['other']))
    return result


def sig_names(obj):
    if obj['addrsig']['link'] != obj['symtab_index']:
        raise ValueError('input addrsig not linked to symtab')
    return [x['numeric_symtab_candidate']['name'] for x in obj['addrsig']['entries']]


def sig_identities(obj):
    """Resolve linked addrsig symbols; keep metadata to distinguish same names."""
    if obj['addrsig']['link'] != obj['symtab_index']:
        raise ValueError('input addrsig not linked to symtab')
    rows = []
    for entry in obj['addrsig']['entries']:
        s = entry['numeric_symtab_candidate']
        if s['name'] == NAME:
            rows.append((NAME,))  # target's definition/undefined transition checked separately
        else:
            rows.append((s['name'], s['section'], s['value'], s['size'], s['bind'], s['type'], s['other']))
    return rows


def run():
    h = load_helper()
    data = h.snapshot()
    if data['owner'].count(h.BLOCK) != 1:
        raise ValueError('owner split is not unique')
    reference = data['bin'][0x105c4-0x8000:0x105d0-0x8000]
    if len(data['bin']) != 76800 or reference.hex() != '034535007115133515008280':
        raise ValueError('reference window mismatch')
    source = {'original': data['owner'], 'split': data['owner'].replace(h.BLOCK, b'', 1), 'leaf': data['leaf']}
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'input_sha256': {k:h.sha(v) for k,v in data.items()},
              'helper_sha256': HELPER_SHA, 'cases': {}, 'limitations': ['no final aggregate or image', 'partial section/symbol metadata', 'runtime ABI not verified', 'include closure and concurrent changes not secured']}
    with tempfile.TemporaryDirectory(prefix='tsl9-105c4-actual-') as td:
        d = Path(td)
        for language in ('c', 'cpp'):
            parsed = {}; hashes = {}; commands = {}
            for name, content in source.items():
                folder = d / language / name; folder.mkdir(parents=True)
                src = folder / ('leaf.c' if name == 'leaf' else 'feature_state_records.c')
                out = folder / 'unit.o'; src.write_bytes(content)
                flags = ['-Dleaf=' + NAME, '-nostdinc'] if name == 'leaf' else []
                args = [str(h.CLANG), *profiles[language], *flags, '-c', str(src), '-o', str(out)]
                p = subprocess.run(args, capture_output=True, text=True, timeout=90)
                if p.returncode != 0:
                    raise ValueError(name + '/' + language + ' compile failed: ' + p.stderr)
                obj = out.read_bytes(); parsed[name] = h.inspect(obj); hashes[name] = h.sha(obj)
                commands[name] = args
                h.check_target(parsed[name], name, reference)
            a, b = parsed['original'], parsed['split']
            s1, s2 = semantic_sections(a), semantic_sections(b)
            r1, r2 = relocation_rows(a), relocation_rows(b)
            incoming = [r for r in r1 if r[4] == (NAME,)]
            report['cases'][language] = {'object_sha256': hashes, 'commands': commands,
                'non_target_sections_equal': s1 == s2, 'section_differences': sorted(set(s1) ^ set(s2) | {k for k in s1.keys() & s2.keys() if s1[k] != s2[k]}),
                'checked_section_headers_equal': checked_section_header_inventory(a) == checked_section_header_inventory(b),
                'checked_section_header_count': len(checked_section_header_inventory(a)),
                'relocations_equal_normalizing_target_definition': r1 == r2,
                'relocation_header_inventory_equal': relocation_header_inventory(a) == relocation_header_inventory(b),
                'relocation_header_count': len(relocation_header_inventory(a)),
                'non_target_symbol_multisets_equal': non_target_symbols(a) == non_target_symbols(b),
                'non_target_symbol_raw_difference_count': sum((non_target_symbols(a) - non_target_symbols(b)).values()),
                'non_target_symbols_equal_normalizing_local_mapping_ordinals': non_target_symbols(a, True) == non_target_symbols(b, True),
                'unexpected_original_target_section_symbols': unexpected_target_section_symbols(a),
                'unexpected_split_target_section_symbols': unexpected_target_section_symbols(b),
                'incoming_target_relocations': incoming, 'original_addrsig_names': sig_names(a),
                'split_addrsig_names': sig_names(b), 'leaf_addrsig_names': sig_names(parsed['leaf']),
                'addrsig_non_target_identities_equal': [x for x in sig_identities(a) if x != (NAME,)] == sig_identities(b),
                'addrsig_original_target_count': sig_identities(a).count((NAME,)),
                'addrsig_leaf_identities': sig_identities(parsed['leaf'])}
        if h.snapshot() != data:
            raise ValueError('input changed during experiment')
    return report


def main():
    try:
        result = run()
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
