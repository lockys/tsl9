#!/usr/bin/env python3
"""Reproducible isolated integration attempt; never executes target code."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
p = argparse.ArgumentParser()
p.add_argument('--tool-dir', type=Path, required=True)
p.add_argument('--reference', type=Path, required=True)
p.add_argument('--work', type=Path, required=True, help='new directory inside this experiment')
a = p.parse_args()
work = a.work.resolve()
if work.exists() or work.parent != Path(__file__).resolve().parent:
    raise SystemExit('work must be a new direct child of this experiment')
ref = a.reference.read_bytes()
if len(ref) != 76800 or hashlib.sha256(ref).hexdigest() != SHA:
    raise SystemExit('reference size or SHA-256 mismatch')
work.mkdir(parents=True)
reference = work / 'reference.bin'
with reference.open('xb') as snapshot:
    snapshot.write(ref)
tree = work / 'tree'
shutil.copytree(ROOT / 'src', tree / 'src', ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.bin', '*.elf', '*.o'))
shutil.copytree(ROOT / 'scripts', tree / 'scripts', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
shutil.copytree(ROOT / 'experiments/tsl9-tx-whole-inline', tree / 'experiments/tsl9-tx-whole-inline', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
# Validate the copied tree before changing it; hashes of other inputs are records,
# not authentication of those inputs or of the compiler/toolchain.
guard = subprocess.run(
    [sys.executable, '-B', '-c',
     "import runpy; runpy.run_path('scripts/source-build-support.py')['metadata']()"],
    cwd=tree, capture_output=True, text=True)
if guard.returncode:
    raise SystemExit('copied inventory guard failed: ' + guard.stderr)
paths = [x for base in ('src', 'scripts', 'experiments/tsl9-tx-whole-inline') for x in (tree / base).rglob('*') if x.is_file()]
inventory = {x.relative_to(tree).as_posix(): hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}
(work / 'input-sha256.json').write_text(json.dumps(inventory, indent=2, sort_keys=True), encoding='utf-8')
source = tree / 'src/native/receive/state_leaf_reads.c'
text = source.read_text(encoding='utf-8')
start = text.index('/* Original A968..A976 */')
end = text.index('/* Original A976..A99A */', start)
replacement = '''/* Original A968..A976: isolated pure-C reconstruction. */
#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned char state_byte __attribute__((visibility("hidden")));
#ifdef __cplusplus
}
#endif
ENTRY __attribute__((used,noinline,aligned(2))) unsigned int tsl9_state_leaf_entry_a968(void)
{
    return state_byte != 0;
}

'''
source.write_text(text[:start] + replacement + text[end:], encoding='utf-8')
# Update exactly the modified unit's manifest entry and its pin, in the copy only.
manifest = tree / 'src/source-build-manifest.json'
support = tree / 'scripts/source-build-support.py'
old_manifest_sha = hashlib.sha256(manifest.read_bytes()).hexdigest()
old_source_sha = inventory[source.relative_to(tree).as_posix()]
new_source_sha = hashlib.sha256(source.read_bytes()).hexdigest()
data = json.loads(manifest.read_text(encoding='utf-8'))
entries = [x for x in data['files'] if x['destination'] == 'src/native/receive/state_leaf_reads.c']
if len(entries) != 1 or entries[0]['sha256'] != old_source_sha:
    raise SystemExit('unexpected source manifest entry')
raw = manifest.read_bytes()
if raw.count(old_source_sha.encode()) != 1:
    raise SystemExit('ambiguous source hash in manifest')
manifest.write_bytes(raw.replace(old_source_sha.encode(), new_source_sha.encode()))
new_manifest_sha = hashlib.sha256(manifest.read_bytes()).hexdigest()
raw = support.read_bytes()
if raw.count(old_manifest_sha.encode()) != 1:
    raise SystemExit('unexpected manifest pin')
support.write_bytes(raw.replace(old_manifest_sha.encode(), new_manifest_sha.encode()))
# Synchronize the exact unresolved contract and the diagnostic absolute witness.
aggregate = tree / 'scripts/verify-source-aggregate.py'
raw = aggregate.read_text(encoding='utf-8')
old = "expected = {'tsl9_boot_resident_40000',"
if raw.count(old) != 1:
    raise ValueError('aggregate expected inventory replacement must occur exactly once')
aggregate.write_text(raw.replace(old, "expected = {'state_byte', 'tsl9_boot_resident_40000',"), encoding='utf-8')
layout = tree / 'scripts/build-compact-source-layout.py'
raw = layout.read_text(encoding='utf-8')
old = "witnesses = {'tsl9_boot_resident_40000': 0x40000,"
if raw.count(old) != 1:
    raise ValueError('layout witness replacement must occur exactly once')
raw = raw.replace(old, "witnesses = {'state_byte': 0x2000bed1, 'tsl9_boot_resident_40000': 0x40000,")
# LLD reports this hidden extern with a distinct diagnostic. Require exactly
# that one hidden symbol, then retain the original exact-set comparison.
old = "    missing = set(re.findall(r'undefined symbol: ([^\\r\\n]+)', strict.stderr))"
new = "    errors = [m for line in strict.stderr.splitlines() for m in [re.search(r'\\b(?:fatal(?:\\s+error)?|error|failure)\\b\\s*:(.*)', line, re.IGNORECASE)] if m]\n    if any(not m.group().startswith('error:') or not re.fullmatch(r' undefined (?:hidden )?symbol: [^\\r\\n]+', m.group(1)) for m in errors):\n        raise ValueError('Unexpected linker error')\n    hidden = re.findall(r'undefined hidden symbol: ([^\\r\\n]+)', strict.stderr)\n    if hidden != ['state_byte']:\n        raise ValueError('Unexpected hidden undefined inventory')\n    ordinary = re.findall(r'undefined symbol: ([^\\r\\n]+)', strict.stderr)\n    if len(ordinary) != len(set(ordinary)) or set(ordinary) & set(hidden):\n        raise ValueError('Duplicate undefined symbol diagnostic')\n    missing = set(ordinary) | set(hidden)"
if raw.count(old) != 1:
    raise ValueError('layout diagnostic replacement must occur exactly once')
layout.write_text(raw.replace(old, new), encoding='utf-8')
# Exercise the unmodified validation logic in a fresh process for each case.
def verify():
    return subprocess.run([sys.executable, '-B', '-c',
        "import runpy; runpy.run_path('scripts/source-build-support.py')['metadata']()"],
        cwd=tree, capture_output=True, text=True)
checks = {'copied_guard': True}
updated = verify()
if updated.returncode:
    raise SystemExit('updated inventory guard failed: ' + updated.stderr)
checks['updated_guard'] = True
for name, path, expected in [
    ('source_mutation', source, 'ValueError: Source hash changed: src/native/receive/state_leaf_reads.c'),
    ('manifest_mutation', manifest, 'ValueError: Pinned source build manifest changed'),
]:
    original = path.read_bytes()
    try:
        path.write_bytes(original + b'\n')
        result = verify()
        checks[name] = {'rejected': result.returncode != 0 and expected in result.stderr.splitlines(),
                        'stderr': result.stderr}
    finally:
        path.write_bytes(original)
extra = tree / 'src' / '_probe_inventory_extra.c'
created = False
try:
    with extra.open('x', encoding='utf-8') as f:
        created = True
        f.write('/* inventory negative control */\n')
    result = verify()
    checks['inventory_mutation'] = {
        'rejected': result.returncode != 0 and 'ValueError: Source inventory changed' in result.stderr.splitlines(),
        'stderr': result.stderr}
finally:
    if created:
        extra.unlink(missing_ok=True)
checks['restored_guard'] = verify().returncode == 0
(work / 'guard-checks.json').write_text(json.dumps({'checks': checks,
    'old_source_sha256': old_source_sha, 'new_source_sha256': new_source_sha,
    'old_manifest_sha256': old_manifest_sha, 'new_manifest_sha256': new_manifest_sha}, indent=2), encoding='utf-8')
if not (checks['updated_guard'] and checks['restored_guard'] and
        checks['source_mutation']['rejected'] and checks['manifest_mutation']['rejected'] and
        checks['inventory_mutation']['rejected']):
    raise SystemExit('isolated integrity guard tests failed')
cmd = [sys.executable, '-B', str(tree / 'scripts/build-v4160-original-tx-alternative.py'),
       '--tool-dir', str(a.tool_dir.resolve()), '--reference', str(reference),
       '--out', str(work / 'output')]
result = subprocess.run(cmd, cwd=tree, capture_output=True, text=True)
(work / 'attempt.json').write_text(json.dumps({'command': cmd, 'returncode': result.returncode,
    'stdout': result.stdout, 'stderr': result.stderr, 'reference_sha256': SHA,
    'modified_source_sha256': hashlib.sha256(source.read_bytes()).hexdigest()}, indent=2), encoding='utf-8')
print(json.dumps({'work': str(work), 'returncode': result.returncode, 'stderr': result.stderr}, indent=2))
if result.returncode:
    raise SystemExit(result.returncode)
