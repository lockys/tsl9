"""Pinned OTA model review; --check is host-only, read-only and byte-exact."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess

HERE = Path(__file__).resolve().parent
MODEL = 'experiments/tsl9-v4160-ota-contract-model'
PROTOCOL = 'apk-analysis/tsl9-v4160-ota-route-2026-10-21/protocol-review'
FIRMWARE = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PINS = {
    'src/ota_contract.c': '14b52a0afeee85e02ad507b657739e2fc3aefa0054a46dc1e368b9ab43030a9e',
    'src/ota_contract.h': 'fde8e371eb7e931e74ce33cbb318f2895e74a1bcb1cfbfb47135dcec4d040226',
    'tests/test_ota_contract.c': '4713a16e0228136686fd56ba44b3844e86d859e194bc4a709faf8b5d084896e8',
    'verify.ps1': 'c59384e566f2a16b1758fd3aee7e45629fc16984448c459776fa6a688d8e993a',
    'source-map.json': 'b90f6f2268ba0f8305485b5789215537c7dd4829a1cb3487c0b6f0f57c29177f',
    'README.md': '119d042e6220660c8756ef3695973a38e69d44e7c452e15640973bb185276df9',
}
PROOF_PINS = {
    'review.json': '9a66b861219b9d0b2307f5968bd5e44081e40ccb48600ca397713485145d0564',
    'review-protocol.py': 'a09084d4b93a417ff431a9edfb47b4dfb4d59b2a295d02e065203bb2c5890443',
    'README.md': 'e55effca30d2d4640ed9d58bedf496dfbde6af242d252fce3d32d38c2b54c12f',
    'seal.json': '7ed340ca0354267b421a6a78ca4dca1553d617bec52c7f487f91536b8d449cf3',
}
BUILDS = {
    'c': ('96d8f0ef644641b2b9c0a90ea2d17d75-c', 'bd6e497d6f925a172dbbfd7109cb7588f04d8c4aa500b10b73137d0a121ae0ac', 'd54ddef2dd78b35ca7ff47dc2cf05d957d2cb44b68dd02c9e6a590ae9ea83778'),
    'cpp': ('1283346400e64f7496853b4095e95f25-cpp', '742f875f3fba6c5d859a58ecae52bd58dabcccf3e364ee89bee660631429c710', '5a4b18f8db0adeaf35b57b481f9253ae711efb31d552baa7756f6c4df3d9b4b3'),
}
TESTS = dict(passed=True, groups=6, checks=427249, synthetic_backend_only=True)


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(65536), b''):
            h.update(b)
    return h.hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=True)+'\n').encode()


def report(root):
    m, p = root/MODEL, root/PROTOCOL
    for rel, digest in PINS.items():
        assert sha(m/rel) == digest, ('model pin', rel)
    for rel, digest in PROOF_PINS.items():
        assert sha(p/rel) == digest, ('protocol pin', rel)
    seal = json.loads((p/'seal.json').read_bytes())
    assert seal['sealed'] and seal['passed'] and seal['blocking_findings'] == []
    assert seal['review_sha256'] == PROOF_PINS['review.json']
    for rel, digest in seal['members'].items():
        assert sha(p/rel) == digest
    proof = json.loads((p/'review.json').read_bytes())
    assert proof['passed'] and proof['blocking_findings'] == []
    sm = json.loads((m/'source-map.json').read_bytes())
    assert sm['firmware_sha256'] == FIRMWARE and sm['source_base'] == 0x8000 and sm['source_bytes'] == 76800
    assert sm['original_ABI_proved'] is False and sm['OTA_ready'] is False
    fw = root/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    assert fw.stat().st_size == 76800 and sha(fw) == FIRMWARE
    ranges = []
    with fw.open('rb') as f:
        for mapped in sm['original_functions']:
            ctx, = [c for c in proof['raw_r2_contexts'] if c['start'] == mapped['address']]
            pos = ctx['start']
            raw = bytearray()
            for ins in ctx['instructions']:
                b = bytes.fromhex(ins['bytes'])
                assert ins['addr'] == pos and ins['size'] == len(b)
                raw.extend(b)
                pos += len(b)
            assert pos == ctx['end_exclusive'] == mapped['address']+mapped['bytes']
            assert hashlib.sha256(raw).hexdigest() == mapped['sha256'] == ctx['sha256']
            f.seek(mapped['address']-0x8000)
            assert raw == f.read(mapped['bytes'])
            ranges.append(dict(mapped, instruction_count=len(ctx['instructions'])))
    assert len(ranges) == 3 and sum(r['bytes'] for r in ranges) == 718
    assert sum(r['instruction_count'] for r in ranges) == 242
    receipts, replay = [], {}
    for mode, (build, digest, exe_digest) in BUILDS.items():
        rp = m/'build'/build/'verification.json'
        assert sha(rp) == digest
        receipt = json.loads(rp.read_bytes())
        assert receipt['passed'] and receipt['mode'] == mode and receipt['tests'] == TESTS
        assert {k.replace('\\', '/'): v for k, v in receipt['source_sha256'].items()} == PINS
        assert receipt['firmware_sha256'] == FIRMWARE
        for flag in ['native_bin', 'network', 'hardware', 'emulation', 'original_executed', 'OTA_ready']:
            assert receipt[flag] is False
        exe = rp.parent/'host-contract-tests.exe'
        assert Path(receipt['executable']) == exe
        assert sha(exe) == exe_digest == receipt['executable_sha256']
        b = exe.read_bytes()
        pe = struct.unpack_from('<I', b, 60)[0]
        assert b[:2] == b'MZ' and b[pe:pe+4] == b'PE\0\0'
        assert struct.unpack_from('<H', b, pe+4)[0] == 0x8664
        assert sha(Path(receipt['compiler'])) == receipt['compiler_sha256'] == '88c8344236a27a6e727e0a8edc49aaa2690bdc7a9464b9d18cc7abe70a9f1c0d'
        run = subprocess.run([str(exe)], cwd=m, capture_output=True, text=True, timeout=15, check=True)
        assert run.stderr == '' and json.loads(run.stdout) == TESTS
        receipts.append(dict(path=rp.relative_to(root).as_posix(), sha256=digest))
        replay[mode] = dict(executable_sha256=exe_digest, executable_bytes=len(b), PE_machine=0x8664, exit_code=run.returncode, tests=TESTS)
    return {
        'schema': 'ID2966-readable-OTA-model-independent-review-v1',
        'passed': True, 'blocking_findings': [], 'model_source_sha256': PINS,
        'receipts': receipts, 'host_replay': replay,
        'reviewed_document_hashes': {MODEL+'/README.md': PINS['README.md']},
        'source_evidence_sha256': {PROTOCOL+'/'+k: v for k, v in PROOF_PINS.items()},
        'original_source': dict(firmware_sha256=FIRMWARE, source_base=32768, source_bytes=76800, ranges=ranges, selected_bytes=718, instruction_rows=242),
        'manual_source_review': [
            dict(file='src/ota_contract.c', lines=[6, 24], finding='Explicit backend, conservative partial-known branches, raw zero UID match, numeric context; no original a0 return claimed.'),
            dict(file='src/ota_contract.c', lines=[25, 37], finding='Page1026 response preserves low/high index store order, actual numeric Flash copy, TX then release tail with HALT/TRANSFER effects.'),
            dict(file='src/ota_contract.c', lines=[39, 57], finding='W original unsigned page guard, alignment copy, four delegated9C0A calls, Flash-before-live-source word comparisons, FF mismatch or full echo.'),
            dict(file='src/ota_contract.c', lines=[63, 95], finding='U/S low8 UID length, S saved/live mode distinction; E strict15 mode0/token; R strict16/token without W range guard; original callbacks/numeric schedule inputs.'),
        ],
        'test_coverage': ['W full page echo and FF mismatch', 'original ignored program return and allocation refusal/unknown', 'S saved/live mode mutation', 'E/R strict guards and R28/no-W-bound', 'RFFFF explicit unbacked provider HALT', 'low8 UID request alias with failure; no real authorization', 'unknown GP/active/page/token/allocation and partially-known definite mismatch', 'Flash9D10 provider mutates subsequent9D16 live source', 'pointer wrap only as delegated UID request', 'HALT/TRANSFER at every operation prefix of W/S/E/U/R normal traces including postTX release'],
        'limits': dict(formal_equivalence_proved=False, all_possible_inputs_exhaustively_tested=False, original_ROM_ABI_proved=False, quarter9C0A_primitive_delegated=True, small_reply_view_is_original_stack=False, backend_semantics='explicit synthetic fixtures', parser_registration_transport_not_implemented=True, host_test_execution=True, compiler_rerun=False, target_executed=False, emulation=False, network=False, hardware=False, native_BIN=False, OTA_ready=False),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workspace', type=Path, default=HERE.parents[2])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write', action='store_true')
    g.add_argument('--check', action='store_true')
    args = ap.parse_args()
    expected = encode(report(args.workspace.resolve(strict=True)))
    output = HERE/'review.json'
    if args.write:
        assert not (HERE/'final-audit.json').exists(), 'sealed scope: writes refused'
        output.write_bytes(expected)
    else:
        assert output.read_bytes() == expected, 'review is not byte-exact'
        if (HERE/'final-audit.json').exists():
            seal = json.loads((HERE/'final-audit.json').read_bytes())
            assert seal['passed'] and seal['sealed'] and seal['review_sha256'] == sha(output)
            for row in seal['members']:
                p = HERE/row['path']
                assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256']
    print(json.dumps(dict(passed=True, byte_exact=args.check, review_sha256=sha(output), host_replays=2, target_executed=False)))


if __name__ == '__main__':
    main()
