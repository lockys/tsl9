#!/usr/bin/env python3
"""Compare only the six pinned input ET_REL objects; no link or target execution."""
import json
from collections import Counter
from pathlib import Path
import sys
from elf import inspect, need, sha

HERE = Path(__file__).resolve().parent
SNAP = HERE.parent / 'v4160-105c4-owner-delta-diagnostic-next' / 'run-xguskl1b'
RECEIPT = '7b062f3e0f8aa074e735cc0223f7e79a6e3c9743009402a769fc635070874406'
PINS = {'original':'a58879219bfd653f73d11e11ddf24feab5ab14929ddc7b83a86534a9069fe62a',
        'split':'811fb1f953d6ae54b7d1bc2e589cd1f53988b9031eed1494f71a8ccfa32d7fd5',
        'leaf':'a416f37f9354af5203afd761d182efc503387710f440d00f5d1cd546eb36c0ea'}
NAME = 'tsl9_feature_state_records_provider_105c4'
REF = '034535007115133515008280'

MAX_INPUT = 1024 * 1024  # Receipt and each object, before hashing or parsing.

def load(path, expected):
    with path.open('rb') as stream:
        data = stream.read(MAX_INPUT + 1)
    need(len(data) <= MAX_INPUT, 'input too large')
    need(sha(data) == expected, 'hash mismatch')
    return data

def decode(data):
    obj = inspect(data)
    sig = obj['addrsig']
    need(sig['link'] != 0 and sig['link'] == obj['symtab_index'], 'unlinked addrsig')
    return obj

def identity(s):
    # Exact observable identity, not a claim that equal identities are the same entity.
    return tuple(s[k] for k in ('name','value','size','bind','type','other','section'))

def entries(obj):
    return [identity(e['numeric_symtab_candidate']) for e in obj['addrsig']['entries']]

def provider(obj, kind):
    matches = [s for s in obj['symbols'] if s['name'] == NAME]
    need(len(matches) == 1, 'ambiguous provider')
    s = matches[0]
    if kind == 'split':
        need((s['value'],s['size'],s['bind'],s['type'],s['other'],s['shndx']) == (0,0,1,0,0,0), 'split provider')
    else:
        need((s['value'],s['size'],s['bind'],s['type'],s['other']) == (0,12,1,2,0), 'provider metadata')
        need(0 < s['shndx'] < len(obj['sections']), 'provider section')
        section = obj['sections'][s['shndx']]
        need((section['type'], section['flags'], section['raw']) == (1,6,REF), 'provider bytes')
        need(not any(r['target'] == s['shndx'] and r['entries'] for r in obj['relocations']), 'provider relocation')
    return s

def compare(left, right):
    a, b = Counter(left), Counter(right)
    def residual(c):
        return [{'identity':list(k), 'count':v} for k,v in sorted(c.items())]
    return {'original_only':residual(a-b), 'split_leaf_only':residual(b-a),
            'ordered_equal':left == right, 'multiset_equal':a == b}

def run():
    receipt = json.loads(load(SNAP/'result.json', RECEIPT))
    cases = {}
    for mode in ('c','cpp'):
        objects = {}
        for kind in ('original','split','leaf'):
            need(receipt['modes'][mode][kind]['sha256'] == PINS[kind], 'receipt pin mismatch')
            data = load(SNAP/(mode+'-'+kind+'.o'), PINS[kind])
            objects[kind] = decode(data)
        syms = {k:provider(v,k) for k,v in objects.items()}
        seq = {k:entries(v) for k,v in objects.items()}
        need(sum(x[0] == NAME for x in seq['original']) == 1, 'provider signature ambiguity')
        need(not any(x[0] == NAME for k in ('split','leaf') for x in seq[k]), 'unexpected provider signature')
        cases[mode] = {'objects': {k: {'sha256':PINS[k], 'addrsig':v['addrsig'], 'provider':syms[k]} for k,v in objects.items()},
                       'provider_move': {'original':syms['original'], 'split_undefined':syms['split'], 'leaf':syms['leaf']},
                       'provider_signature': 'original present; split and leaf absent',
                       'exact_comparison':compare(seq['original'],seq['split']+seq['leaf'])}
    return {'snapshot':'run-xguskl1b','receipt_sha256':RECEIPT,'cases':cases,
            'c_cpp_inputs_identical':True,'scope':'Input identities only; no ABI, link, or full BIN equivalence.'}

def main():
    try:
        print(json.dumps(run(), indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError, UnicodeError) as exc:
        print(json.dumps({'status':'incomplete','error':type(exc).__name__}))
        return 1

if __name__ == '__main__':
    sys.exit(main())
