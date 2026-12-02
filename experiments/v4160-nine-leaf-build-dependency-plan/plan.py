#!/usr/bin/env python3
"""Offline dependency plan; no target compiler, linker or candidate code is run."""
import hashlib
import json
import re
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPERS = {
    'tree': ('experiments/v4160-nine-leaf-tree-delta-proof/audit.py', '8fbadedbfc6f3b0249ffca248e19744cf0d8ed769266a4234725a18d4f816175'),
    'join': ('experiments/v4160-nine-leaf-flags-join-proof/audit.py', '140af6346eb5c2c01cdfdcd4d34ae64836b1da0ead1ce743f9144a7a5502df5e'),
    'materializer': ('experiments/v4160-nine-leaf-tree-materialization/audit.py', 'c45c1f0722dfb9389c48070cbd17c34b12d1e8d15c608bed509387ddf5237a97'),
}


def load_helper(key):
    path, pin = HELPERS[key]
    raw = (ROOT / path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError('helper pin mismatch: ' + path)
    module = types.ModuleType('_reviewed_' + key)
    module.__file__ = str(ROOT / path)
    exec(compile(raw, module.__file__, 'exec'), module.__dict__)
    return module


def inputs():
    proof = load_helper('tree')
    join = load_helper('join')
    materializer = load_helper('materializer')
    tree, _, prep = proof.load()
    candidate = proof.model(tree, prep)
    proof.compare(tree, candidate, prep)
    mapping = proof.units(tree, candidate, prep)
    materializer.validate(candidate.items())
    leaf, _ = join.helpers()
    receipts = {p: leaf.old.read_pin(ROOT / p, h) for p, h in leaf.old.PINS.items()}
    joined = join.report(receipts)
    if joined.get('error') or len(joined['runs']) != 2:
        raise ValueError('receipt join failed: ' + str(joined.get('error')))
    if not all(r['coverage_valid'] for r in joined['runs'].values()) or joined['cross_run_differences']:
        raise ValueError('receipt coverage or cross-run differences')
    return candidate, mapping, joined


def validate_records(tree, mapping, rows):
    expected = {(mode, name) for mode in ('c', 'cpp') for name in mapping}
    seen, lines, sources, outputs = set(), set(), set(), set()
    for row in rows:
        key = (row['mode'], row['unit'])
        if key not in expected:
            raise ValueError('unknown unit: ' + str(key))
        if key in seen:
            raise ValueError('duplicate unit: ' + str(key))
        if row['line'] in lines:
            raise ValueError('overlapping receipt line: ' + str(row['line']))
        if row['source'] not in tree or row['source'] != mapping[row['unit']]:
            raise ValueError('unknown or mismatched source: ' + row['source'])
        source_key = (row['mode'], row['source'])
        output_key = (row['mode'], row['object'])
        if source_key in sources:
            raise ValueError('overlapping source: ' + str(source_key))
        if output_key in outputs:
            raise ValueError('overlapping object: ' + str(output_key))
        seen.add(key); lines.add(row['line']); sources.add(source_key); outputs.add(output_key)
    if seen != expected:
        raise ValueError('missing records: ' + str(sorted(expected - seen)))


def topo(graph):
    # graph maps each node to its prerequisite nodes; reject dangling edges and cycles.
    remaining = {n: set(deps) for n, deps in graph.items()}
    for node, deps in remaining.items():
        missing = deps - remaining.keys()
        if missing:
            raise ValueError('unknown graph dependency: ' + node + ': ' + str(sorted(missing)))
    order = []
    while remaining:
        ready = sorted(n for n, deps in remaining.items() if not deps)
        if not ready:
            raise ValueError('dependency cycle: ' + str(sorted(remaining)))
        order.extend(ready)
        for n in ready:
            del remaining[n]
        for deps in remaining.values():
            deps.difference_update(ready)
    return order


def build(tree, mapping, joined):
    run = next(iter(joined['runs'].values()))
    rows = []
    for r in run['results']:
        a = r['normalized_actual']
        i = a.index('-o')
        rows.append({'mode': r['mode'], 'unit': r['unit'], 'line': r['line'],
                     'category': r['category'], 'source': mapping[r['unit']],
                     'object': a[i + 1], 'historical_argv': a, 'flags_match': r['match']})
    validate_records(tree, mapping, rows)
    graph = {'missing:compiler-and-resource-dir': set(), 'missing:generator-variables': set(),
             'missing:full-header-closure': set(), 'missing:linker-script-and-input-semantics': set(),
             'missing:linker-and-runtime': set()}
    includes = re.compile(rb'^\s*#\s*include\s*([<"])([^>"\r\n]+)[>"]', re.M)
    for row in rows:
        source = row['source']
        sn = 'tree:' + source
        graph.setdefault(sn, set())
        direct = []
        for delimiter, name in includes.findall(tree[source]):
            label = name.decode('utf-8', 'replace')
            possible = []
            if delimiter == b'"':
                from pathlib import PurePosixPath
                local = str(PurePosixPath(source).parent / label)
                if local in tree:
                    possible.append(local)
            direct.append({'name': label, 'form': 'quote' if delimiter == b'"' else 'angle',
                           'relative_tree_match': possible, 'resolved': False})
        obj = 'object:' + row['mode'] + ':' + row['unit']
        deps = {sn, 'missing:compiler-and-resource-dir', 'missing:generator-variables', 'missing:full-header-closure'}
        graph[obj] = deps
        row['direct_literal_includes'] = direct
        row['missing_dependencies'] = sorted(x for x in deps if x.startswith('missing:'))
    for mode in ('c', 'cpp'):
        graph['link:' + mode] = ({'object:' + mode + ':' + name for name in mapping} |
                                {'missing:linker-script-and-input-semantics', 'missing:linker-and-runtime'})
    order = topo(graph)
    return {'passed': False, 'status': 'INCOMPLETE', 'candidate_tree_files': len(tree),
            'unit_count_per_mode': len(mapping), 'records': rows,
            'graph': {k: sorted(v) for k, v in sorted(graph.items())}, 'topological_order': order,
            'topological_order_is_plan_only': True,
            'unresolved': ['generator variables and full ninth patch/jobs AST not established',
                'compiler, resource directory, stdio.h and transitive header paths and bytes not authenticated',
                'linker inputs, linker script, runtime libraries, objcopy and tool bytes not established',
                'source correspondence and argv are historical local receipts, not an OS trace or external authentication',
                '10402 hidden undefined tsl9_witness_10402 requires a definition; bounded diagnostic uses 0x20004050 and does not prove aggregate integration',
                '10408 hidden undefined tsl9_witness_10408 requires a definition; do not infer full link closure',
                'reference caller 0x10470 JAL targets 0x10402; reference caller 0x139aa JAL targets 0x10408, whose bounded ET_REL alias is tsl9_events_external_10408; neither proves global callers or ABI'],
            'compile_or_link_performed': False}


def main():
    try:
        result = build(*inputs())
    except (ValueError, OSError, KeyError, TypeError, IndexError, SyntaxError, StopIteration) as exc:
        result = {'passed': False, 'status': 'ERROR', 'error': str(exc)}
    print(json.dumps(result, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
