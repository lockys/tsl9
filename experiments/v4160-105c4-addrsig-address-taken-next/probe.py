#!/usr/bin/env python3
"""Offline input-object experiment; generated RISC-V files are never executed."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIOR = ROOT / 'experiments/v4160-105c4-addrsig-remap-next/probe.py'
ADAPTER = ROOT / 'experiments/v4160-105c4-addrsig-strict-local/adapter.py'
PRIOR_HASH = '2d2694fe76a4bf82c6e647b776fc47ffce17e4b064ad846bcd9ed5f9314dc529'

def sha(b):
    return hashlib.sha256(b).hexdigest()

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def load(path, expected=None):
    raw = path.read_bytes()
    if expected:
        require(sha(raw) == expected, 'module pin mismatch')
    ns = {'__file__': str(path), '__name__': 'reviewed_module'}
    exec(compile(raw, '<reviewed module>', 'exec'), ns)
    return ns, sha(raw)

def summarize(obj, adapter, name):
    ids = adapter['identities'](obj)
    entries = [dict(index=e['index'], name=e['numeric_symtab_candidate']['name'],
                    section=e['numeric_symtab_candidate']['section']) for e in obj['addrsig']['entries']]
    require(len(ids) == len(entries), 'entry resolution')
    syms = [s for s in obj['symbols'] if s['name'] == name]
    require(len(syms) == 1 and syms[0]['type'] == 2 and 0 < syms[0]['shndx'] < len(obj['sections']), 'provider symbol')
    s = syms[0]; sec = obj['sections'][s['shndx']]
    raw = bytes.fromhex(sec['raw'])
    require(s['value'] + s['size'] <= len(raw), 'provider bounds')
    data = [dict(name=x['name'], size=x['size'], flags=x['flags'], type=x['type'], hex=x['raw'])
            for x in obj['sections'] if x['flags'] & 2 and not x['flags'] & 4 and x['size']]
    relocs = []
    for r in obj['relocations']:
        for e in r['entries']:
            relocs.append(dict(section=obj['sections'][r['target']]['name'], offset=e['offset'],
                               type=e['type'], addend=e.get('addend'), symbol=obj['symbols'][e['symbol_index']]['name']))
    return dict(sha256=obj['sha256'], addrsig_link=obj['addrsig']['link'], symtab=obj['symtab_index'],
                addrsig_hex=obj['addrsig']['raw'], addrsig_entries=entries,
                code=raw[s['value']:s['value']+s['size']].hex(), code_section=sec['name'],
                data_sections=data, relocations=relocs)

def run():
    prior, pin = load(PRIOR, PRIOR_HASH)
    adapter, adapter_hash = load(ADAPTER, 'd5e4c8f8ca5fa7f2055ca6e541b6e79d64828e51d12f5ea75af6228c2f3434d2')
    data = prior['snapshot']()
    require(data['owner'].count(prior['BLOCK']) == 1, 'owner block')
    profiles = json.loads(data['manifest'])['code_profiles']['queue-consumer-a0-a5']
    require(set(profiles) == {'c', 'cpp'}, 'profiles')
    name = prior['NAME']; ref = data['bin'][0x105c4-0x8000:0x105d0-0x8000].hex()
    require(ref == '034535007115133515008280', 'reference bytes')
    pointer = b'\n__attribute__((used)) unsigned (*taken_pointer)(const volatile unsigned char *) = leaf;\n'
    wrong = (b'\n#ifdef __cplusplus\nextern "C"\n#endif\nunsigned other_leaf(const volatile unsigned char *);\n'
             b'__attribute__((used)) unsigned (*taken_pointer)(const volatile unsigned char *) = other_leaf;\n')
    sources = {'original': data['owner'], 'baseline': data['leaf'], 'address_taken': data['leaf'] + pointer,
               'wrong_symbol': data['leaf'] + wrong, 'negative': data['leaf']}
    report = {'status': 'OBSERVATION_ONLY_NOT_FORMAL_EQUIVALENCE', 'reference_hex': ref,
              'inputs_sha256': {k: sha(v) for k,v in data.items()}, 'prior_sha256': pin,
              'adapter_sha256': adapter_hash, 'clang_sha256': prior['TOOL_PINS'][prior['CLANG']],
              'profiles': profiles, 'extra_flags': ['-Dleaf=<provider>', '-nostdinc', '-DNEGATIVE (negative only)'],
              'limitations': ['Compiler hash is not provenance; OS, Python, DLLs and headers are unpinned.',
                              'Formal ordered flags are manifest-pinned; experiment-only flags are not formal build flags.',
                              'Owner transitive headers and compiler resource headers are unpinned.',
                              'ET_REL observations only; no target execution, GC or final layout measured.'], 'cases': {}}
    with tempfile.TemporaryDirectory(prefix='addrsig-address-') as temp:
        d = Path(temp)
        env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
        env.update(TEMP=temp, TMP=temp, TMPDIR=temp)
        for lang in ('c', 'cpp'):
            results = {}
            for label, source in sources.items():
                sub = d / lang / label; sub.mkdir(parents=True)
                src = sub / ('feature_state_records.c' if label == 'original' else 'leaf.c')
                src.write_bytes(source); out = sub / 'input.o'
                extra = [] if label == 'original' else ['-Dleaf='+name, '-nostdinc']
                if label == 'negative': extra += ['-DNEGATIVE']
                p = subprocess.run([str(prior['CLANG']), *profiles[lang], *extra, '-c', str(src), '-o', str(out)],
                                   cwd=d, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
                require(p.returncode == 0, 'compiler failed: '+lang+'/'+label)
                require(src.read_bytes() == source, 'source changed')
                obj = prior['inspect'](out.read_bytes())
                results[label] = summarize(obj, adapter, name)
            for label in results:
                row = results[label]
                row['provider_in_addrsig'] = any(e['name'] == name for e in row['addrsig_entries'])
                row['code_matches_reference'] = row['code'] == ref
            require(results['original']['code_matches_reference'] and results['baseline']['code_matches_reference'], 'reference mismatch')
            require(results['address_taken']['code_matches_reference'] and results['wrong_symbol']['code_matches_reference'], 'positive code mismatch')
            require(not results['negative']['code_matches_reference'], 'negative code unexpectedly matched')
            require(all(results[k]['provider_in_addrsig'] for k in ('baseline', 'address_taken', 'wrong_symbol', 'negative')), 'provider addrsig controls')
            require(any(e['name'] == 'other_leaf' for e in results['wrong_symbol']['addrsig_entries']), 'wrong symbol control')
            for label, target in (('address_taken', name), ('wrong_symbol', 'other_leaf')):
                require(any(r['symbol'] == target and r['section'] == '.sdata' for r in results[label]['relocations']), 'pointer relocation')
            require(not results['baseline']['relocations'], 'baseline relocations')
            for label in ('baseline','address_taken','wrong_symbol','negative'):
                row = results[label]
                original_data = {x['name'] for x in results['original']['data_sections']}
                row['data_sections_new_vs_original'] = [x for x in row['data_sections'] if x['name'] not in original_data]
            report['cases'][lang] = results
    require(prior['snapshot']() == data and sha(PRIOR.read_bytes()) == pin and sha(ADAPTER.read_bytes()) == adapter_hash, 'inputs changed')
    report['observation_complete'] = True
    return report

if __name__ == '__main__':
    try:
        print(json.dumps(run(), indent=2))
    except Exception as exc:
        # Never include exception text: tool and filesystem errors may contain private paths.
        print(json.dumps({'status': 'INCOMPLETE_FAIL_CLOSED', 'observation_complete': False, 'error_type': type(exc).__name__}))
        sys.exit(1)
