#!/usr/bin/env python3
"""Read-only inventory of the two source-span exclusions; not a build."""
import ast
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
PAYLOAD = 'src/native/tx_candidate/full-image-payload.json'
BUILDER = 'scripts/build-v4160-source-candidate.py'
FRAGMENTS = 'scripts/source-ota-epilogue.py'
SNAPSHOT = 'scripts/local-candidate-input-snapshot.json'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inventory(root):
    snapshot_bytes = (root / SNAPSHOT).read_bytes()
    if sha(snapshot_bytes) != 'c555f57b4bd5d725caadcd92e858940412e3432bc47ad09bed513bfd75b7ac41':
        raise ValueError('snapshot changed')
    snapshot = json.loads(snapshot_bytes)
    for group in ('tools_and_configuration', 'fragments'):
        for name, expected in snapshot[group].items():
            path = (root / name).resolve()
            if not path.is_relative_to(root.resolve()) or sha(path.read_bytes()) != expected:
                raise ValueError('input changed: ' + name)
    data = (root / PAYLOAD).read_bytes()
    if sha(data) != '78f8a5e0dbad6ca5ed58b0984d61365045f6bf53755aa8a20ebdec9af9e4a20a':
        raise ValueError('payload file changed')
    payload = json.loads(data)
    ranges = payload['ranges']
    if payload['schema'] != 'tsl9-v4160-opaque-payload-v1' or [(x['start'], x['end']) for x in ranges] != [(0x14056, 0x14c8a), (0x1a69c, 0x1a6a0)]:
        raise ValueError('payload ranges changed')
    raw = [bytes.fromhex(x['hex']) for x in ranges]
    if any(len(b) != x['end'] - x['start'] or sha(b) != x['sha256'] for x, b in zip(ranges, raw)):
        raise ValueError('payload digest changed')
    builder = ast.parse((root / BUILDER).read_text(encoding='utf-8'))
    helpers = ast.parse((root / FRAGMENTS).read_text(encoding='utf-8'))
    sources = {}
    for f in helpers.body:
        if isinstance(f, ast.FunctionDef):
            paths = set(re.findall(r'src/native/receive/[\w]+\.inc', ast.get_source_segment((root / FRAGMENTS).read_text(encoding='utf-8'), f)))
            if len(paths) == 1:
                sources[f.name] = paths.pop()
    aliases = {}
    for node in ast.walk(builder):
        if isinstance(node, ast.Assign):
            targets = node.targets[0].elts if len(node.targets) == 1 and isinstance(node.targets[0], ast.Tuple) else node.targets
            values = node.value.elts if isinstance(node.value, ast.Tuple) else [node.value]
            for target, value in zip(targets, values):
                if isinstance(target, ast.Name) and isinstance(value, ast.Subscript) and isinstance(value.value, ast.Name) and value.value.id == 'fragment_tools' and isinstance(value.slice, ast.Constant):
                    aliases[target.id] = value.slice.value
    assignments = {}
    checks = {}
    for node in ast.walk(builder):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name):
            assignments[node.targets[0].id] = node.value.func.id
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], ast.NotEq) and isinstance(node.left, ast.Name):
            rhs = node.comparators[0]
            if isinstance(rhs, ast.Subscript) and isinstance(rhs.value, ast.Subscript) and isinstance(rhs.value.value, ast.Name) and rhs.value.value.id == 'raw' and isinstance(rhs.value.slice, ast.Constant) and rhs.value.slice.value == 0 and isinstance(rhs.slice, ast.Slice):
                start = ast.literal_eval(rhs.slice.lower) if rhs.slice.lower else 0
                end = ast.literal_eval(rhs.slice.upper)
                checks[node.left.id] = (start, end)
    fragments = []
    for name, (start, end) in sorted(checks.items(), key=lambda x: x[1]):
        helper = aliases.get(assignments.get(name), assignments.get(name))
        path = sources.get(helper)
        if path is None or path not in snapshot['fragments']:
            raise ValueError('unmapped fragment: ' + name)
        fragments.append({'start': 0x14056 + start, 'end': 0x14056 + end,
                          'helper': helper, 'source': path, 'source_sha256': snapshot['fragments'][path],
                          'reference_sha256': sha(raw[0][start:end])})
    cursor = 0x14056
    for f in fragments:
        if f['start'] != cursor or f['end'] <= cursor:
            raise ValueError('fragment coverage gap or overlap')
        cursor = f['end']
    if cursor != 0x14c8a or len(fragments) != 85:
        raise ValueError('fragment coverage incomplete')
    return {'scope': 'local static inventory; no build, authentication, semantics or hardware proof',
            'snapshot_sha256': sha(snapshot_bytes), 'payload_file_sha256': sha(data),
            'builder_sha256': sha((root / BUILDER).read_bytes()),
            'input_snapshot': SNAPSHOT, 'source_build_manifest': 'src/source-build-manifest.json',
            'external_tools': 'caller-supplied LLVM tool directory; binaries and versions not pinned by this inventory',
            'exclusions': [
                {'start': ranges[0]['start'], 'end': ranges[0]['end'], 'bytes': len(raw[0]), 'sha256': sha(raw[0]),
                 'provenance': PAYLOAD, 'role': 'byte comparison reference; selected output assembled from compiled fragments', 'fragments': fragments},
                {'start': ranges[1]['start'], 'end': ranges[1]['end'], 'bytes': len(raw[1]), 'sha256': sha(raw[1]),
                 'provenance': PAYLOAD, 'role': 'four bytes directly selected from payload as defaults provider'}],
            'unproved': ['independent historical origin of payload', 'source semantics', 'global index bounds', 'RAM ownership', 'installed resident ROM', 'hardware and flash compatibility']}


if __name__ == '__main__':
    try:
        print(json.dumps(inventory(ROOT), indent=2, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
