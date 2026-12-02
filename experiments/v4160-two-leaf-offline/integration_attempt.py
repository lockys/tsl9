#!/usr/bin/env python3
"""Offline, non-promoting reproduction. All writes are in a new temp directory."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments/v4160-two-leaf-offline'))
import triple_aggregate_probe as tr


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    if len(sys.argv) != 2:
        raise SystemExit('usage: python -B integration_attempt.py TOOL_DIR')
    tool = Path(sys.argv[1]).resolve()
    pins = {'clang.exe': '047dfde05acc6fcce5af669e25cd8d40b4f509b8842d151d6d8a43a1c6a35fd6',
            'ld.lld.exe': 'fe7f55c0c78b3d87f33b905a3874e10e872ca7beef53a8199d7ff9ac6641ec3f',
            'llvm-objcopy.exe': 'e5590a8f45e93f322f0829b91dbddb74e8c1eb91436d13161abc773aebf64469'}
    for name, digest in pins.items():
        require(sha((tool / name).read_bytes()) == digest, 'tool pin ' + name)
    source_pins = {
        'src/source-build-manifest.json': '466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739',
        'scripts/source-build-support.py': '50d8e229a2f95128197a9dccd1a04c187ac98a192d911c74e20305d6e1d5fadd',
        'scripts/verify-source-aggregate.py': 'e6fd9bb60f2414fe7a60f25d3e751c0d459978a25487c234b926ce4248674a37',
        'experiments/v4160-two-leaf-offline/triple_aggregate_probe.py': '7da4469b367a01de7b699886e16720e86f900c9ee4ff2e45e7bd412dd754d761',
        'experiments/v4160-two-leaf-offline/dual_owner_probe.py': 'c001a8d7dd3b557f0cd5475576fea8f87b566d3f617d5270a9dc8da651071cf4',
        'experiments/v4160-ab72-offline/candidate.c': '26caae1cea00748d8a7afbef4d06757df41d0a2bf86b8b67c2d096da5aa4c9de',
        'src/native/receive/state_leaf_reads.c': '28678f21b07c71613fe5f7b0f3e4f8a69d2b732a98e98d9d9be125653c2f7487',
        'src/native/receive/feature_state_records.c': '19a1c39ee7831f42960454d02393512520c425ea1ad90f9e08b0f8d4e3b32db3'}
    for name, digest in source_pins.items():
        require(sha((ROOT / name).read_bytes()) == digest, 'source pin ' + name)
    helper = tr.common.survey.load_helper()
    third = helper.snapshot()
    d = tr.d
    require(third['owner'].count(helper.BLOCK) == 1, '105c4 owner anchor')
    require(sha((ROOT / 'experiments/v4160-b3da-offline/candidate.c').read_bytes()) == d.owner.PINS[d.owner.LEAF], 'b3da pin')
    modifications = {
        'src/native/receive/state_leaf_reads.c': d.split_source((ROOT / 'src/native/receive/state_leaf_reads.c').read_bytes()),
        'src/native/receive/feature_state_records.c': third['owner'].replace(helper.BLOCK, b'', 1),
        'src/native/receive/integration_ab72.c': (ROOT / 'experiments/v4160-ab72-offline/candidate.c').read_bytes().replace(b'tsl9_ab72(void)', d.AB_NAME.encode() + b'(void)'),
        'src/native/receive/integration_b3da.c': (ROOT / 'experiments/v4160-b3da-offline/candidate.c').read_bytes().replace(b'tsl9_b3da(void)', d.B_NAME.encode() + b'(void)'),
        'src/native/receive/integration_105c4.c': third['leaf']}
    expected = ['e4d020e6060a35a8401928aa09d96007b3bb811003911efb1b5be4769c5b3ae6', '9078eb7416ee842691b8252179e080194cef32457f9db39527e8ec4a487c376a', '8801aebf32ce2db9f9b41d9e8ee834514fcaed936fde9ddca13b71181779052f', 'ef55279df0269e40939f5f57057c54f060fa94879c68565cd59b160c91c138f4', 'e358a04a1c0d57589107315751ac0daf33cad9c53e104da80a7598da983396ff']
    require([sha(x) for x in modifications.values()] == expected, 'transformed source pins')
    with tempfile.TemporaryDirectory(prefix='tsl9-integration-') as tmp:
        temp = Path(tmp)
        require(not temp.resolve().is_relative_to(ROOT), 'temp must be outside project')
        copy = temp / 'copy'
        copy.mkdir()
        for name in ('src', 'scripts'):
            shutil.copytree(ROOT / name, copy / name)
        for name, data in modifications.items():
            (copy / name).write_bytes(data)
        manifest_path = copy / 'src/source-build-manifest.json'
        manifest = json.loads(manifest_path.read_bytes())
        for item in manifest['files']:
            if item['destination'] in modifications:
                item['sha256'] = sha(modifications[item['destination']])
        for tag in ('ab72', 'b3da', '105c4'):
            name = 'src/native/receive/integration_' + tag + '.c'
            profile = 'leaf-' + tag
            manifest['files'].append({'destination': name, 'sha256': sha(modifications[name])})
            extra = ['-Dleaf=' + tr.THIRD, '-nostdinc'] if tag == '105c4' else ['-fpic', '-nostdinc']
            manifest['code_profiles'][profile] = {k: v + extra for k, v in manifest['code_profiles']['queue-consumer-a0-a5'].items()}
            manifest['native_units'].append({'curated_unit': name, 'name': 'integration-' + tag, 'profile': profile})
        manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
        require(sha(manifest_path.read_bytes()) == '5ef5ac97207bf6aef6357d0970905252462811b6c78333c5969567588d07fdaf', 'new manifest pin')
        support = copy / 'scripts/source-build-support.py'
        text = support.read_text(encoding='utf8').replace(source_pins['src/source-build-manifest.json'], sha(manifest_path.read_bytes())).replace('len(files) != 173', 'len(files) != 176').replace("len(data['native_units']) != 125", "len(data['native_units']) != 128")
        support.write_text(text, encoding='utf8')
        require(sha(support.read_bytes()) == '033fbec0f500ad80d2a9744ea8e001b1b5ede4fb9526095bf903334f32e2e7ea', 'new support pin')
        layout = {'diagnostic_only': True, 'sections': {'.text.tsl9_ab72': '0xab72', '.text.tsl9_b3da': '0xb3da', '.leaf': '0x105c4'}, 'assumed_witnesses': {'tsl9_ab72_data': '0x2000bee7', 'tsl9_b3da_data': '0x2000bef6'}}
        (copy / 'integration-layout.json').write_text(json.dumps(layout, indent=2) + '\n', encoding='utf8')
        for name, root in [('stock', ROOT), ('candidate', copy)]:
            cmd = [sys.executable, '-B', str(root / 'scripts/verify-source-aggregate.py'), '--tool-dir', str(tool), '--out', str(temp / ('out-' + name)), '--compact-map']
            p = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=300)
            print(json.dumps({'case': name, 'exit': p.returncode, 'stdout': p.stdout, 'stderr': p.stderr.replace(str(temp), '<TEMP>').replace(str(ROOT), '<ROOT>')}))
            if name == 'stock':
                require(p.returncode == 0 and json.loads(p.stdout)['passed'], 'stock gate')
            else:
                counts = {mode: len(list((temp / 'out-candidate' / mode).glob('*/unit.o'))) for mode in ('c', 'cpp')}
                print(json.dumps({'candidate_compiled_objects': counts}))
                require(p.returncode != 0 and 'Unexpected source unit count' in p.stderr and counts == {'c': 143, 'cpp': 143}, 'candidate did not reproduce expected failure')
    print('Reproduced the expected failure; integration is NOT approved.')


if __name__ == '__main__':
    main()
