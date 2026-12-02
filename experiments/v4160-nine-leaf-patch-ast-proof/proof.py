#!/usr/bin/env python3
"""Offline patch model; never executes or writes the modeled candidate."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
TREE = ROOT / 'experiments/v4160-eight-leaf-aggregate/run-work-01/tree'
SNAP = ROOT / 'experiments/v4160-nine-leaf-build-attempt/probe.py'
PREP = ROOT / 'experiments/v4160-nine-leaf-source-prep/probe.py'
SEVEN_TREE = ROOT / 'experiments/v4160-seven-leaf-aggregate/run-normal/tree'
INVENTORY = ROOT / 'experiments/v4160-seven-leaf-fresh-rebuild/tree-inventory.json'
INVENTORY_PIN = '6781d1b22060dc2c068e7a0f603b156c2e81769711826361687c255d288cc348'
SEVEN_PIN = '9b70d1a6fa87b0ede6b6ffae14ba2a949d8c7bc70711a4a8cd6fbfa6dec0f4d9'
PINS = {
    'src/source-build-manifest.json': 'f3414bb6b71720b9a3ef1eacd93744d5a6eeda304cd7b5a05cf36cb80894203f',
    'scripts/source-build-support.py': '9442f18c7072f1ba9ebfbf409d8051d0678e56ea60af71fa112b268bf55f574d',
    'scripts/verify-source-aggregate.py': '0c087b410c1530e2f1080d0621e0904d297948b917f4e12add4230e70cdde070',
}
SNAP_PIN = 'c25bf85805d0cd03edf665a6905b937ae71bb5854eb57bc3f9ef7e5fe3c86d1c'
PREP_PIN = '2f6dea8f65b755ccb6ac4a14bd5aabd47ba414316a7e165be5222dafe4e42c4d'
SOURCE = 'src/native/receive/state_leaf_reads.c'
LEAF = 'src/native/receive/nine_leaf_10402.c'
EIGHT = 'src/native/receive/eight_leaf_10408.c'
EIGHT_SOURCE_PIN = '77de179c174f9bc97ab28bacb93ebc6d31040c00e8140d8d37a5d50188b918f5'

def need(ok, message):
    if not ok: raise ValueError(message)

def sha(raw): return hashlib.sha256(raw).hexdigest()
def pinned(path, digest):
    raw = path.read_bytes()
    need(sha(raw) == digest, 'pin mismatch: ' + str(path))
    return raw

def strict(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            need(k not in result, 'duplicate JSON key')
            result[k] = v
        return result
    def bad(value): raise ValueError('invalid JSON constant: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=bad)

def literal_assign(tree, name):
    found = [n.value for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name]
    need(len(found) == 1, 'unique literal ' + name)
    return ast.literal_eval(found[0])

def once(raw, old, new, label):
    need(raw.count(old) == 1, 'replacement count: ' + label)
    return raw.replace(old, new, 1)

def ast_equal(a, b): return ast.dump(a, include_attributes=False) == ast.dump(b, include_attributes=False)

def source_literals(prep):
    values = tuple(literal_assign(prep, name) for name in
                   ('OLD_10408', 'NEIGHBOR', 'OLD', 'NEW', 'BETWEEN'))
    need(all(type(v) is bytes and v for v in values), 'source literals must be nonempty bytes')
    need(values[0] != values[1] and values[2] != values[3], 'source literal delta')
    return values

def eight_source(prep):
    inventory = strict(pinned(INVENTORY, INVENTORY_PIN))
    need(inventory[SOURCE] == SEVEN_PIN, 'seven source inventory entry')
    raw = pinned(SEVEN_TREE / SOURCE, SEVEN_PIN)
    old_eight, neighbor, _, _, _ = source_literals(prep)
    eight = once(raw, old_eight, neighbor, 'eight declaration')
    need(sha(eight) == EIGHT_SOURCE_PIN, 'eight source pin')
    return eight

def validate_source(raw, candidate, old, new, between, neighbor):
    expected = once(raw, old, new, 'nine source block')
    need(raw.count(neighbor) == 1, 'source neighbor count')
    need(raw.count(old + between + neighbor) == 1, 'source adjacency')
    need(candidate.count(new + between + neighbor) == 1, 'candidate adjacency')
    need(candidate == expected, 'candidate extra source changes')

def static_string(node):
    # Only the pinned attempt's literal concatenation and two known path references.
    if isinstance(node, ast.Constant) and type(node.value) is str:
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return static_string(node.left) + static_string(node.right)
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        paths = {('audit', 'LEAF'): EIGHT, ('prep', 'LEAF_PATH'): LEAF}
        key = (node.value.id, node.attr)
        need(key in paths, 'unsupported path reference')
        return paths[key]
    raise ValueError('unsupported static string expression')

def extract_support_pair(snap):
    loops = []
    for node in ast.walk(snap):
        if not isinstance(node, ast.For) or not isinstance(node.iter, ast.Tuple):
            continue
        calls = [n for n in node.body if isinstance(n, ast.Assign) and
                 len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and
                 n.targets[0].id == 'data' and isinstance(n.value, ast.Call) and
                 isinstance(n.value.func, ast.Name) and n.value.func.id == 'once' and
                 len(n.value.args) == 4 and isinstance(n.value.args[3], ast.BinOp) and
                 isinstance(n.value.args[3].left, ast.Constant) and
                 n.value.args[3].left.value == 'support ']
        if calls:
            loops.append(node)
    need(len(loops) == 1, 'unique support once loop')
    pairs = []
    for pair in loops[0].iter.elts:
        if not isinstance(pair, ast.Tuple) or len(pair.elts) != 2:
            continue
        refs = {(n.value.id, n.attr) for n in ast.walk(pair)
                if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
        if ('audit', 'LEAF') in refs or ('prep', 'LEAF_PATH') in refs:
            pairs.append(pair)
    need(len(pairs) == 1, 'unique support GP pair')
    old, new = (static_string(n).encode('utf-8') for n in pairs[0].elts)
    need(old and old != new, 'invalid support replacement')
    return old, new

def validate_support(raw, candidate):
    before = ast.parse(raw)
    after = ast.parse(candidate)
    tuples = [n for n in ast.walk(before) if isinstance(n, ast.Tuple) and
              any(isinstance(e, ast.Constant) and e.value == EIGHT for e in n.elts)]
    need(len(tuples) == 1, 'unique GP tuple')
    target = tuples[0]
    expected = ['src/native/receive/state_leaf_d190_gp.c',
                'src/native/receive/state_leaf_f992_gp.c',
                'src/native/receive/state_leaf_d754_gp.c', EIGHT]
    need(all(isinstance(e, ast.Constant) and type(e.value) is str for e in target.elts)
         and [e.value for e in target.elts] == expected, 'unexpected GP tuple')
    comparisons = [n for n in ast.walk(before) if isinstance(n, ast.Compare) and
                   len(n.ops) == 1 and isinstance(n.ops[0], ast.In) and
                   len(n.comparators) == 1 and n.comparators[0] is target and
                   isinstance(n.left, ast.Subscript) and isinstance(n.left.value, ast.Name) and
                   n.left.value.id == 'unit' and isinstance(n.left.slice, ast.Constant) and
                   n.left.slice.value == 'curated_unit']
    need(len(comparisons) == 1, 'GP tuple context')
    need(not any(isinstance(e, ast.Constant) and e.value == LEAF
                 for n in ast.walk(before) if isinstance(n, ast.Tuple) for e in n.elts),
         'leaf already present')
    target.elts.append(ast.Constant(value=LEAF))
    need(ast_equal(before, after), 'support AST delta is not GP tuple addition only')

def manifest_edit_ast(snap):
    # Independently transcribed policy, not derived from the candidate AST.
    policy = ast.parse('''
mfpath = tree / audit.MANIFEST
m = audit.strict(mfpath.read_bytes())
files = [x for x in m['files'] if x['destination'] == prep.SOURCE]
units = [x for x in m['native_units'] if x['curated_unit'] == prep.SOURCE]
if len(files) != 1 or len(units) != 1 or files[0]['sha256'] != sha(raw): raise ValueError('manifest source mismatch')
if any(x['destination'] == prep.LEAF_PATH for x in m['files']) or any(x['curated_unit'] == prep.LEAF_PATH for x in m['native_units']): raise ValueError('manifest leaf exists')
files[0]['sha256'] = sha(candidate)
m['files'].append({'destination': prep.LEAF_PATH, 'sha256': sha(prep.LEAF)})
m['native_units'].append({'curated_unit': prep.LEAF_PATH, 'name': 'state-leaf-10402', 'profile': units[0]['profile']})
old_manifest = mfpath.read_bytes()
newline = '\\r\\n' if b'\\r\\n' in old_manifest else '\\n'
new_manifest = (json.dumps(m, indent=2) + '\\n').replace('\\n', newline).encode()
mfpath.write_bytes(new_manifest)
''').body
    bodies = [n.body for n in ast.walk(snap) if hasattr(n, 'body') and isinstance(n.body, list)]
    starts = [(body, i) for body in bodies for i, node in enumerate(body)
              if ast_equal(node, policy[0])]
    need(len(starts) == 1, 'manifest AST edit: unique block start')
    body, start = starts[0]
    block = body[start:start + len(policy)]
    need(len(block) == len(policy) and all(ast_equal(a, b) for a, b in zip(block, policy)),
         'manifest AST edit: block policy')
    # Count direct m['files']/m['native_units'] references across the whole
    # snapshot, including unreachable code. Aliases and dynamic keys are not covered.
    def refs(nodes):
        return [n for root in nodes for n in ast.walk(root)
                if isinstance(n, ast.Subscript) and isinstance(n.value, ast.Name)
                and n.value.id == 'm' and isinstance(n.slice, ast.Constant)
                and n.slice.value in ('files', 'native_units')]
    need({id(n) for n in refs([snap])} == {id(n) for n in refs(block)},
         'manifest AST edit: extra direct manifest reference')
    # Reject additional direct selector assignments anywhere in the snapshot.
    def selectors(nodes):
        return [n for root in nodes for n in ast.walk(root)
                if isinstance(n, ast.Assign) and isinstance(n.value, ast.ListComp)
                and any(isinstance(t, ast.Name) and t.id in ('files', 'units') for t in n.targets)]
    need({id(n) for n in selectors([snap])} == {id(n) for n in selectors(block)},
         'manifest AST edit: extra direct selector')
    # The pinned snapshot has two unrelated `files` names in make_patch's
    # outer loop. Allow exactly its target and the inner loop's iterable, not
    # the entire function or loop body.
    helpers = [n for n in snap.body if isinstance(n, ast.FunctionDef) and n.name == 'make_patch']
    need(len(helpers) == 1, 'manifest AST edit: unique patch helper')
    outer = [n for n in helpers[0].body if isinstance(n, ast.For) and
             ast_equal(n.target, ast.parse('side, files = None').body[0].targets[0]) and
             ast_equal(n.iter, ast.parse("(('old', originals), ('new', changed))", mode='eval').body)]
    need(len(outer) == 1, 'manifest AST edit: patch helper loop')
    inner = [n for n in outer[0].body if isinstance(n, ast.For) and
             ast_equal(n.target, ast.parse('name, data = None').body[0].targets[0]) and
             ast_equal(n.iter, ast.parse('files.items()', mode='eval').body)]
    need(len(inner) == 1, 'manifest AST edit: patch helper traversal')
    allowed = {id(n) for root in block for n in ast.walk(root)
               if isinstance(n, ast.Name) and n.id in ('files', 'units')}
    allowed.update(id(n) for n in ast.walk(outer[0].target)
                   if isinstance(n, ast.Name) and n.id == 'files')
    allowed.add(id(inner[0].iter.func.value))
    actual = {id(n) for n in ast.walk(snap)
              if isinstance(n, ast.Name) and n.id in ('files', 'units')}
    need(actual == allowed, 'manifest AST edit: extra direct selector reference')
    return block


def manifest_literals(block, prep):
    # Index only the exact AST nodes already matched above; never evaluate code.
    file_select, unit_select = block[2].value, block[3].value
    file_append, unit_append = block[7].value.args[0], block[8].value.args[0]
    def string(node):
        need(isinstance(node, ast.Constant) and type(node.value) is str, 'manifest literal')
        return node.value
    def path(node):
        need(isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
             and node.value.id == 'prep' and node.attr in ('SOURCE', 'LEAF_PATH'), 'manifest path')
        return literal_assign(prep, node.attr)
    def entries(node):
        return {string(k): v for k, v in zip(node.keys, node.values)}
    f, u = entries(file_append), entries(unit_append)
    guards = block[5].test.values
    return {
        'files': string(file_select.generators[0].iter.slice),
        'units': string(unit_select.generators[0].iter.slice),
        'destination': string(file_select.generators[0].ifs[0].left.slice),
        'curated': string(unit_select.generators[0].ifs[0].left.slice),
        'source': path(file_select.generators[0].ifs[0].comparators[0]),
        'unit_source': path(unit_select.generators[0].ifs[0].comparators[0]),
        'leaf': path(f['destination']), 'unit_leaf': path(u['curated_unit']),
        'guard_leaf': path(guards[0].args[0].elt.comparators[0]),
        'guard_unit_leaf': path(guards[1].args[0].elt.comparators[0]),
        'guard_file_field': string(guards[0].args[0].elt.left.slice),
        'guard_unit_field': string(guards[1].args[0].elt.left.slice),
        'guard_files': string(guards[0].args[0].generators[0].iter.slice),
        'guard_units': string(guards[1].args[0].generators[0].iter.slice),
        'file_count': block[4].test.values[0].comparators[0].value,
        'unit_count': block[4].test.values[1].comparators[0].value,
        'hash': string(block[6].targets[0].slice),
        'name_key': string(unit_append.keys[1]), 'name': string(u['name']),
        'profile': string(unit_append.keys[2]),
        'parent_profile': string(u['profile'].slice),
        'source_error': string(block[4].body[0].exc.args[0]),
        'leaf_error': string(block[5].body[0].exc.args[0]),
    }


def interpret_manifest_block(raw, source, source_candidate, leaf, literals):
    # Fixed semantics of the reviewed block only; no evaluation of AST/source.
    m = strict(raw)
    need(type(m) is dict and type(m.get('files')) is list and
         type(m.get('native_units')) is list, 'manifest block lists')
    need(all(type(x) is dict for x in m['files'] + m['native_units']), 'manifest block entries')
    p = literals
    files = [x for x in m[p['files']] if x[p['destination']] == p['source']]
    units = [x for x in m[p['units']] if x[p['curated']] == p['unit_source']]
    need(len(files) == p['file_count'] and len(units) == p['unit_count'] and files[0][p['hash']] == sha(source),
         p['source_error'])
    need(not any(x[p['guard_file_field']] == p['guard_leaf'] for x in m[p['guard_files']]) and
         not any(x[p['guard_unit_field']] == p['guard_unit_leaf'] for x in m[p['guard_units']]), p['leaf_error'])
    files[0][p['hash']] = sha(source_candidate)
    m[p['files']].append({p['destination']: p['leaf'], p['hash']: sha(leaf)})
    m[p['units']].append({p['curated']: p['unit_leaf'], p['name_key']: p['name'],
                          p['profile']: units[0][p['parent_profile']]})
    return m


def manifest_candidate(raw, source, source_candidate, leaf):
    m = strict(raw)
    files, units = m['files'], m['native_units']
    need(type(files) is list and type(units) is list, 'manifest lists')
    need(all(type(x) is dict for x in files + units), 'manifest entries')
    parents = [x for x in units if x.get('curated_unit') == SOURCE]
    need(len(parents) == 1, 'unique parent unit')
    parent = parents[0]
    need(parent.get('name') == 'state-leaf-reads', 'parent name')
    need(parent.get('profile') == 'queue-consumer-a0-a5' and
         parent['profile'] in m['code_profiles'], 'parent profile')
    sources = [x for x in files if x.get('destination') == SOURCE]
    need(len(sources) == 1, 'unique parent file')
    need(sources[0].get('sha256') == sha(source), 'parent source hash')
    need(not any(x.get('name') == 'state-leaf-10402' for x in units), 'leaf name collision')
    need(not any(x.get('curated_unit') == LEAF for x in units), 'leaf unit collision')
    need(not any(x.get('destination') == LEAF for x in files), 'leaf file collision')
    need(type(leaf) is bytes and bool(leaf), 'leaf source missing')
    result = copy.deepcopy(m)
    next(x for x in result['files'] if x.get('destination') == SOURCE)['sha256'] = sha(source_candidate)
    result['files'].append({'destination': LEAF, 'sha256': sha(leaf)})
    result['native_units'].append({'curated_unit': LEAF, 'name': 'state-leaf-10402',
                                   'profile': parent['profile']})
    return result


def validate_manifest(raw, candidate, source, source_candidate, leaf):
    expected = manifest_candidate(raw, source, source_candidate, leaf)
    need(candidate == expected, 'manifest semantic delta')


def main():
    result = {'passed': False, 'model_checks_passed': False,
              'attempt_manifest_ast_fully_verified': False,
              'direct_selector_closure_verified': False,
              'manifest_model_self_consistency': False, 'optimize': sys.flags.optimize}
    try:
        snap = ast.parse(pinned(SNAP, SNAP_PIN))
        prep = ast.parse(pinned(PREP, PREP_PIN))
        data = {p: pinned(TREE / p, h) for p, h in PINS.items()}
        _, neighbor, source_old, source_new, between = source_literals(prep)
        source = eight_source(prep)
        source_candidate = once(source, source_old, source_new, 'nine source block')
        validate_source(source, source_candidate, source_old, source_new, between, neighbor)
        result['source_frame_check_passed'] = True
        result['source_candidate_sha256'] = sha(source_candidate)
        old, new = extract_support_pair(snap)
        raw = data['scripts/source-build-support.py']
        candidate = once(raw, old, new, 'support GP tuple')
        validate_support(raw, candidate)
        result['support_gp_ast_check_passed'] = True
        block = manifest_edit_ast(snap)
        literals = manifest_literals(block, prep)
        leaf = literal_assign(prep, 'LEAF')
        manifest_raw = data['src/source-build-manifest.json']
        manifest = interpret_manifest_block(manifest_raw, source, source_candidate, leaf, literals)
        validate_manifest(manifest_raw, manifest, source, source_candidate, leaf)
        result['manifest_block_semantic_check_passed'] = True
        result['manifest_model_self_consistency'] = True
        result['reason'] = ('Incomplete: attempt manifest AST is not fully verified; leaf implementation lacks independent verification; manifest serialization, '
                            'support and aggregate guards remain unverified; no candidate approved')
    except (ValueError, OSError, SyntaxError, KeyError, TypeError) as exc:
        result['reason'] = str(exc)
    print(json.dumps(result, indent=2))
    return 1

if __name__ == '__main__':
    sys.exit(main())
