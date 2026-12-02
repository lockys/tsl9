#!/usr/bin/env python3
"""Check frozen child sources; explicitly supplied artifacts enable read-only replay."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CHILDREN = ('implementation', 'native-review', 'caller-review', 'component')


def need(value, message):
    if not value:
        raise ValueError(message)


def invoke(label, script, root, args=()):
    command = [sys.executable, '-B', str(script), '--project-root', str(root), *[str(x) for x in args]]
    result = subprocess.run(command, capture_output=True, timeout=120)
    need(result.returncode == 0, 'Child check failed: ' + label)
    data = json.loads(result.stdout)
    need(data['passed'], 'Child verdict failed: ' + label)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project-root', required=True, type=Path)
    p.add_argument('--native-build-root', type=Path)
    p.add_argument('--review-root', type=Path)
    p.add_argument('--component-build-root', type=Path)
    p.add_argument('--firmware', type=Path)
    p.add_argument('--candidate-root', type=Path)
    a = p.parse_args()
    root = a.project_root.resolve()
    need(HERE == root / 'analysis/v4160-nv-call-contract-2026-10-22', 'Explicit canonical case root')
    seal = json.loads((HERE / 'parent-seal.json').read_bytes())
    need(seal['schema'] == 'TSL9-NV-call-contract-parent-seal-v1', 'Known parent seal')
    need(set(seal['children']) == set(CHILDREN), 'Complete four-child inventory')
    for child, digest in seal['children'].items():
        need(hashlib.sha256((HERE / child / 'seal.json').read_bytes()).hexdigest() == digest, 'Frozen child seal: ' + child)
    for name, digest in seal['members'].items():
        path = (HERE / name).resolve()
        need(path.is_relative_to(HERE) and hashlib.sha256(path.read_bytes()).hexdigest() == digest, 'Frozen parent member: ' + name)
    need((HERE / 'README.md').read_bytes() == (HERE / 'readme.zh-TW.md').read_bytes(), 'Traditional Chinese default parity')
    supplied = [a.native_build_root, a.review_root, a.component_build_root, a.firmware, a.candidate_root]
    need(all(supplied) or not any(supplied), 'Supply all five actual-artifact inputs, or none for metadata')
    checks = []
    for child in CHILDREN:
        data = invoke(child + '-metadata', HERE / child / 'check.py', root)
        need(data.get('metadata_only', True), 'Metadata mode only')
        checks.append(child + '-metadata')
    if all(supplied):
        native, review, component = a.native_build_root.resolve(), a.review_root.resolve(), a.component_build_root.resolve()
        for mode in ('c', 'cpp'):
            data = invoke(mode + '-native', HERE / 'implementation/check.py', root, ['--receipt', native / mode / 'verification.json'])
            need(data['actual_native_artifacts_read'], 'Explicit actual native artifacts')
            checks.append(mode + '-native')
            data = invoke(mode + '-review', HERE / 'native-review/check.py', root, ['--replay', review / (mode + '.json')])
            need(data['actual_artifacts_read'], 'Explicit independent actual review')
            checks.append(mode + '-review')
            data = invoke(mode + '-component', HERE / 'component/check.py', root, ['--component-receipt', component / mode / 'verification.json'])
            need(data['actual_artifacts_read'], 'Explicit actual component')
            checks.append(mode + '-component')
        data = invoke('caller-actual', HERE / 'caller-review/check.py', root, ['--firmware', a.firmware.resolve(), '--candidate-root', a.candidate_root.resolve()])
        need((data['actual_original_source_bytes'], data['actual_original_source_rows'], data['actual_candidate_HEX_files_read'], data['actual_candidate_source_bytes'], data['actual_candidate_source_rows']) == (602, 221, 2, 1744, 626), 'Expected actual source coverage')
        checks.append('caller-actual')
    print(json.dumps(dict(schema='TSL9-NV-call-contract-parent-check-v1', passed=True, metadata_only=not all(supplied),
                          checks=checks, actual_child_replays=7 if all(supplied) else 0,
                          actual_original_and_candidate_source_bytes=2346 if all(supplied) else 0,
                          compiler_or_linker_invoked=False, full_original_ABI_proved=False, installed_ROM_proved=False,
                          physical_placement_proved=False, hardware_OTA_proved=False, target_execution=False,
                          network=False, BIN_generated=False)))


if __name__ == '__main__':
    main()
