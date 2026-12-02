#!/usr/bin/env python3
"""Offline local identity and diagnostic replay. Never reports acceptance."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
# SHA-256 and Git SHA-1 blob identity, computed on exact bytes; these pins are
# local observations, not a GitHub tree receipt or a publication trust root.
PINS = {
 'src/source-manifest.json': ('30e7076ed9fa896f5745024ab6fa0a9f016124a2dd11ae12fe566e2107f06479','66de11cd6310fb3e08cd1710a5a0f2aac84dc6e6'),
 'src/source-build-manifest.json': ('466883524eca536c88653bce14057ec68c8c94d2c56368e185f1c2116abaf739','a4f5b767f84bcbc3a77297d18276b806c0085285'),
 'src/native/startup/reset_data.c': ('02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec','74cbbaaf5b02c729a1acd82ccad58c56d95c25c5'),
 'experiments/tsl9-runtime-reset-clock/src/reset_data.c': ('02aad93670679ef0c8c472dc998e3d41963ba33d280a5ec6baa336a3173ed1ec','74cbbaaf5b02c729a1acd82ccad58c56d95c25c5'),
 'experiments/v4160-bd5a-symbolic-c/candidate.c': ('bcdd620449f9eda1c88fb32382689ee0265ccbda91bf458348910a6d088d29a7','0d5507f9a660ffb04ef23ea778224010ff6528b2'),
 'experiments/v4160-bd64-symbolic-c/candidate.c': ('9b91d7ec92934269d9a0436d18751fca836501063a3ba75525759adc4a8c4bfd','f21a73487d6b7a60f11e3d5c2599cd22e8c14854'),
 'experiments/v4160-bf13-formal-carrier-link/elf.py': ('64eab54b9a1bc9adc9c9bfc5c47685c61947cd5c5e76401ec58064ccf319d1eb','c191ab22d5cd9e405670aed10c96d254ff29c601'),
 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin': ('0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','e6cd0db8bd7d460a16967a5df9eadb42b04fa00d'),
 'experiments/v4160-bf13-formal-carrier-link/probe.py': ('c2103ea669c88827bb08476feff5b07c75a6f2ee7c0bb66763b3d9efea07705d','7c8e0ea30b714dc259b4bc1a81ee44b987b4ef2c'),
 'experiments/v4160-bf13-formal-carrier-link/test_probe.py': ('a9c70811d9c7732490c8e1692869ce820be9e30a005958f5e86ae1774eb18c76','fac3c2bad4fedf3c02306f7c1304f6086b5f90b4'),
 'experiments/v4160-bf13-formal-carrier-link/test_stale_pyc.py': ('6a24cba13206ba7b0fa729435408972a389625a017f1f4ec9613407f8ecee96d','cc362da430817ef2c0ef018aab2c2c2ce40b97a8'),
}
BASE = 'experiments/v4160-bf13-formal-carrier-link/'
DEST = 'src/native/startup/reset_data.c'
ORIGIN = 'experiments/tsl9-runtime-reset-clock/src/reset_data.c'
COMMON = ['--target=riscv32-unknown-elf','-march=rv32imac_zicsr_zifencei','-mabi=ilp32','-Oz','-mllvm','-enable-machine-outliner=never','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-mno-relax','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror']
FIXED = ['-ffixed-x%d' % i for i in (1,3,4,6,7,8,9,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31)]
PROFILES = {'c': COMMON + ['-x','c','-std=c11'] + FIXED, 'cpp': COMMON + ['-x','c++','-std=c++17','-fno-exceptions'] + FIXED}


def require(value, reason):
    if not value: raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest(), hashlib.sha1(b'blob '+str(len(data)).encode('ascii')+b'\0'+data).hexdigest()


def inputs(root):
    result = {}
    for name, expected in PINS.items():
        try: data = (root/name).read_bytes()
        except OSError as exc: raise ValueError('missing input: '+name) from exc
        require(digest(data) == expected, 'identity: '+name)
        result[name] = data
    return result


def unique(rows, label):
    rows = list(rows)
    require(len(rows) == 1, 'mapping count: '+label)
    return rows[0]


def mappings(data):
    require(data[DEST] == data[ORIGIN], 'origin bytes')
    sm = json.loads(data['src/source-manifest.json'])
    bm = json.loads(data['src/source-build-manifest.json'])
    f = unique((x for x in sm['files'] if x['destination'] == DEST), 'source file')
    require(f['origin'] == ORIGIN and f['replacements'] == [] and f['sha256'] == PINS[DEST][0] and f['origin_sha256'] == PINS[ORIGIN][0], 'source file mapping')
    u = unique((x for x in sm['native_units'] if x['curated_unit'] == DEST), 'source unit')
    require(u['origin_unit'] == ORIGIN and u['origin_unit_sha256'] == PINS[ORIGIN][0] and u['profile'] == 'runtime-reset', 'source unit mapping')
    f = unique((x for x in bm['files'] if x['destination'] == DEST), 'build file')
    require(f['sha256'] == PINS[DEST][0], 'build file mapping')
    u = unique((x for x in bm['native_units'] if x['curated_unit'] == DEST), 'build unit')
    require(u['name'] == 'startup-data' and u['profile'] == 'runtime-reset', 'build unit mapping')
    require(bm['code_profiles']['runtime-reset'] == PROFILES, 'full profile sequence')


def source_module(data, path, name):
    ns = {'__name__': name, '__file__': str(path)}
    exec(compile(data, str(path), 'exec'), ns)
    return ns


def diagnostic(data):
    # Only the exact previously hashed source is executed, never import/pyc.
    # Redirect the prior probe's temporary products into this new experiment.
    old = source_module(data[BASE+'probe.py'], ROOT/BASE/'probe.py', 'pinned_probe')
    old['HERE'] = HERE
    old['ROOT'] = ROOT
    require(old['PINS'] == {k:v[0] for k,v in PINS.items() if k not in (BASE+'probe.py',BASE+'test_probe.py',BASE+'test_stale_pyc.py')}, 'prior dependency set')
    harness = source_module(data[BASE+'test_probe.py'], ROOT/BASE/'test_probe.py', 'pinned_harness')
    require(harness['PROBE_PIN'] == PINS[BASE+'probe.py'][0], 'prior harness identity')
    out = io.StringIO()
    with contextlib.redirect_stdout(out): result = old['main']()
    require(result == 1, 'prior probe must fail closed')
    report = json.loads(out.getvalue())
    harness['check'](report, sys.flags.optimize, old, PROFILES)
    harness['exercise_schema'](report, sys.flags.optimize, old, PROFILES)
    return report


def main():
    require(len(sys.argv) == 1, 'no arguments; no remote evidence supplied')
    data = inputs(ROOT)
    mappings(data)
    report = diagnostic(data)
    print(json.dumps({'status':'INCOMPLETE_FAIL_CLOSED', 'remote_membership':'UNKNOWN: no independently verified pinned GitHub tree receipt', 'clean_replay':'UNKNOWN', 'python_optimize':sys.flags.optimize, 'identities':{n:{'sha256':v[0], 'git_blob_sha1':v[1]} for n,v in PINS.items()}, 'profiles':PROFILES, 'prior_diagnostic':report}, indent=2))
    return 1


if __name__ == '__main__':
    try: sys.exit(main())
    except Exception as exc:
        print('FAIL CLOSED: '+str(exc), file=sys.stderr)
        sys.exit(1)
