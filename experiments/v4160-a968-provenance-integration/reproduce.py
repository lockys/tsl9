#!/usr/bin/env python3
"""Demonstrate the unsatisfied split-object provenance guard; no target execution."""
from pathlib import Path
import hashlib, json, runpy, subprocess, sys
from collections import Counter

here = Path(__file__).resolve().parent
tree = here / 'tree'
if len(sys.argv) != 2 or Path(sys.argv[1]).name != sys.argv[1]:
    raise SystemExit('usage: reproduce.py NEW_OUTPUT_DIRECTORY_NAME')
out = here / sys.argv[1]
out.mkdir(exist_ok=False)
module = runpy.run_path(str(tree / 'scripts/verify-curated-source.py'))
manifest = module['metadata']()
unit = next(x for x in manifest['native_units'] if x['name'] == 'state-leaf-reads')
source = tree / unit['curated_unit']
b = source.read_bytes()
start, end = b'/* Original A968..A976 */', b'/* Original A976..A99A */'
assert b.count(start) == b.count(end) == 1 and b.index(start) < b.index(end)
split = out / 'state_leaf_reads.split.c'
split.write_bytes(b[:b.index(start)] + b[b.index(end):])
clang = Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe')
reader = runpy.run_path(str(module['PARSER']))['ELF']
result = {'source_sha256': hashlib.sha256(b).hexdigest(), 'split_sha256': hashlib.sha256(split.read_bytes()).hexdigest(), 'clang_sha256': hashlib.sha256(clang.read_bytes()).hexdigest(), 'modes': {}}
def record_diff(left, right):
    """Compare unordered records as multisets, retaining duplicate relocations."""
    encode = lambda x: json.dumps(x, sort_keys=True, separators=(',', ':'))
    a, b = Counter(map(encode, left)), Counter(map(encode, right))
    return {'origin_only': [json.loads(x) for x in sorted((a - b).elements())],
            'split_only': [json.loads(x) for x in sorted((b - a).elements())]}


for mode in ('c', 'cpp'):
    facts = []
    for label, path in [('origin', tree / unit['origin_unit']), ('split', split)]:
        obj = out / (mode + '-' + label + '.o')
        cmd = [str(clang), *module['flags'](unit, mode), '-c', str(path), '-o', str(obj)]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(json.dumps({'cmd':cmd,'stderr':p.stderr}))
        facts.append(module['facts'](obj, reader))
    origin, curated = facts
    a = {x['name'] for x in origin['functions']}; b = {x['name'] for x in curated['functions']}
    origin_functions = {x['name']: x for x in origin['functions']}
    split_functions = {x['name']: x for x in curated['functions']}
    assert len(origin_functions) == len(origin['functions']) and len(split_functions) == len(curated['functions'])
    result['modes'][mode] = {'origin_object_sha256': hashlib.sha256((out / (mode+'-origin.o')).read_bytes()).hexdigest(), 'split_object_sha256': hashlib.sha256((out / (mode+'-split.o')).read_bytes()).hexdigest(), 'origin_functions':len(a), 'split_functions':len(b), 'removed_functions':sorted(a-b), 'added_functions':sorted(b-a), 'facts_equal':origin == curated,
        'undefined': {'origin': origin['UND'], 'split': curated['UND'],
                      'origin_only': sorted(set(origin['UND']) - set(curated['UND'])),
                      'split_only': sorted(set(curated['UND']) - set(origin['UND']))},
        'allocated_sections_diff': record_diff(origin['allocated_sections'], curated['allocated_sections']),
        'allocated_bytes': {'origin': origin['allocated_bytes'], 'split': curated['allocated_bytes']},
        'relocations_diff': record_diff(origin['relocations'], curated['relocations']),
        'split_relocations_to_new_undefined': [x for x in curated['relocations'] if x['symbol'] in set(curated['UND']) - set(origin['UND'])],
        'common_function_facts_diff': [{'name': name, 'origin': origin_functions[name], 'split': split_functions[name]}
                                       for name in sorted(a & b) if origin_functions[name] != split_functions[name]]}
    assert a-b == {'tsl9_state_leaf_entry_a968'} and not b-a and origin != curated
(out / 'result.json').write_text(json.dumps(result, indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,indent=2))
