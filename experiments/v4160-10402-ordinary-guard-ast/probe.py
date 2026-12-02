#!/usr/bin/env python3
"""Pinned, non-executing AST evidence for selected ordinary guards; never approval."""
import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PINS = {
    'scripts/verify-curated-source.py': '1b07fcc89584794389b87c1721e9669285cd5948f9cfbe8be979cf071e7b3832',
    'scripts/generate-source-build-manifest.py': '7c1fd60502256a51bd2807e5b95b0969dc801095765d04293815b5ffe25e52ae',
    'experiments/tsl9-state-callbacks/build-v1.py': '75fcdc12e451cb2a0883e4b679412160b9a521e45b8825118e5bf1dedbd52939',
    'experiments/tsl9-state-callbacks/derive-leaves-v1.py': 'cdbefb071ffcc53ba5c459c3cfc83e28b44522a8d706f6d0032ae9a3345c22b9',
    'experiments/tsl9-state-callbacks/verify-source-v1.py': '368a1932a85ce93bb5fa85d539b406c24c5011a834dba4818c4dd631e9956a14',
}
CURATED, GENERATOR, BUILD, DERIVER, VERIFY = PINS
# Each template is a complete statement, not a substring or a check for an operator.
PATTERNS = {
 'schema': (CURATED, 'metadata', "need(manifest['schema'] == 'TSL9-curated-source-v1', 'Unknown source manifest')"),
 'unique_inventory': (CURATED, 'metadata', "need(len(paths) == len(set(paths)), 'Unique destination paths')"),
 'complete_inventory': (CURATED, 'metadata', "need(set(paths) == actual, 'Complete curated C/C++ inventory')"),
 'bounded_paths': (CURATED, 'metadata', "need(origin.resolve().is_relative_to(ROOT / 'experiments') and dest.resolve().is_relative_to(ROOT / 'src'), 'Bounded source paths')"),
 'source_hashes': (CURATED, 'metadata', "need(sha(origin) == item['origin_sha256'] and sha(dest) == item['sha256'], 'Source hash: ' + item['destination'])"),
 'normalization': (CURATED, 'metadata', "expected = origin.read_text(encoding='utf-8').replace('\\r\\n', '\\n').rstrip() + '\\n'"),
 'unique_adaptation': (CURATED, 'metadata', "need(expected.count(old) == 1, 'Unique recorded source adaptation')"),
 'apply_adaptation': (CURATED, 'metadata', 'expected = expected.replace(old, new)'),
 'exact_adaptation': (CURATED, 'metadata', "need(dest.read_bytes() == expected.encode('utf-8'), 'Exact recorded adaptations: ' + item['destination'])"),
 'unit_hash': (CURATED, 'metadata', "need(sha(ROOT / unit['origin_unit']) == unit['origin_unit_sha256'], 'Pinned original translation unit')"),
 'module_binding': (GENERATOR, '<module>', "module = runpy.run_path(str(ROOT / 'scripts/verify-curated-source.py'))"),
 'metadata_call': (GENERATOR, '<module>', "manifest = module['metadata']()"),
 'inventory_count': (GENERATOR, '<module>', "if len(record['files']) != 173 or len(units) != 125 or len(data) != 13:\n    raise ValueError('Unexpected source inventory')"),
 'spec_hashes': (BUILD, 'main', "for key in ('source', 'firmware', 'reader', 'curation_checker', 'reference_candidate', 'source_deriver'):\n    need(sha(ROOT / S[key]) == S[key + '_sha256'], 'Pinned ' + key)"),
 'deriver_call': (BUILD, 'main', "derived = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(ROOT / S['source_deriver'])], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)"),
 'deriver_exit': (BUILD, 'main', "need(derived.returncode == 0, 'Pinned source derivation')"),
 'deriver_json': (BUILD, 'main', 'generated = json.loads(derived.stdout)'),
 'generated_source': (BUILD, 'main', "need((ROOT / S['source']).read_text() == generated['source'], 'Exact generated original-region C source')"),
 'generated_inventory': (BUILD, 'main', "need(generated['regions'] == S['regions'] and generated['controls'] == S['controls'], 'Exact derived region/control inventory')"),
 'frontier_assert': (DERIVER, 'main', 'assert hashlib.sha256(FRONTIER.read_bytes()).hexdigest() == EXPECTED'),
 'operations_assert': (DERIVER, 'main', "assert len(ops) == 153 and sum(x['size'] for x in ops) == 472"),
 'provider_hash': (VERIFY, 'proof', "need(sha(ROOT / u['origin_unit']) == H['S']['source_sha256'], 'Correct accepted provider version')"),
}

def shape(node):
    return ast.dump(node, include_attributes=False)

def scope(tree, name):
    if name == '<module>':
        return tree
    matches = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name]
    if len(matches) != 1:
        raise ValueError('scope count: ' + name)
    return matches[0]

def extract(data):
    trees = {p: ast.parse(data[p], filename=p) for p in PINS}
    results = {}
    for label, (path, function, text) in PATTERNS.items():
        target = ast.parse(text).body[0]
        hits = [n for n in ast.walk(scope(trees[path], function)) if shape(n) == shape(target)]
        if len(hits) != 1:
            raise ValueError('pattern ' + label + ': expected 1, found ' + str(len(hits)))
        n = hits[0]
        results[label] = {'path': path, 'scope': function, 'line': n.lineno, 'end_line': n.end_lineno,
                          'ast': shape(n), 'assert_removed_by_O': isinstance(n, ast.Assert)}
    # Parent/sequence validation: individual hits alone do not prove execution nesting or ordering.
    metadata = scope(trees[CURATED], 'metadata')
    body = metadata.body
    def loop_header(nodes, header, reason):
        template = ast.parse(header + '\n    pass').body[0]
        hits = [n for n in nodes if isinstance(n, ast.For) and shape(n.target) == shape(template.target)
                and shape(n.iter) == shape(template.iter) and not n.orelse and n.type_comment == template.type_comment]
        if len(hits) != 1:
            raise ValueError(reason)
        return hits[0]
    file_loops = [n for n in body if isinstance(n, ast.For) and shape(n.iter) == shape(ast.parse("manifest['files']", mode='eval').body)]
    if len(file_loops) != 1:
        raise ValueError('metadata file loop count')
    loop = loop_header(body, "for item in manifest['files']:", 'metadata file loop header')
    replacement = loop_header(loop.body, "for old, new in item['replacements']:", 'replacement loop header')
    units = loop_header(body, "for unit in manifest['native_units']:", 'unit loop header')
    def ordered(nodes, labels):
        actual = [results[x]['line'] for x in labels]
        if actual != sorted(actual) or len(set(actual)) != len(actual) or any(x not in [n.lineno for n in nodes] for x in actual):
            raise ValueError('scope/order: ' + ','.join(labels))
    ordered(body, ['schema', 'unique_inventory', 'complete_inventory'])
    ordered(loop.body, ['bounded_paths', 'source_hashes', 'normalization', 'exact_adaptation'])
    ordered(replacement.body, ['unique_adaptation', 'apply_adaptation'])
    ordered(units.body, ['unit_hash'])
    def sequence(nodes, entries, reason):
        positions = []
        for entry in entries:
            if isinstance(entry, ast.AST):
                hits = [i for i, n in enumerate(nodes) if n is entry]
            else:
                template = ast.parse(entry).body[0]
                hits = [i for i, n in enumerate(nodes) if shape(n) == shape(template)]
            if len(hits) != 1:
                raise ValueError(reason)
            positions.append(hits[0])
        if positions != sorted(positions) or len(set(positions)) != len(positions):
            raise ValueError(reason)
    def hit(label):
        path, function, text = PATTERNS[label]
        return next(n for n in ast.walk(scope(trees[path], function)) if shape(n) == shape(ast.parse(text).body[0]))
    sequence(body, [hit('complete_inventory'), loop, units, 'return manifest'], 'metadata loop order')
    sequence(loop.body, [hit('normalization'), replacement, hit('exact_adaptation')], 'replacement loop order')
    deriver = scope(trees[DERIVER], 'main').body
    sequence(deriver, [hit('frontier_assert'), "frontier=json.loads(FRONTIER.read_bytes())",
                       "ops=[op for f in frontier['selected_functions'] for op in f['operations']]",
                       hit('operations_assert'), "entry_PCs={f['start'] for f in frontier['selected_functions']}"], 'deriver scope/order')
    proof = scope(trees[VERIFY], 'proof').body
    mode = loop_header(proof, "for mode in ('c','cpp'):", 'provider mode loop header')
    providers = loop_header(mode.body, "for unit,helper in [('state-access','experiments/tsl9-state-access/build-v1.py'),('feature-callback','experiments/tsl9-feature-callback/build-v4.py'),('state-events','experiments/tsl9-state-events/build-v2.py')]:", 'provider loop header')
    sequence(mode.body, ['candidates={}', providers, "need([candidates[u]['code_bytes'] for u in ('state-access','feature-callback','state-events')]==[336,314,1308], 'Complete future provider scope')"], 'provider loop order')
    sequence(providers.body, ['H=library(helper)', "u=next(u for u in metadata['native_units'] if u['name']==unit)", hit('provider_hash'), "q=H['audit_object'](base/unit/mode/'curated/unit.o')", "candidates[unit]={k:q[k] for k in ('passed','code_bytes','instructions','FUNC','RELA','native_object_sha256')}"], 'provider scope/order')
    ordered(scope(trees[BUILD], 'main').body, ['spec_hashes', 'deriver_call', 'deriver_exit', 'deriver_json', 'generated_source', 'generated_inventory'])
    ordered(trees[GENERATOR].body, ['module_binding', 'metadata_call', 'inventory_count'])
    return {'patterns': results, 'relationships': [
        'metadata file loop contains path/hash/normalization/exact checks; replacement loop contains unique then replace',
        'generator module binds runpy path then calls module[metadata] before inventory count; dynamic binding is not executed or proved',
        'build main checks spec keys before subprocess deriver call, exit, JSON decode and generated source and region/control comparisons',
        'unit hash, deriver asserts and provider hash have selected direct parent paths and baseline relative order; this is not a reachability proof',
        'assert statements are omitted under Python -O; need calls are not asserts'],
        'unresolved': ['all unselected AST nodes and control flow, including need/sha definitions, binding, imports and call reachability',
                       'generator flags, source-build-support and aggregate guards',
                       'full inventory, proposal acceptance, provenance, witness, build/link/runtime'],
        'model_complete': False}

def snapshot():
    return {p: (ROOT / p).read_bytes() for p in PINS}

def main():
    result = {'passed': False, 'model_complete': False, 'evidence': None}
    try:
        data = snapshot()
        for p, pin in PINS.items():
            if hashlib.sha256(data[p]).hexdigest() != pin:
                raise ValueError('pin mismatch: ' + p)
        result['evidence'] = extract(data)
        if snapshot() != data:
            raise ValueError('source changed during analysis')
    except (OSError, ValueError, SyntaxError, KeyError) as e:
        result['evidence'] = None
        result['error'] = str(e)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
