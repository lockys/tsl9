"""Read-only delivery-helper audit. Never calls main, builds, or writes D."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
SCOPE = 'apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21'
HELPER = 'scripts/deliver-v4160-gatt-ingress.py'
HELPER_SHA = 'c09b580675149040a8355defcee61dc7d80a720d8379adc7bca8f3b0175dcfe5'
BASELINE_SHA = 'f2f56e8121712473de0c1debc1a196e2fe2321a1c624711d714dead1406bb140'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def encode(o):
    return (json.dumps(o, sort_keys=True, indent=2)+'\n').encode()


def report(w):
    hp = w/HELPER
    assert sha(hp) == HELPER_SHA
    h = runpy.run_path(str(hp))  # Definitions only; __name__ is not __main__.
    assert h['W'] == w
    assert h['PRIOR'].as_posix() == 'analysis/v4160-ota-route-2026-10-21'
    assert h['ROOT'].as_posix() == 'experiments/tsl9-v4160-startup'
    assert h['MODEL'].as_posix() == 'experiments/tsl9-v4160-gatt-ingress-model'
    previous_cwd = Path.cwd()
    try:
        os.chdir(w/SCOPE/'delivery-review')
        model, native, stage = h['reviews']()
    finally:
        os.chdir(previous_cwd)
    ref = native['receipt']
    stage_path = h['local'](ref['path'] if isinstance(ref, dict) else ref)
    modes = {}
    for row in model['receipts']:
        r = read(h['local'](row['path']))
        assert r['tests'] == dict(passed=True, groups=7, checks=16475, synthetic_backend_only=True)
        assert not any(r[k] for k in ['original_executed', 'emulation', 'network', 'hardware', 'native_bin', 'OTA_ready'])
        modes[r['mode']] = dict(receipt_sha256=row['sha256'], executable_sha256=r['executable_sha256'], tests=r['tests'])
    assert set(modes) == {'c', 'cpp'}
    for mode in ('c', 'cpp'):
        fixed = stage['existing_original_VA_fixed_table_checks'][mode]
        assert fixed == dict(passed=True, original_VA_fixed_entries=7, new_symbolic_entries=5, new_symbolic_records=10, arbitrary_relocation_safe=False)
        assert stage['modes'][mode]['strict_rejected']
    assert stage['original_VA_layout_required'] and not stage['arbitrary_relocation_safe']
    d, prior = h['D'], h['PRIOR']
    baseline = d/prior/'destination-verification.json'
    assert sha(baseline) == BASELINE_SHA and read(baseline)['passed']
    old = read(d/prior/'delivery.json')
    preimages = {k.replace('\\', '/'): v for k, v in old['guards'].items()}
    preimages.update({k.replace('\\', '/'): v for k, v in old['files'].items()})
    assert len(preimages) == 3889
    for n in ['delivery.json', 'preimage-guards.json', 'destination-verification.json']:
        preimages[(prior/n).as_posix()] = sha(d/prior/n)
    assert len(preimages) == 3892
    updated = (h['ROOT']/'README.md').as_posix()
    assert updated in preimages
    old_readme = preimages[updated]
    protected = {n: v for n, v in preimages.items() if n != updated}
    h['verify_files'](protected)
    if sha(d/updated) != old_readme:
        # The sole intentional update must retain the exact real preimage.
        backup = d/h['REPORT']/'backups/startup-README.before.md'
        assert sha(backup) == old_readme
    assert not d.is_symlink() and not getattr(d, 'is_junction', lambda: False)()
    pairs = [(p, d/p.relative_to(w)) for p in sorted((w/h['ROOT']).rglob('*')) if p.is_file() and 'build' not in p.relative_to(w/h['ROOT']).parts]
    pairs += [(w/h['MODEL']/h['rel'](n), d/h['MODEL']/h['rel'](n)) for n in model['model_source_sha256']]
    pairs += [(p, d/h['REPORT']/p.relative_to(w/h['EVIDENCE'])) for p in sorted((w/h['EVIDENCE']).rglob('*')) if p.is_file()]
    assert len({str(q).casefold() for _, q in pairs}) == len(pairs)
    reserved = {h['REPORT']/n for n in ['preimage-guards.json', 'delivery.json', 'destination-verification.json', 'backups/startup-README.before.md']}
    assert not any(q.relative_to(d) in reserved for _, q in pairs)
    for source, destination in pairs:
        assert destination.resolve().is_relative_to(d.resolve())
        if destination.exists() and destination.relative_to(d).as_posix() != updated:
            assert sha(destination) == sha(source)
    model_folder, native_folder = w/SCOPE/'model-review', w/SCOPE/'integration-review'
    return {
        'schema': 'ID2966-GATT-ingress-delivery-helper-independent-review-v1',
        'passed': True, 'blocking_findings': [],
        'helper': HELPER, 'helper_sha256': HELPER_SHA,
        'model_review_sha256': sha(model_folder/'review.json'),
        'model_seal_sha256': sha(model_folder/'final-audit.json'),
        'native_review_sha256': sha(native_folder/'review.json'),
        'native_seal_sha256': sha(native_folder/'final-audit.json'),
        'native_receipt': str(stage_path), 'native_receipt_sha256': sha(stage_path),
        'baseline_destination_receipt': str(baseline), 'baseline_destination_receipt_sha256': BASELINE_SHA,
        'readonly_preflight': dict(non_W_cwd_reviews_passed=True, baseline_protected_union=len(preimages), retained_non_README_guards=len(protected), README_preimage_sha256=old_readme, all_retained_hashes_match=True, only_README_may_change=True, casefold_collisions=False, reserved_metadata_collisions=False),
        'reviewed_host_receipts': modes,
        'actual_native': dict(code_bytes=70446, RO_bytes=3708, allocations=638, relocations=8083, strict_UND_count=31, inherited_relative32_expressions=534, new_relative32_expressions=5, fixed_original_VA_entries=7, arbitrary_relocation_safe=False),
        'manual_control_review': [
            'Exact latest OTA-route D destination receipt is required; all 3892 preimages are verified before mutation.',
            'The protected ROOT README is the only path omitted from postguards. A hash-verified actual preimage backup precedes its update; unrelated existing files must match byte-for-byte.',
            'Both independent seals, six final model sources including README52226, actual host receipts/executables, adapted full native receipt, source pins, three current certificates, object and witness are bound before copy.',
            'Relative receipt paths are explicitly W-relative and reviews() succeeds from an authorized child cwd outside the W root.',
            'The adapted full-stage schema is required. Neither a frozen-entry failure nor a standalone native receipt can satisfy this gate.',
            'Five new table entries retain ten formal ADD32/SUB32 records; seven inherited raw words are explicitly restricted to their original VA layout and checked in both actual numeric witnesses.',
            'Fresh D native verification must pass strict31UND and reproduce the independently reviewed W object/witness hashes and fixed-table checks.',
            'Fresh D C/C++ host verification must report seven groups16475checks, exact six source hashes, actual executable/compiler hashes, and synthetic-only flags.',
            'Final destination-verification is created after both fresh layers and repeated guard/files/backup checks. Earlier delivery.json records copy/preflight state only.',
        ],
        'scope': dict(delivery_main_executed=False, D_modified=False, host_compiler_run=False, host_tests_run=False, target_executed=False, emulation=False, network=False, hardware=False, native_BIN=False, OTA_ready=False),
        'limits': 'This validates helper source and read-only preflight. Actual D copy/fresh builds require a later destination-verification receipt. It proves neither physical BLE/GATT/OTA behavior nor arbitrary relocation of the original-VA fixed table.',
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
