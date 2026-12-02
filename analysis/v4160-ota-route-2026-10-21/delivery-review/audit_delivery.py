"""Read-only helper audit. Never calls delivery main or writes destination D."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
SCOPE = 'apk-analysis/tsl9-v4160-ota-route-2026-10-21'
HELPER = 'scripts/deliver-v4160-ota-route.py'
HELPER_SHA = '12e6cf7dcda77b41f2cf3d5f789661b2e99457ab6a0955db7f3042c4674e9536'
BASELINE_SHA = 'c565e7f19146da2f52717cee6f99217d3c4df71223ce2df959d8839a1c1570fb'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def encode(o):
    return (json.dumps(o, sort_keys=True, indent=2)+'\n').encode()


def report(w):
    hp = w/HELPER
    assert sha(hp) == HELPER_SHA
    h = runpy.run_path(str(hp))  # __name__ is not __main__; definitions only.
    assert h['W'] == w and h['PRIOR'].as_posix() == 'analysis/v4160-resident-contracts-2026-10-21'
    assert h['ROOT'].as_posix() == 'experiments/tsl9-v4160-startup'
    assert h['MODEL'].as_posix() == 'experiments/tsl9-v4160-ota-contract-model'
    previous_cwd = Path.cwd()
    try:
        os.chdir(w/SCOPE/'delivery-review')  # Authorized child cwd, not W root.
        model, native, stage, stage_path = h['reviews']()
    finally:
        os.chdir(previous_cwd)
    checked = h['check_native'](w/h['ROOT'], stage_path)
    d, prior = h['D'], h['PRIOR']
    baseline = d/prior/'destination-verification.json'
    assert sha(baseline) == BASELINE_SHA and read(baseline)['passed']
    old = read(d/prior/'delivery.json')
    preimages = {k.replace('\\', '/'): v for k, v in old['guards'].items()}
    preimages.update({k.replace('\\', '/'): v for k, v in old['files'].items()})
    for n in ['delivery.json', 'preimage-guards.json', 'destination-verification.json']:
        preimages[(prior/n).as_posix()] = sha(d/prior/n)
    README = (h['ROOT']/'README.md').as_posix()
    assert README in preimages
    old_readme = preimages[README]
    protected = {n: v for n, v in preimages.items() if n != README}
    h['verify_files'](protected)
    if sha(d/README) != old_readme:
        # After actual delivery the single intentional update has a real backup.
        backup = d/h['REPORT']/'backups/startup-README.before.md'
        assert sha(backup) == old_readme
    assert not d.is_symlink() and not getattr(d, 'is_junction', lambda: False)()
    for p in [w/h['MODEL']/Path(n) for n in model['model_source_sha256']]:
        destination = d/p.relative_to(w)
        assert destination.resolve().is_relative_to(d.resolve())
        if destination.exists():
            assert sha(destination) == sha(p)
    model_folder, native_folder = w/SCOPE/'model-review', w/SCOPE/'integration-review'
    return {
        'schema': 'ID2966-OTA-route-delivery-helper-independent-review-v1',
        'passed': True, 'blocking_findings': [],
        'helper': HELPER, 'helper_sha256': HELPER_SHA,
        'model_review_sha256': sha(model_folder/'review.json'),
        'model_seal_sha256': sha(model_folder/'final-audit.json'),
        'native_review_sha256': sha(native_folder/'review.json'),
        'native_seal_sha256': sha(native_folder/'final-audit.json'),
        'native_receipt': str(stage_path), 'native_receipt_sha256': sha(stage_path),
        'baseline_destination_receipt': str(baseline), 'baseline_destination_receipt_sha256': BASELINE_SHA,
        'readonly_preflight': dict(non_W_cwd_reviews_passed=True, actual_C_CPP_native_checks=checked, baseline_protected_union=len(preimages), retained_non_README_guards=len(protected), README_preimage_sha256=old_readme, all_retained_hashes_match=True),
        'resolved_findings': [
            dict(initial_helper_sha256='7195678197ead8b8c8fbb40d367f116d589e0ab58c41956239cd0e338a04941a', issue='Model receipt paths were W-relative but interpreted against process cwd.', resolution='workspace_path now anchors relative model/native receipt references to W; readonly reviews() passed from the authorized delivery-review child cwd, not W root.'),
            dict(issue='An intermediate native report lacked final seal and helper/document schema fields.', resolution='Final sealed report now provides both nonempty reviewed pin fields and three current artifact-bound certificates; actual helper reviews() accepted them.'),
            dict(issue='Reviewer attempted to select W.parent as cwd; Windows returned WinError5 before helper main.', resolution='No privilege escalation or retry against that directory. The cwd-independence check uses the already authorized review child directory inside W.'),
        ],
        'manual_control_review': [
            'Latest resident-contracts destination receipt is fixed by exact hash, not conditional-runtime and not assumed goal-gates/backup schema.',
            'Complete preimages verified before mutation. README must already be protected; only its exact root-relative path is removed from postguards.',
            'Actual README backup and hash check precede copy. Other existing files may only match exactly; case-folded copy collisions are rejected.',
            'Both independent review seals, six host sources, actual W receipts/executables, three native certificates and current W objects/witnesses are hash-bound before copying.',
            'Fresh D native verification must pass, match reviewed W object/witness hashes and strict31UND; fresh host C/C++ must report six groups427249checks with exact six source pins.',
            'Final destination-verification is written only after both fresh verification layers and repeated guards/files/backup readback. Earlier delivery.json records copied/preflight state only.',
        ],
        'scope': dict(delivery_main_executed=False, D_modified=False, host_compiler_run=False, host_tests_run=False, target_executed=False, emulation=False, network=False, hardware=False, native_BIN=False, OTA_ready=False),
        'limits': 'This is a helper/source/preflight review, not evidence that D delivery or fresh builds have occurred. Those require the separately produced destination-verification receipt.',
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workspace', type=Path, default=HERE.parents[2])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true')
    g.add_argument('--check', action='store_true')
    a = ap.parse_args()
    expected = encode(report(a.workspace.resolve(strict=True)))
    p = HERE/'review.json'
    if a.write:
        assert not (HERE/'final-audit.json').exists(), 'sealed scope'
        p.write_bytes(expected)
    else:
        assert p.read_bytes() == expected, 'review is not byte-exact'
        if (HERE/'final-audit.json').exists():
            seal = read(HERE/'final-audit.json')
            assert seal['passed'] and seal['sealed'] and seal['review_sha256'] == sha(p)
            for row in seal['members']:
                member = HERE/row['path']
                assert member.stat().st_size == row['bytes'] and sha(member) == row['sha256']
    print(json.dumps(dict(passed=True, byte_exact=a.check, review_sha256=sha(p), D_modified=False, delivery_main_executed=False)))


if __name__ == '__main__':
    main()
