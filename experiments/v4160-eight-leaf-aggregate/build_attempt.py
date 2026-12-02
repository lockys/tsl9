#!/usr/bin/env python3
"""Exploratory eight-leaf build; never an acceptance receipt."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
import probe


def replace(path, old, new):
    data = path.read_text(encoding='utf-8')
    if data.count(old) != 1:
        raise ValueError('unexpected patch location: ' + str(path) + ' ' + old)
    path.write_text(data.replace(old, new), encoding='utf-8', newline='\n')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--tool-dir', type=Path, required=True)
    a = p.parse_args()
    report = probe.prepare(a.out)
    out = a.out.resolve()
    tree = out / 'tree'
    report['stage'] = 'manifest and exploratory build'
    try:
        manifest = tree / 'src/source-build-manifest.json'
        old_hash = probe.sha(manifest.read_bytes())
        data = json.loads(manifest.read_bytes())
        files = [x for x in data['files'] if x['destination'] == probe.SOURCE]
        units = [x for x in data['native_units'] if x['curated_unit'] == probe.SOURCE]
        if len(files) != 1 or len(units) != 1 or files[0]['sha256'] != probe.SOURCE_PIN:
            raise ValueError('source manifest identity')
        if any(x['destination'] == probe.LEAF_PATH for x in data['files']) or any(x['curated_unit'] == probe.LEAF_PATH for x in data['native_units']):
            raise ValueError('leaf already in manifest')
        files[0]['sha256'] = probe.sha((tree / probe.SOURCE).read_bytes())
        data['files'].append({'destination': probe.LEAF_PATH, 'sha256': probe.sha(probe.LEAF)})
        data['native_units'].append({'curated_unit': probe.LEAF_PATH, 'name': 'state-leaf-10408', 'profile': units[0]['profile']})
        manifest.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        support = tree / 'scripts/source-build-support.py'
        replace(support, old_hash, probe.sha(manifest.read_bytes()))
        replace(support, 'len(files) != 180', 'len(files) != 181')
        replace(support, "len(data['native_units']) != 132", "len(data['native_units']) != 133")
        replace(support, "'src/native/receive/state_leaf_d754_gp.c') else []", "'src/native/receive/state_leaf_d754_gp.c', '" + probe.LEAF_PATH + "') else []")
        aggregate = tree / 'scripts/verify-source-aggregate.py'
        replace(aggregate, 'if len(objects) != 147:', 'if len(objects) != 148:')
        replace(aggregate, "'d754_witness'))", "'d754_witness', 'tsl9_witness_10408'))")
        cmd = [sys.executable, *(['-O'] if sys.flags.optimize else []), '-B', str(aggregate), '--tool-dir', str(a.tool_dir.resolve()), '--out', str(out / 'aggregate'), '--compact-map', '--source-tx']
        r = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
        report['build'] = {'command': cmd, 'returncode': r.returncode, 'stdout': r.stdout, 'stderr': r.stderr}
        report['stage'] = 'build completed' if r.returncode == 0 else 'build failed'
    except Exception as exc:
        report['error'] = repr(exc)
    report['passed'] = False
    report['unimplemented'] = ['seven-leaf audit and object expected guards', 'independent eight-leaf static audit', 'full flags and nonleaf delta guards', 'aggregate negative tests']
    (out / 'failure.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))
    return 1


if __name__ == '__main__':
    sys.exit(main())
