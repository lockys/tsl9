"""Append this offline analysis package to the authorized local project."""
from pathlib import Path
import argparse, hashlib, json, shutil

FILES = ['README.md','completion-ledger.md','audit_transport.py','transport-audit-final.json','deliver.py',
         'apk-review/README.md','apk-review/audit-apk-static.py','apk-review/apk-static-audit.json',
         'receiver-review/README.md','receiver-review/inspect-receiver.py','receiver-review/review.json',
         'receiver-review/inspect-parser.py','receiver-review/parser-review.json']

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def main(project):
    source = Path(__file__).resolve().parent
    project = Path(project).resolve()
    target = project/'analysis/candidate-ota-2026-10-20'
    assert not target.exists(), 'Preserve prior package'
    guards = {'export-manifest.json':'76466902d3d7092657f3edc2a9207f20890770d9cc2c788cd04b74a21efe39e7',
              'verification-r81.json':'b45c1d454a0ccd76efae1a863275e94ed4a71fcee773bc211dab90d543d21a79',
              'candidate-bin/ch32v208-2026-10-20/tsl9-ch32v208-candidate.bin':
              '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'}
    assert all(sha(project/n) == h for n,h in guards.items())
    transport, receiver, parser, apk = (read(source/n) for n in
        ['transport-audit-final.json','receiver-review/review.json','receiver-review/parser-review.json',
         'apk-review/apk-static-audit.json'])
    assert transport['passed'] and receiver['passed'] and parser['passed']
    assert transport['page_count'] == 75 and transport['all_candidate_pages_equal_retained_vendor_pages']
    assert apk['schema'] == 'APK-OTA-complete-source-reference-audit-v1' and apk['extracted_file_count'] == 76
    assert not transport['target_ready'] and not transport['ota_verified'] and not transport['goal_complete']
    records = []
    target.mkdir(parents=True)
    for name in FILES:
        original, copy = source/name,target/name
        copy.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(original,copy)
        assert sha(original) == sha(copy)
        records.append(dict(path=name,bytes=copy.stat().st_size,sha256=sha(copy)))
    assert all(sha(project/n) == h for n,h in guards.items())
    manifest = dict(schema='candidate-OTA-offline-analysis-delivery-v1',passed=True,
        project=str(project),files=records,file_count=len(records),unchanged_identity_guards=guards,
        checks=dict(candidate_vendor_page_identity=True,additive_checksums=True,
                    receiver_numeric_bounds=True,APK_source_reference_inventory=76),
        original_core_or_seals_changed=False,candidate_BIN_changed=False,goal_status='active',
        target_ready=False,ota_verified=False,goal_complete=False,network=False,hardware=False,
        app_or_firmware_executed=False,
        limitations=['Static byte and numeric contract evidence only.',
                     'Requires actual MCU/PCB/crystal identity and compatible ROM/ROOT/Flash evidence.',
                     'UID14 context, device state, GATT binding, programming/reset/functional behavior unverified.',
                     '272-byte lookup tail still absent; no fabricated bytes or alternate model substituted.'])
    (target/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    assert all(sha(target/r['path']) == r['sha256'] and
               (target/r['path']).stat().st_size == r['bytes'] for r in records)
    print(json.dumps(dict(passed=True,files=len(records),report=str(target/'README.md'),
                         manifest_sha256=sha(target/'manifest.json'),target_ready=False,ota_verified=False)))

if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--project',required=True)
    main(p.parse_args().project)
