"""Bounded host-only model review; --check never writes or compiles."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[2]
MODEL = 'experiments/tsl9-v4160-contract-model'
SCOPE = 'apk-analysis/tsl9-v4160-resident-contracts-2026-10-21'
PINS = {
    'src/flash_contract.c': '84f33520fad4078e97a0eb6a009fa5d5b6d1cfa91fc2a772b2fb9b7950ea8f5f',
    'src/flash_contract.h': '3a23872161e1afbe4ec85e96505aba63bfe997ffcbf6691b6f4b0163165bc61d',
    'tests/test_flash_contract.c': '74788e7c4a42bc028957c8ae64b94187d1065dc84bf8925a91a97b3216ad1d75',
    'verify.ps1': '9f586e02a10803075491c65ea626e4d70012d07ec56b4edabd57aeb1c54e22e1',
    'source-map.json': 'c47790a5de3c49239e71fdc0cf935c913454f19971b5cbbf85cbdaa069650877',
    'README.md': 'f99c932b98c5c38bc0468dd917cbaac1f076a7735db8b034497f84137c5698c0',
}
BUILDS = {
    'c': ('4a02949bb1c54a339ddd6227ba20d11e-c', 'f4ead13b431800ba869e13b0267e454a3a45f2f7a4bf432ca5cf34ee906dec80', '06b0f9b868b46f5493bb6e1b57b46dd9fa07e2dbb1f6c62b21dd6cd0eb0a7f31'),
    'cpp': ('cfe847ba873249d88a6ec82d5bb78657-cpp', '9b552f1ca5cb21ca74dc26f3be21a7043e6901a0faa95c36d19fb6f1f419b8c8', '5c0d2f03b11c2df2db1aae5106aaee52da0c9ed623d3f4504026d2f3ab6c95c7'),
}
TESTS = dict(passed=True, groups=4, checks=60774, synthetic_backend_only=True)
FIRMWARE = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=True) + '\n').encode()


def report(root):
    m = root / MODEL
    for rel, expected in PINS.items():
        assert sha(m / rel) == expected, ('source pin', rel)
    callers = root / SCOPE / 'flash-callers'
    assert sha(callers / 'seal.json') == '4e2f84890434fff9acf884dd226268e591130c9a2ab909193c1a45ff505b63cc'
    seal = json.loads((callers / 'seal.json').read_bytes())
    assert seal['passed'] and seal['sealed']
    for row in seal['members']:
        p = callers / row['path']
        assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256']
    proof = json.loads((callers / 'proof.json').read_bytes())
    assert proof['passed'] and proof['original_firmware_sha256'] == FIRMWARE
    sm = json.loads((m / 'source-map.json').read_bytes())
    assert sm['firmware_sha256'] == FIRMWARE
    assert sm['source_base'] == 0x8000 and sm['source_bytes'] == 76800
    firmware = root / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    assert firmware.stat().st_size == 76800 and sha(firmware) == FIRMWARE
    ranges = []
    original_rows = {}
    for cluster in proof['selected_original_code'].values():
        for ins in cluster:
            if ins['PC'] in original_rows:
                assert original_rows[ins['PC']] == ins
            original_rows[ins['PC']] = ins
    with firmware.open('rb') as f:
        for row in sm['original_functions']:
            addr, size = row['address'], row['bytes']
            original = [original_rows[pc] for pc in sorted(original_rows) if addr <= pc < addr+size]
            next_pc = addr
            raw = bytearray()
            for ins in original:
                b = bytes.fromhex(ins['raw_hex'])
                assert ins['PC'] == next_pc and len(b) == ins['bytes']
                raw.extend(b)
                next_pc += len(b)
            f.seek(addr - 0x8000)
            assert len(raw) == size and bytes(raw) == f.read(size)
            assert hashlib.sha256(raw).hexdigest() == row['sha256']
            ranges.append(row)
    assert len(ranges) == 6 and sum(r['bytes'] for r in ranges) == 294
    assert proof['critical_section']['wrapper_CSR_operations'] == []
    assert proof['critical_section']['timer_CSR_operations'] == []
    assert proof['critical_section']['no_status49_write_in_wrapper']
    c_text = (m / 'src/flash_contract.c').read_text(encoding='utf-8')
    for row in proof['MMIO_operations']:
        assert ('0x' + format(row['PC'], 'x')) in c_text
    receipts, replay = [], {}
    for mode, (build, receipt_hash, exe_hash) in BUILDS.items():
        rp = m / 'build' / build / 'verification.json'
        assert sha(rp) == receipt_hash
        r = json.loads(rp.read_bytes())
        assert r['mode'] == mode and r['passed'] and r['tests'] == TESTS
        assert r['firmware_sha256'] == FIRMWARE
        assert {k.replace('\\', '/'): v for k, v in r['source_sha256'].items()} == PINS
        for flag in ['original_executed', 'native_bin', 'network', 'emulation', 'hardware', 'OTA_ready']:
            assert r[flag] is False
        exe = rp.parent / 'host-contract-tests.exe'
        assert Path(r['executable']) == exe and sha(exe) == exe_hash == r['executable_sha256']
        b = exe.read_bytes()
        pe = struct.unpack_from('<I', b, 60)[0]
        assert b[:2] == b'MZ' and b[pe:pe+4] == b'PE\0\0'
        machine = struct.unpack_from('<H', b, pe+4)[0]
        assert machine == 0x8664
        assert sha(Path(r['compiler'])) == r['compiler_sha256'] == '88c8344236a27a6e727e0a8edc49aaa2690bdc7a9464b9d18cc7abe70a9f1c0d'
        run = subprocess.run([str(exe)], cwd=m, capture_output=True, text=True, timeout=15, check=True)
        assert run.stderr == '' and json.loads(run.stdout) == TESTS
        receipts.append(dict(path=rp.relative_to(root).as_posix(), sha256=receipt_hash))
        replay[mode] = dict(executable_sha256=exe_hash, executable_bytes=len(b), PE_machine=machine, exit_code=run.returncode, tests=TESTS)
    documents = [MODEL + '/README.md', SCOPE + '/README.md', SCOPE + '/NEXT-WORK.md']
    helper = 'scripts/deliver-v4160-resident-contracts.py'
    return {
        'schema': 'ID2966-readable-flash-model-independent-review-v1',
        'passed': True, 'blocking_findings': [], 'model_source_sha256': PINS,
        'receipts': receipts, 'host_replay': replay,
        'reviewed_document_hashes': {rel: sha(root / rel) for rel in documents},
        'reviewed_delivery_helper_hashes': {helper: sha(root / helper)},
        'source_provenance': {'firmware_sha256': FIRMWARE, 'source_base': 32768, 'source_bytes': 76800, 'selected_original_ranges': ranges, 'selected_bytes': 294, 'flash_callers_proof_sha256': sha(callers / 'proof.json'), 'flash_callers_seal_sha256': sha(callers / 'seal.json')},
        'manual_source_review': [
            {'file': 'src/flash_contract.c', 'lines': [7, 33], 'finding': 'Explicit synthetic backend; HALT/TRANSFER retains partial effects. Unknown condition bits stop; host poll budget is not an original bound.'},
            {'file': 'src/flash_contract.c', 'lines': [35, 64], 'finding': 'Original unlock/erase/program/lock MMIO ordering and PCs retained; per-word source read and destination store, 64 words, partial known masks and u32 wrap preserved.'},
            {'file': 'src/flash_contract.c', 'lines': [65, 90], 'finding': '19764 GP+382 u8 scale and timer register sequence retained; 197BE ignores entry a1, aligns a0, uses a2, timer argument1, ordinary zero return. No CSR or status49 steps transplanted.'},
            {'file': 'tests/test_flash_contract.c', 'finding': 'Normal trace; HALT/TRANSFER at each normal operation prefix; unknown status/GP/scale; busy/timer budgets; source unaligned transfer; partial known words; source u32 wrap. C and C++ each 4 groups/60774 checks.'},
        ],
        'limits': {'formal_equivalence_proved': False, 'original_ROM_ABI_proved': False, 'backend_semantics_provided': 'synthetic fixtures only', 'host_test_execution': True, 'compiler_rerun': False, 'target_executed': False, 'emulation': False, 'network': False, 'hardware': False, 'native_BIN': False, 'OTA_ready': False, 'original_poll_termination_proved': False, 'all_possible_inputs_exhaustively_tested': False},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workspace', type=Path, default=DEFAULT_ROOT)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument('--write', action='store_true')
    group.add_argument('--check', action='store_true')
    args = ap.parse_args()
    expected = encoded(report(args.workspace.resolve(strict=True)))
    dest = HERE / 'review.json'
    if args.write:
        assert not (HERE / 'final-audit.json').exists(), 'sealed scope: writes refused'
        dest.write_bytes(expected)
    else:
        assert dest.read_bytes() == expected, 'review is not byte-exact'
        seal_path = HERE / 'final-audit.json'
        if seal_path.exists():
            s = json.loads(seal_path.read_bytes())
            assert s['sealed'] and s['passed'] and s['review_sha256'] == sha(dest)
            for row in s['members']:
                p = HERE / row['path']
                assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256']
    print(json.dumps({'passed': True, 'byte_exact': args.check, 'review_sha256': sha(dest), 'host_replays': 2, 'target_executed': False}))


if __name__ == '__main__':
    main()
