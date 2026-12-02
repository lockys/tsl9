#!/usr/bin/env python3
"""Offline, fail-closed KEEP differential; no generated target is executed."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
PRIOR = ROOT / 'experiments/v4160-105c4-addrsig-remap-next/probe.py'
PIN = '2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529'
SCRIPT = 'SECTIONS { .llvm_addrsig : { KEEP(*(.llvm_addrsig)) } }\n'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def valid_link(obj):
    return obj['addrsig']['link'] != 0 and obj['addrsig']['link'] == obj['symtab_index']


def compare(a, b):
    # Exact comparison is intentionally stricter than semantic equivalence; indices may move.
    return {key: a[key] == b[key] for key in ('sections', 'symbols', 'relocations')}


class ProbeError(Exception):
    """Controlled, path-free diagnostic."""


def run_command(args, cwd, env, context):
    try:
        p = subprocess.run([str(x) for x in args], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ProbeError(context + ': tool unavailable or timed out') from exc
    if p.returncode:
        raise ProbeError(context + ': tool returned nonzero')
    return p.stdout.decode('utf-8', 'replace')


def observe_pair(control, keep):
    return {'exact_equal': compare(control, keep),
            'raw_addrsig_equal': control['addrsig']['raw'] == keep['addrsig']['raw'],
            'control_link_valid': valid_link(control), 'keep_link_valid': valid_link(keep),
            'identity_verified': False}


def check_observations(cases):
    expected = {'owner': (204, 224, 112), 'split': (203, 222, 111),
                'leaf': (7, 1, 1), 'split_leaf': (204, 223, 112)}
    for lang in ('c', 'cpp'):
        for name, (symtab, size, count) in expected.items():
            case = cases[lang][name]
            for variant in ('control', 'keep'):
                obj = case[variant]
                sig = obj['addrsig']
                section = obj['sections'][sig['section']]
                if (obj['symtab_index'] != symtab or sig['link'] != 0 or
                    section['type'] != 0x6fff4c03 or len(bytes.fromhex(sig['raw'])) != size or
                    len(sig['entries']) != count):
                    raise ProbeError(lang + ' ' + name + ' ' + variant + ': observation differs')
            if not case['raw_addrsig_equal'] or (name == 'leaf' and case['keep']['addrsig']['raw'] != '05'):
                raise ProbeError(lang + ' ' + name + ': raw observation differs')
            if case['exact_equal'] != {'sections': False, 'symbols': False, 'relocations': name == 'leaf'}:
                raise ProbeError(lang + ' ' + name + ': comparison observation differs')


def main():
    prior = PRIOR.read_bytes()
    if sha(prior) != PIN:
        raise ValueError('prior pin mismatch')
    n = {'__file__': str(PRIOR), '__name__': 'prior'}
    exec(compile(prior, '<pinned prior>', 'exec'), n)
    data = n['snapshot']()
    if data['owner'].count(n['BLOCK']) != 1:
        raise ValueError('owner partition mismatch')
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    clang, ld = n['CLANG'], n['LD']
    tool_hashes = {p.name: sha(p.read_bytes()) for p in (clang, ld)}
    result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False, 'prior_sha256': PIN,
              'inputs_sha256': {k: sha(v) for k, v in data.items()}, 'tools_sha256': tool_hashes,
              'script': SCRIPT, 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='addrsig-keep-') as temp:
        d = Path(temp)
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=temp, TMP=temp, TMPDIR=temp)
        def run(args, context):
            return run_command(args, d, env, context)
        result['versions'] = {p.name: run([p, '--version'], p.name + ' version').splitlines()[0] for p in (clang, ld)}
        script = d / 'keep.ld'
        script.write_text(SCRIPT, encoding='ascii')
        for lang in ('c', 'cpp'):
            folder = d / lang
            folder.mkdir()
            sources = {'owner': data['owner'], 'split': data['owner'].replace(n['BLOCK'], b'', 1), 'leaf': data['leaf']}
            objects = {}
            for name, source in sources.items():
                sub = folder / name
                sub.mkdir()
                src = sub / ('leaf.c' if name == 'leaf' else 'feature_state_records.c')
                src.write_bytes(source)
                out = folder / (name + '.o')
                extra = ['-Dleaf=' + n['NAME'], '-nostdinc'] if name == 'leaf' else []
                run([clang, *profiles[lang], *extra, '-c', src, '-o', out], lang + ' ' + name + ' compile')
                obj = n['inspect'](out.read_bytes())
                if not valid_link(obj):
                    raise ProbeError(lang + ' ' + name + ': input addrsig link invalid')
                n['check_target'](obj, 'original' if name == 'owner' else name,
                                  data['bin'][0x105c4-0x8000:0x105d0-0x8000])
                objects[name] = obj
            cases = {}
            for name, parts in {'owner': ['owner'], 'split': ['split'], 'leaf': ['leaf'], 'split_leaf': ['split', 'leaf']}.items():
                outputs = {}
                for variant in ('control', 'keep'):
                    out = folder / (name + '-' + variant + '.o')
                    args = [ld, '-m', 'elf32lriscv', '-r', '--no-relax']
                    if variant == 'keep':
                        args += ['-T', script]
                    run([*args, '-o', out, *[folder / (p + '.o') for p in parts]], lang + ' ' + name + ' ' + variant + ' link')
                    outputs[variant] = n['inspect'](out.read_bytes())
                cases[name] = {'inputs': [objects[p] for p in parts], **outputs,
                               **observe_pair(outputs['control'], outputs['keep'])}
            result['cases'][lang] = cases
        check_observations(result['cases'])
        result['documented_observations_match'] = True
        if n['snapshot']() != data or sha(PRIOR.read_bytes()) != PIN or any(sha(p.read_bytes()) != tool_hashes[p.name] for p in (clang, ld)):
            raise ValueError('input or tool changed')
    result['observation_complete'] = True
    return result


def cli():
    try:
        result = main()
    except Exception as exc:
        result = {'status': 'INCOMPLETE_FAIL_CLOSED', 'passed': False,
                  'observation_complete': False, 'error_type': type(exc).__name__,
                  'diagnostic': str(exc) if isinstance(exc, ProbeError) else 'unexpected failure; details withheld'}
    print(json.dumps(result, indent=2))
    return 0 if result.get('status') == 'PASS' and result.get('passed') is True else 1


if __name__ == '__main__':
    sys.exit(cli())
