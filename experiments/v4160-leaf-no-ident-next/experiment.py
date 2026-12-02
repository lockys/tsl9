#!/usr/bin/env python3
"""Offline leaf-only compiler differential. Generated RISC-V objects are never executed."""
import copy
import hashlib
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin')
FILES = {
    'manifest': ('src/source-build-manifest.json', '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739'),
    'leaf': ('experiments/v4160-new-leaf-turn/leaf.c', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff'),
    'parser': ('src/native/tx_candidate/postpass/elf32.py', '00a231e3bbd881a9961c12fefd15565364cd813250a46a7b20851a6b9f3a2141'),
}
PINS = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6', 'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f'}
NAME = 'tsl9_feature_state_records_provider_105c4'
REFERENCE = '034535007115133515008280'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def snapshot():
    result = {}
    for name, (path, pin) in FILES.items():
        data = (ROOT / path).read_bytes()
        need(sha(data) == pin, name + ' pin')
        result[name] = data
    for name, pin in PINS.items():
        need(sha((TOOLS / name).read_bytes()) == pin, name + ' pin')
    return result


def decode(raw):
    result = []
    pos = 0
    while pos < len(raw):
        n = 0
        for i in range(5):
            need(pos < len(raw), 'truncated addrsig')
            b = raw[pos]; pos += 1
            need(i != 4 or b <= 15, 'addrsig overflow')
            n |= (b & 127) << (7 * i)
            if b < 128:
                break
        else:
            raise ValueError('addrsig overflow')
        result.append(n)
    return result


def inspect(elf):
    need(elf.kind == 1 and len(elf.symbol_tables) == 1, 'unexpected object')
    table_index, symbols = next(iter(elf.symbol_tables.items()))
    def row(s):
        idx = s['index']
        need(idx < len(elf.sections) or idx >= 0xff00, 'bad symbol owner')
        return {'name': s['name'], 'section': elf.sections[idx]['name'] if idx < len(elf.sections) else 'SPECIAL:%04x' % idx,
                'value': s['value'], 'size': s['size'], 'info': s['info'], 'other': s['other']}
    target = [s for s in symbols if s['name'] == NAME]
    need(len(target) == 1, 'target inventory')
    s = target[0]
    mappings = [row(x) for x in symbols if re.fullmatch(r'\$[xd](?:\.\d+)?', x['name'])]
    metadata = {}
    for name in ('.comment', '.riscv.attributes'):
        sections = [x for x in elf.sections if x['name'] == name]
        need(len(sections) <= 1, 'duplicate metadata')
        metadata[name] = None if not sections else {'type': sections[0]['type'], 'flags': sections[0]['flags'], 'bytes': elf.data(sections[0]).hex()}
    sigs = [x for x in elf.sections if x['name'] == '.llvm_addrsig' or x['type'] == 0x6fff4c03]
    need(len(sigs) == 1 and sigs[0]['name'] == '.llvm_addrsig' and sigs[0]['type'] == 0x6fff4c03, 'addrsig inventory')
    sig = sigs[0]
    raw = elf.data(sig)
    need(sig['link'] in (0, table_index), 'addrsig link')
    # Never decode or look up unlinked output entries.
    entries = None
    if sig['link'] == table_index:
        indexes = decode(raw)
        need(all(i < len(symbols) for i in indexes), 'addrsig index')
        entries = [row(symbols[i]) for i in indexes]
    reloc = [{'owner': r['owner'], 'offset': r['offset'], 'type': r['type'], 'addend': r['addend'], 'symbol': row(r['symbol'])} for r in elf.relocations]
    return {'sha256': sha(elf.raw), 'target_bytes': elf.function_bytes(s).hex(), 'target': row(s),
            'mappings': mappings, 'metadata': metadata, 'relocations': reloc,
            'addrsig': {'link': sig['link'], 'symtab_index': table_index, 'raw': raw.hex(), 'entries': entries}}


def checks(control, variant, linked=False):
    def maps(obj, section, kind):
        return [r for r in obj['mappings'] if r['section'] == section and r['name'].startswith(kind)]
    attr_owner = 'SPECIAL:fff1' if linked else '.riscv.attributes'
    c, v = control, variant
    result = {
        'control_comment_mapping': len(maps(c, '.comment', '$d')) == 1 and c['metadata']['.comment'] is not None,
        'variant_no_comment_mapping_or_section': not maps(v, '.comment', '$d') and v['metadata']['.comment'] is None,
        'target_bytes': c['target_bytes'] == v['target_bytes'] == REFERENCE,
        'target_symbol': c['target'] == v['target'] and c['target']['size'] == 12 and c['target']['info'] == 18,
        'target_mapping': len(maps(c, '.leaf', '$x')) == len(maps(v, '.leaf', '$x')) == 1,
        'relocations': c['relocations'] == v['relocations'],
        'attributes_bytes': c['metadata']['.riscv.attributes'] == v['metadata']['.riscv.attributes'] and c['metadata']['.riscv.attributes'] is not None,
        'attributes_mapping': len(maps(c, attr_owner, '$d')) == len(maps(v, attr_owner, '$d')) == 1,
        'remaining_mapping_rows': sorted((r['name'][:2], r['section'], r['value'], r['size'], r['info'], r['other']) for r in c['mappings'] if r['section'] != '.comment') == sorted((r['name'][:2], r['section'], r['value'], r['size'], r['info'], r['other']) for r in v['mappings']),
    }
    identity = (c['addrsig']['entries'] is not None and v['addrsig']['entries'] is not None and c['addrsig']['entries'] == v['addrsig']['entries'] and any(r == c['target'] for r in c['addrsig']['entries']) and any(r == v['target'] for r in v['addrsig']['entries']))
    result['linked_addrsig_identity' if linked else 'input_addrsig_identity'] = identity
    if not linked:
        result['input_addrsig_raw_equal'] = c['addrsig']['raw'] == v['addrsig']['raw']
    return result


def controls(c, v, linked=False):
    result = {}
    for key, change in {
        'target_bytes': lambda x: x.update(target_bytes='00'),
        'target_symbol': lambda x: x['target'].update(size=11),
        'relocations': lambda x: x['relocations'].append({'fake': 1}),
        'attributes_bytes': lambda x: x['metadata'].update({'.riscv.attributes': None}),
        'attributes_mapping': lambda x: x.update(mappings=[r for r in x['mappings'] if r['section'] != ('SPECIAL:fff1' if linked else '.riscv.attributes')]),
        'target_mapping': lambda x: x.update(mappings=[r for r in x['mappings'] if r['section'] != '.leaf']),
        'variant_no_comment_mapping_or_section': lambda x: x['metadata'].update({'.comment': {'bytes': '00'}}),
    }.items():
        mutant = copy.deepcopy(v); change(mutant)
        result[key] = not checks(c, mutant, linked)[key]
    mutant = copy.deepcopy(v)
    next(r for r in mutant['mappings'] if r['section'] == '.leaf')['value'] += 1
    result['remaining_mapping_rows'] = not checks(c, mutant, linked)['remaining_mapping_rows']
    mutant = copy.deepcopy(c); mutant['metadata']['.comment'] = None
    result['control_comment_mapping'] = not checks(mutant, v, linked)['control_comment_mapping']
    if linked:
        resolved_c = copy.deepcopy(c); resolved_v = copy.deepcopy(v)
        resolved_c['addrsig']['entries'] = [copy.deepcopy(resolved_c['target'])]
        resolved_v['addrsig']['entries'] = [copy.deepcopy(resolved_v['target'])]
        matching = checks(resolved_c, resolved_v, True)['linked_addrsig_identity']
        resolved_v['addrsig']['entries'].append({'name': 'different'})
        result['linked_addrsig_identity'] = matching and not checks(resolved_c, resolved_v, True)['linked_addrsig_identity']
    else:
        mutant = copy.deepcopy(v); mutant['addrsig']['entries'] = None
        result['input_addrsig_identity'] = not checks(c, mutant)['input_addrsig_identity']
        mutant = copy.deepcopy(v); mutant['addrsig']['raw'] = c['addrsig']['raw']
        result['raw_difference_detected'] = checks(c, mutant)['input_addrsig_raw_equal'] and not checks(c, v)['input_addrsig_raw_equal']
    return result


def main():
    data = snapshot()
    parser = type(sys)('elf32')
    exec(compile(data['parser'], 'elf32.py', 'exec'), parser.__dict__)
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    need(all(isinstance(profiles[k], list) and all(isinstance(x, str) for x in profiles[k]) for k in ('c', 'cpp')), 'profiles')
    parent = Path(tempfile.gettempdir()).resolve(strict=True)
    need(not (parent == ROOT or parent in ROOT.parents or ROOT in parent.parents or parent == TOOLS or parent in TOOLS.parents or TOOLS in parent.parents), 'unsafe temp')
    report = {'status': 'OBSERVED_NOT_APPROVAL', 'input_sha256': {k: sha(v) for k, v in data.items()}, 'tool_sha256': PINS, 'profiles': profiles, 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='v4160-leaf-no-ident-', dir=parent) as t:
        work = Path(t)
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=t, TMP=t, TMPDIR=t)
        def run(tool, args):
            p = subprocess.run([str(TOOLS / tool), *map(str, args)], cwd=work, env=env, capture_output=True, timeout=120)
            need(p.returncode == 0, 'tool failed: ' + tool)
            return p.stdout.decode('utf8', 'replace').splitlines()[0] if p.stdout else ''
        report['versions'] = {k: run(k, ['--version']) for k in PINS}
        for mode in ('c', 'cpp'):
            case = {'stages': {}}
            for variant in ('control', 'no-ident'):
                directory = work / (mode + '-' + variant); directory.mkdir()
                src = directory / 'leaf.c'; src.write_bytes(data['leaf'])
                obj = directory / 'leaf.o'; out = directory / 'linked.o'
                args = profiles[mode] + (['-fno-ident'] if variant == 'no-ident' else []) + ['-Dleaf=' + NAME, '-nostdinc', '-c', src, '-o', obj]
                run('clang.exe', args)
                run('ld.lld.exe', ['-m', 'elf32lriscv', '-r', '--no-relax', obj, '-o', out])
                need(src.read_bytes() == data['leaf'], 'source changed')
                case['stages'][variant] = {'input': inspect(parser.ELF(obj)), 'linked': inspect(parser.ELF(out))}
            case['checks'] = {}; case['negative_controls'] = {}
            for stage in ('input', 'linked'):
                c = case['stages']['control'][stage]; v = case['stages']['no-ident'][stage]
                case['checks'][stage] = checks(c, v, stage == 'linked')
                case['negative_controls'][stage] = controls(c, v, stage == 'linked')
            report['cases'][mode] = case
        need(snapshot() == data, 'inputs changed')
    report['all_recorded_checks_and_controls'] = all(all(values.values()) for case in report['cases'].values() for group in ('checks', 'negative_controls') for values in case[group].values())
    report['linked_addrsig_identity_resolved'] = all(
        case['stages'][variant]['linked']['addrsig']['entries'] is not None
        for case in report['cases'].values() for variant in ('control', 'no-ident')
    )
    report['complete_success'] = report['all_recorded_checks_and_controls'] and report['linked_addrsig_identity_resolved']
    return report


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--gate', action='store_true', help='exit nonzero unless complete_success is true')
    args = cli.parse_args()
    try:
        result = main()
        print(json.dumps(result, indent=2))
        if args.gate and not result['complete_success']:
            sys.exit(1)
    except Exception as exc:
        print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'error': type(exc).__name__ + ': ' + str(exc)}))
        sys.exit(1)
