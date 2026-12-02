"""Guarded local delivery of independently reviewed native/model sources."""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys

W = Path(__file__).resolve().parents[1]
D = Path(r'C:\Users\locky\Documents\projects\re-tsl9')
ROOT = Path('experiments/tsl9-v4160-startup')
MODEL = Path('experiments/tsl9-v4160-reset-contract')
SCOPE = Path('apk-analysis/tsl9-v4160-residual-image-2026-10-21')
REPORT = Path('analysis/v4160-residual-image-2026-10-21')
PRIOR = Path('analysis/v4160-gatt-ingress-2026-10-21')
PWSH = Path(r'C:\Users\locky\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_bytes())
rel = lambda p: Path(str(p).replace('\\', '/'))
local = lambda p: Path(p) if Path(p).is_absolute() else W / rel(p)


def need(ok, message):
    if not ok: raise AssertionError(message)


def verify_destination(rows):
    for n, h in rows.items():
        p = (D / rel(n)).resolve()
        need(p.is_relative_to(D.resolve()) and sha(p) == h, 'Destination drift: ' + n)


def write_new(p, data):
    need(p.resolve().is_relative_to(D.resolve()) and not p.exists(), 'Create-only metadata inside D')
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x', encoding='utf-8', newline='\n') as f: json.dump(data, f, ensure_ascii=False, indent=2); f.write('\n')
    need(read(p) == data, 'Metadata readback')


def sealed_review(folder):
    r = read(folder / 'review.json'); seal = read(folder / 'final-audit.json')
    need(r['passed'] and not r['blocking_findings'] and seal['passed'] and seal['sealed'], 'Sealed independent PASS')
    need(seal['review_sha256'] == sha(folder / 'review.json'), 'Review pin')
    for row in seal['members']:
        p = (folder / rel(row['path'])).resolve()
        need(p.is_relative_to(folder.resolve()) and p.stat().st_size == row['bytes'] and sha(p) == row['sha256'], 'Review sealed member')
    return r


def reviews():
    model = sealed_review(W / SCOPE / 'reset-model-review')
    native = sealed_review(W / SCOPE / 'integration-review')
    need(len(model['model_source_sha256']) == 6 and len(model['receipts']) == 2, 'Six model sources/two receipts')
    expected = {rel(n).as_posix(): h for n, h in model['model_source_sha256'].items()}
    for n, h in expected.items(): need(sha(W / MODEL / n) == h, 'Reviewed model source')
    modes = set()
    for row in model['receipts']:
        p = local(row['path']); r = read(p); modes.add(r['mode'])
        need(sha(p) == row['sha256'] and r['passed'] and sha(Path(r['executable'])) == r['executable_sha256'], 'Actual reviewed host receipt/EXE')
        need({rel(n).as_posix(): h for n, h in r['source_sha256'].items()} == expected, 'Reviewed host source pins')
        need(r['tests'] == dict(passed=True, groups=5, checks=459392, synthetic_backend_only=True), 'Reviewed host test scope')
    need(modes == {'c', 'cpp'}, 'Both host languages')
    ref = native['receipt']; p = local(ref['path']); stage = read(p)
    need(sha(p) == ref['sha256'] and stage['passed'] and stage['schema'] == 'ID2966-gatt-ingress-adapted-extension-report-v1', 'Actual current adapted native receipt')
    need(stage['extension_name'] == 'residual-callbacks-original-VA-storage-with-ROM-and-callback-contracts-open', 'Current full stage identity')
    need(sha(local(stage['underlying_report'])) == stage['underlying_report_sha256'], 'Underlying native report')
    need(sha(W / ROOT / 'verify-gatt-ingress-extension.py') == stage['verification_adapter']['sha256'], 'Actual adapter source identity')
    for n, h in stage['source_files'].items(): need(sha(W / ROOT / rel(n)) == h, 'Current native source pin')
    for group in ['reviewed_document_hashes', 'reviewed_delivery_helper_hashes']:
        need(bool(native[group]), 'Explicit reviewed document/helper pins')
        for n, h in native[group].items(): need(sha(W / rel(n)) == h, 'Reviewed document/helper drift')
    certificates = [native[k] for k in ['current_anchor_ingress', 'local_read_domains', 'conditional_gatt_ingress']]
    for certificate in certificates:
        need(certificate['passed'] and certificate['known_guard_bypass'] == [] and certificate['allocation_sections'] == 640, 'Current whole-code guard certificate')
    for mode in ('c', 'cpp'):
        row = stage['modes'][mode]
        need((row['code_bytes'], row['RO_bytes'], row['allocation_sections'], row['relocations'], len(row['undefined_symbols'])) == (70764, 3708, 640, 8107, 31), 'Reviewed native scope')
        need(row['strict_rejected'] and sha(Path(row['integrated_object'])) == row['integrated_sha256'] and sha(p.parent / mode / 'ADDRESS-WITNESS-ONLY.elf') == row['numeric_witness_sha256'], 'Actual native object/witness')
        for certificate in certificates:
            need(certificate['integrated_object_sha256'] == row['integrated_sha256'] and certificate['numeric_witness_sha256'] == row['numeric_witness_sha256'], 'Certificate binds actual current artifacts')
        need(stage['existing_original_VA_fixed_table_checks'][mode]['passed'] and not stage['existing_original_VA_fixed_table_checks'][mode]['arbitrary_relocation_safe'], 'Fixed original-VA table remains restricted')
    return model, native, stage


def main():
    model, native, stage = reviews()
    need(not (D / REPORT).exists() and not (D / MODEL).exists(), 'New delivery and new model only')
    previous = read(D / PRIOR / 'delivery.json'); old_final = D / PRIOR / 'destination-verification.json'
    need(sha(old_final) == '99d0005e749b6067446c58cc698b9a7cf0775f9c17dd68f98dcb6facbec44ca1' and read(old_final)['passed'], 'Latest D baseline verified')
    preimages = {rel(n).as_posix(): h for n, h in previous['guards'].items()}
    preimages.update({rel(n).as_posix(): h for n, h in previous['files'].items()})
    for n in ['delivery.json', 'preimage-guards.json', 'destination-verification.json']: preimages[(PRIOR / n).as_posix()] = sha(D / PRIOR / n)
    verify_destination(preimages)
    updated = (ROOT / 'README.md').as_posix(); need(updated in preimages, 'Existing README preimage')
    guards = {n: h for n, h in preimages.items() if n != updated}; old_readme = preimages[updated]
    pairs = [(p, D / p.relative_to(W)) for p in sorted((W / ROOT).rglob('*')) if p.is_file() and 'build' not in p.relative_to(W / ROOT).parts]
    pairs += [(W / MODEL / rel(n), D / MODEL / rel(n)) for n in model['model_source_sha256']]
    pairs += [(p, D / REPORT / p.relative_to(W / SCOPE)) for p in sorted((W / SCOPE).rglob('*')) if p.is_file()]
    for n in ['stage-v4160-residual-callbacks.py', 'deliver-v4160-residual-callbacks.py']:
        pairs.append((W / 'scripts' / n, D / REPORT / 'delivery-tools' / n))
    need(len({str(q).lower() for _, q in pairs}) == len(pairs), 'No destination collision')
    for p, q in pairs:
        need(q.resolve().is_relative_to(D.resolve()), 'Inside authorized D')
        need(not q.exists() or q.relative_to(D).as_posix() == updated or sha(q) == sha(p), 'No unrelated overwrite')
    write_new(D / REPORT / 'preimage-guards.json', preimages)
    backup = D / REPORT / 'backups/startup-README.before.md'; backup.parent.mkdir(parents=True, exist_ok=True)
    need(not backup.exists(), 'Create-only backup'); shutil.copyfile(D / ROOT / 'README.md', backup)
    need(sha(backup) == old_readme, 'Backup precedes intentional update')
    files = {backup.relative_to(D).as_posix(): sha(backup)}
    for p, q in pairs:
        q.parent.mkdir(parents=True, exist_ok=True)
        if not q.exists() or q.relative_to(D).as_posix() == updated: shutil.copyfile(p, q)
        need(sha(p) == sha(q), 'Copied source readback'); files[q.relative_to(D).as_posix()] = sha(q)
    verify_destination(guards); verify_destination(files)
    write_new(D / REPORT / 'delivery.json', dict(passed=True, guards=guards, preimages=preimages, files=files, intentional_update=updated, README_backup_sha256=old_readme, model_review_sha256=sha(W / SCOPE / 'reset-model-review/review.json'), native_review_sha256=sha(W / SCOPE / 'integration-review/review.json'), native_bin=False, OTA_ready=False))
    command = [sys.executable, '-X', 'utf8', '-B', str(D / ROOT / 'verify-gatt-ingress-extension.py'), '--spec', str(D / ROOT / 'evidence/residual-callbacks-integration.json')]
    result = subprocess.run(command, cwd=D / ROOT, capture_output=True, timeout=600)
    need(result.returncode == 0, 'Fresh D native verification: ' + result.stderr.decode('utf-8', 'replace')[-1600:])
    summary = json.loads(result.stdout.decode().strip()); receipt = Path(summary['receipt']); fresh = read(receipt)
    need(summary['passed'] and fresh['passed'] and sha(local(fresh['underlying_report'])) == fresh['underlying_report_sha256'], 'Fresh D native report')
    for n, h in fresh['source_files'].items(): need(sha(D / ROOT / rel(n)) == h, 'Fresh D native source pins')
    for mode in ('c', 'cpp'):
        row = fresh['modes'][mode]
        need((row['code_bytes'], row['RO_bytes'], row['allocation_sections'], row['relocations'], len(row['undefined_symbols'])) == (70764, 3708, 640, 8107, 31) and row['strict_rejected'], 'Fresh D scope')
        for key in ['integrated_sha256', 'numeric_witness_sha256']: need(row[key] == stage['modes'][mode][key], 'D native artifact equals reviewed W')
        need(sha(Path(row['integrated_object'])) == row['integrated_sha256'] and sha(receipt.parent / mode / 'ADDRESS-WITNESS-ONLY.elf') == row['numeric_witness_sha256'], 'Actual D artifact bytes')
        need(fresh['existing_original_VA_fixed_table_checks'][mode] == stage['existing_original_VA_fixed_table_checks'][mode], 'D fixed-table evidence')
    host = {}
    for mode in ('c', 'cpp'):
        command = [str(PWSH), '-NoProfile', '-File', str(D / MODEL / 'verify.ps1')] + (['-Cpp'] if mode == 'cpp' else [])
        result = subprocess.run(command, cwd=D / MODEL, capture_output=True, timeout=180)
        need(result.returncode == 0, 'Fresh D reset tests: ' + result.stderr.decode('utf-8', 'replace')[-1000:])
        rows = [json.loads(s[len('RESET_RESULT '):]) for s in result.stdout.decode('utf-8', 'replace').splitlines() if s.startswith('RESET_RESULT ')]
        need(len(rows) == 1, 'One actual host result'); row = rows[0]; p = Path(row['executable']).parent / 'verification.json'
        need(read(p) == row and row['passed'] and row['mode'] == mode and row['tests'] == dict(passed=True, groups=5, checks=459392, synthetic_backend_only=True), 'Fresh D host scope')
        need({rel(n).as_posix(): h for n, h in row['source_sha256'].items()} == {rel(n).as_posix(): h for n, h in model['model_source_sha256'].items()}, 'Fresh D reviewed model pins')
        need(sha(Path(row['executable'])) == row['executable_sha256'] and sha(Path(row['compiler'])) == row['compiler_sha256'], 'Actual D host EXE/compiler')
        need(not any(row[k] for k in ['original_executed', 'emulation', 'network', 'hardware', 'native_bin', 'OTA_ready']), 'Host semantic only')
        host[mode] = dict(path=str(p), sha256=sha(p), executable_sha256=row['executable_sha256'], tests=row['tests'])
    verify_destination(guards); verify_destination(files); need(sha(backup) == old_readme, 'Backup retained')
    final = dict(passed=True, protected_files=len(guards), delivered_files=len(files), protected_unchanged=True, intentional_update=updated, README_backup_sha256=old_readme, fresh_native_receipt=str(receipt), fresh_native_receipt_sha256=sha(receipt), merged_sha256=fresh['modes']['c']['integrated_sha256'], witness_sha256=fresh['modes']['c']['numeric_witness_sha256'], host_verification=host, code_bytes=70764, RO_bytes=3708, allocations=640, relocations=8107, relative32_expressions=539, original_VA_fixed_entries=7, module_providers=len(fresh['new_providers']), code_views=len(fresh['existing_code_views']), strict_UND_count=31, original_executed=False, emulation=False, network=False, hardware=False, native_bin=False, OTA_ready=False)
    target = D / REPORT / 'destination-verification.json'; write_new(target, final)
    print(json.dumps(dict(passed=True, report=str(target), sha256=sha(target), protected=len(guards), delivered=len(files), native_bin=False, OTA_ready=False)))


if __name__ == '__main__': main()
