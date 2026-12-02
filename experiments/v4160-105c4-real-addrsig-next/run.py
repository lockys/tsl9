#!/usr/bin/env python3
"""Offline, object-local addrsig integration; never execute generated objects."""
import copy
import hashlib
import types
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

PROBE_PATH = ROOT / 'experiments/v4160-105c4-addrsig-remap-next/probe.py'
ADAPTER_PATH = ROOT / 'experiments/v4160-105c4-addrsig-strict-local/adapter.py'
IMPLEMENTATIONS = (Path(__file__).resolve(), PROBE_PATH, ADAPTER_PATH)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def load(name, path, data, expected):
    if digest(data) != expected or digest(path.read_bytes()) != expected:
        raise ValueError('implementation changed before load: ' + str(path))
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(data, str(path), 'exec'), module.__dict__)
    if digest(path.read_bytes()) != expected:
        raise ValueError('implementation changed during load: ' + str(path))
    return module

def initialize():
    global implementations, probe, adapter
    implementation_bytes = {p: p.read_bytes() for p in IMPLEMENTATIONS}
    implementations = {str(p): digest(data) for p, data in implementation_bytes.items()}
    probe = load('probe', PROBE_PATH, implementation_bytes[PROBE_PATH], implementations[str(PROBE_PATH)])
    adapter = load('adapter', ADAPTER_PATH, implementation_bytes[ADAPTER_PATH], implementations[str(ADAPTER_PATH)])

def need(condition, message):
    if not condition:
        raise ValueError(message)

def rejected(obj, message):
    try:
        adapter.identities(obj)
    except ValueError as exc:
        need(message in str(exc), 'unexpected rejection: ' + str(exc))
        return str(exc)
    raise ValueError('negative control accepted: ' + message)

def negatives(parsed):
    tests = {}
    for label, mutation in (
        ('zero_sig_link', lambda o: o['addrsig'].__setitem__('link', 0)),
        ('zero_section_link', lambda o: o['sections'][o['addrsig']['section']].__setitem__('link', 0)),
        ('wrong_link', lambda o: o['addrsig'].__setitem__('link', 1)),
        ('missing_link', lambda o: o['addrsig'].pop('link')),
    ):
        obj = copy.deepcopy(parsed)
        mutation(obj)
        tests[label] = rejected(obj, 'missing or malformed metadata' if label == 'missing_link' else 'addrsig link')
    obj = copy.deepcopy(parsed)
    entry = obj['addrsig']['entries'][0]
    index = entry['index']
    other = next(i for i in range(len(obj['symbols'])) if i != index)
    obj['symbols'][other] = dict(obj['symbols'][index], index=other)
    tests['ambiguous_referenced_metadata'] = rejected(obj, 'ambiguous symbol metadata')
    return tests

def command(argv, cwd, env):
    argv = [str(x) for x in argv]
    p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=90, shell=False)
    need(p.returncode == 0, 'command failed: ' + repr(argv) + ' stderr: ' + p.stderr.decode('utf-8', 'replace')[:4000])
    return {'argv': argv, 'exit': p.returncode, 'stdout': p.stdout.decode('utf-8', 'replace')[:4000], 'stderr': p.stderr.decode('utf-8', 'replace')[:4000]}

def run():
    before = probe.snapshot()
    need(before['owner'].count(probe.BLOCK) == 1, 'split block count')
    split = before['owner'].replace(probe.BLOCK, b'', 1)
    ref = before['bin'][0x105c4-0x8000:0x105d0-0x8000]
    need(len(before['bin']) == 76800 and ref.hex() == '034535007115133515008280', 'reference')
    profiles = json.loads(before['manifest'])['code_profiles']['queue-consumer-a0-a5']
    need(set(profiles) == {'c', 'cpp'} and all(type(profiles[k]) is list and all(type(x) is str for x in profiles[k]) for k in profiles), 'profiles')
    report = {'status': 'INCOMPLETE_FAIL_CLOSED', 'optimization': sys.flags.optimize, 'python_version': sys.version,
              'pins': {k: probe.sha(v) for k, v in before.items()},
              'implementation_sha256': implementations,
              'tools': {str(k): v for k, v in probe.TOOL_PINS.items()},
              'split_sha256': probe.sha(split), 'reference': ref.hex(), 'cases': {},
              'include_closure': 'unknown and unpinned, including compiler resource headers and tool dependencies'}
    try:
        with tempfile.TemporaryDirectory(prefix='real-addrsig-') as tmp:
            d = Path(tmp)
            report['workspace'] = str(d)
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update(TEMP=tmp, TMP=tmp, TMPDIR=tmp)
            for language in ('c', 'cpp'):
                folder = d / language
                folder.mkdir()
                case = {'commands': {}, 'objects': {}}
                for name, source, count in (('original', before['owner'], 112), ('split', split, 111), ('leaf', before['leaf'], 1)):
                    sub = folder / name
                    sub.mkdir()
                    src = sub / ('leaf.c' if name == 'leaf' else 'feature_state_records.c')
                    src.write_bytes(source)
                    out = folder / (name + '.o')
                    extra = ['-Dleaf=' + probe.NAME, '-nostdinc'] if name == 'leaf' else []
                    case['commands'][name] = command([probe.CLANG, *profiles[language], *extra, '-c', src, '-o', out], d, env)
                    need(src.read_bytes() == source, 'source snapshot changed')
                    obj = probe.inspect(out.read_bytes())
                    probe.check_target(obj, name, ref)
                    identities = adapter.identities(obj)
                    need(obj['addrsig']['link'] == obj['symtab_index'] and len(identities) == count, name + ' expectation')
                    case['objects'][name] = {'sha256': obj['sha256'], 'symtab': obj['symtab_index'], 'addrsig_link': obj['addrsig']['link'], 'identities': len(identities)}
                    if name == 'original':
                        case['negative_controls'] = negatives(obj)
                out = folder / 'combined.o'
                case['commands']['combined'] = command([probe.LD, '-r', '-o', out, folder / 'split.o', folder / 'leaf.o'], d, env)
                obj = probe.inspect(out.read_bytes())
                need(obj['addrsig']['link'] == 0, 'combined did not have expected zero link')
                rejection = rejected(obj, 'addrsig link')
                case['objects']['combined'] = {'sha256': obj['sha256'], 'symtab': obj['symtab_index'], 'addrsig_link': obj['addrsig']['link'], 'entries': len(obj['addrsig']['entries']), 'adapter_rejection': rejection}
                report['cases'][language] = case
    finally:
        need(probe.snapshot() == before, 'input or tool pin changed')
        need(all(probe.sha(Path(p).read_bytes()) == digest for p, digest in implementations.items()), 'implementation changed')
    report['pin_recheck'] = 'passed'
    report['observation_complete'] = True
    return report

if __name__ == '__main__':
    try:
        initialize()
        print(json.dumps(run(), indent=2))
    except Exception as exc:
        print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'error': type(exc).__name__ + ': ' + str(exc)}))
        sys.exit(1)
