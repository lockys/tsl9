"""Independent GATT ingress model review, host-only readonly replay."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import struct
import subprocess

HERE = Path(__file__).resolve().parent
MODEL = 'experiments/tsl9-v4160-gatt-ingress-model'
RESIDENT = 'apk-analysis/tsl9-v4160-gatt-ingress-2026-10-21/resident-review'
FW_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PINS = {
    'src/gatt_ingress.c': '68e00bb1edb539755eca1197b051613ac338796caa5d2e912e52171fe5c704f3',
    'src/gatt_ingress.h': '988c56ea81fd59f384ca7d0b0559203549a3dc4b3510ef79d225c0f665468c97',
    'tests/test_gatt_ingress.c': '98f52871495247468e79886f9190696225c51336ecf630332ab860b0c5ea40a2',
    'verify.ps1': '788ae36c345b73c8ae3fca333a556c95391f631cd2e1a891b9005ef61d84daff',
    'source-map.json': '8f3cba8adc932fc070e538c21eeed0e74c3f1a08166c6311eb339438603a10f0',
    'README.md': '52226e44b6d0d45782195d493a2fa2ef1efa7cf4180ffbe0fd9c501bcc1076b9',
}
BUILDS = {
    'c': ('48b2d95d42264920be005d6d7577b407-c', 'e558bc3e2318b656d26e38cd9a8deaac5778de59141da5ec6cf8c292f5f49a94', '5a5b6a32238e497bed9b6c63f89e1be14e01e0b954a1e89e6ce544b8281b6fa4'),
    'cpp': ('2e0e3fb5dd14480f9b70f968f3ad2446-cpp', '68bb543a8dfce61d63c6c9345b1ad484b2dbdfd75ad4b82903974c06537b86e5', '89d4976447710e8be0f38a3b253706a3f08959644cf00bd8fbc86ae5db526ba7'),
}
TESTS = dict(passed=True, groups=7, checks=16475, synthetic_backend_only=True)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def encoded(o):
    return (json.dumps(o, sort_keys=True, indent=2, ensure_ascii=True)+'\n').encode()


def report(w):
    m, evidence = w/MODEL, w/RESIDENT
    for n, h in PINS.items(): assert sha(m/n) == h, n
    assert sha(evidence/'review.json') == 'be4a52ac01b6ec791aa9a716e48c19bf4f3e31e8be34f6adc67fa86ce9a536cf'
    assert sha(evidence/'final-audit.json') == '1e43cf92911d32d5e3ed567a36ef60e15d0916c13788d8678a82473cc2bf86a9'
    seal = read(evidence/'final-audit.json')
    assert seal['passed'] and seal['sealed'] and seal['review_sha256'] == sha(evidence/'review.json')
    for row in seal['members']:
        p = evidence/row['path']; assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256']
    fw = w/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    assert sha(fw) == FW_SHA and fw.stat().st_size == 76800
    sm = read(m/'source-map.json')
    assert sm['firmware_sha256'] == FW_SHA and sm['source_base'] == 0x8000 and sm['source_bytes'] == 76800
    assert sm['original_functions'] == [dict(address=0x888c, bytes=458, sha256='c97dedd8eddd8cfb36f97c42047f82105f56ed77473d0edfb3509746ca931ec7', role='888C GATT-like guard and persistent byte parser; original callback ABI unproved')]
    original = read(evidence/'selected-original-rows.json')
    rows = sorted((r for r in original['instructions'] if 0x888c <= r['va'] < 0x8a56), key=lambda r:r['va'])
    cursor, raw = 0x888c, bytearray()
    for row in rows:
        b = bytes.fromhex(row['raw_hex']); assert row['va'] == cursor and len(b) == row['bytes']; raw.extend(b);cursor += len(b)
    with fw.open('rb') as f:
        f.seek(0x888c-0x8000); assert raw == f.read(458)
    assert cursor == 0x8a56 and hashlib.sha256(raw).hexdigest() == sm['original_functions'][0]['sha256']
    truth_cases = 0
    for av, ak, bv, bk in itertools.product(range(2), repeat=4):
        outcomes = {x|y for x in ({av} if ak else {0,1}) for y in ({bv} if bk else {0,1})}
        value, known = av|bv, (av&ak)|(bv&bk)|(ak&bk)
        assert bool(known) == (len(outcomes)==1)
        assert not known or outcomes == {value}
        truth_cases += 1
    assert truth_cases == 16
    assert sm['state_offsets'] == dict(count_u16=138, length_u16=142, state_u8=156, last_clock_u32=160, command_u8=164, checksum_u8=165)
    assert sm['payload_buffer'] == 0x2000b9d8
    receipts, replay = [], {}
    for mode, (build, digest, exe_hash) in BUILDS.items():
        rp = m/'build'/build/'verification.json'; assert sha(rp) == digest
        r = read(rp); assert r['passed'] and r['mode'] == mode and r['tests'] == TESTS
        assert {n.replace('\\','/'):h for n,h in r['source_sha256'].items()} == PINS
        assert r['firmware_sha256'] == FW_SHA
        for k in ['original_executed','emulation','network','hardware','native_bin','OTA_ready']: assert r[k] is False
        exe = rp.parent/'host-ingress-tests.exe'; assert Path(r['executable']) == exe and sha(exe) == r['executable_sha256'] == exe_hash
        b = exe.read_bytes();pe = struct.unpack_from('<I',b,60)[0]
        assert b[:2] == b'MZ' and b[pe:pe+4] == b'PE\0\0' and struct.unpack_from('<H',b,pe+4)[0] == 0x8664
        assert sha(Path(r['compiler'])) == r['compiler_sha256'] == '88c8344236a27a6e727e0a8edc49aaa2690bdc7a9464b9d18cc7abe70a9f1c0d'
        run = subprocess.run([str(exe)],cwd=m,capture_output=True,text=True,timeout=15,check=True)
        assert run.stderr == '' and json.loads(run.stdout) == TESTS
        receipts.append(dict(path=rp.relative_to(w).as_posix(),sha256=digest))
        replay[mode] = dict(executable_sha256=exe_hash,executable_bytes=len(b),PE_machine=0x8664,exit_code=run.returncode,tests=TESTS)
    return dict(
        schema='ID2966-readable-GATT-ingress-model-independent-review-v1', passed=True, blocking_findings=[],
        model_source_sha256=PINS, receipts=receipts, host_replay=replay,
        reviewed_document_hashes={MODEL+'/README.md':PINS['README.md']},
        source_evidence_sha256={RESIDENT+'/review.json':sha(evidence/'review.json'),RESIDENT+'/final-audit.json':sha(evidence/'final-audit.json'),RESIDENT+'/selected-original-rows.json':sha(evidence/'selected-original-rows.json')},
        original_source=dict(firmware_sha256=FW_SHA,address=0x888c,end_exclusive=0x8a56,bytes=458,instruction_rows=len(rows),sha256=hashlib.sha256(raw).hexdigest()),
        independent_OR_known_bit_truth_cases=truth_cases,
        superseded_preparation=[dict(old_README_sha256='136524ef83e867239a4c8bf93d8be94c429a7f9b085c7d8e3d1a64def6df3b60',failure_gate='README source pin changed during initial reviewer report attempt',accepted_review_written=False,reason='Parent corrected unsupported characterization of the synthetic test command; its true router function is not asserted.',new_README_sha256=PINS['README.md'],other_five_source_pins_unchanged=True,old_host_builds_not_final=['3ed74046fcad4c3ebae00ecd6ba4057b-c','1ad62f655944441f95a9daf5d1a92686-cpp'])],
        manual_source_review=[
            dict(file='src/gatt_ingress.c',lines=[22,32],finding='Permission bit32/return8; UUID length/type/handle guards; CCC delegates raw result and offset while replacing sixth argument with1, with no GP requirement on this tail.'),
            dict(file='src/gatt_ingress.c',lines=[33,39],finding='Clock raw result and unsigned now-last threshold299; state reset before last-clock store; zero-length chunks still update timestamp; shared GP state read before current byte.'),
            dict(file='src/gatt_ingress.c',lines=[40,55],finding='Header state/checksum and length writes preserve original ordering; LBU upper byte is known zero for 16bit OR; no invalid-byte retry.'),
            dict(file='src/gatt_ingress.c',lines=[56,75],finding='Counter store precedes payload store and live length read; checksum comparison then live length/command read; router receives current checksum callback context and numeric global buffer; state cleared only after normal router return.'),
            dict(file='src/gatt_ingress.c',lines=[36,78],finding='Low16 index compared to full incoming length; observer operation budget is distinct GI_OBSERVATION_LIMIT with prior effects, not an invented target length guard.'),
        ],
        test_coverage=['attribute/permission/UUID/handle guards','CCC raw return and transfer','one-byte fragments across different contexts and consecutive frames','checksum mismatch and no byte retry','unsigned clock wrap and299/300 threshold','zero-length chunk clock update','1040 length/1039 count limits','live router mutation and post-store live length','unknown permission/GP/clock/command and retained preceding writes','partial-known definite guard mismatch','low16-index observer budget','HALT/TRANSFER at every normal parser operation prefix'],
        limits=dict(formal_equivalence_proved=False,all_possible_inputs_exhaustively_tested=False,original_callback_ABI_proved=False,resident_registration_observed=False,SDK_layout_is_candidate_only=True,whole_router14056_delegated=True,clock81B0_delegated=True,CCC40144_delegated=True,original_time_units_proved=False,observation_budget_is_target_guard=False,shared_state_is_per_connection=False,host_test_execution=True,compiler_rerun=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False),
    )


def main():
    a=argparse.ArgumentParser();a.add_argument('--workspace',type=Path,default=HERE.parents[2]);g=a.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');args=a.parse_args()
    data=encoded(report(args.workspace.resolve(strict=True)));out=HERE/'review.json'
    if args.write:
        assert not (HERE/'final-audit.json').exists(),'sealed scope';out.write_bytes(data)
    else:
        assert out.read_bytes()==data,'review is not byte-exact'
        if (HERE/'final-audit.json').exists():
            s=read(HERE/'final-audit.json');assert s['passed'] and s['sealed'] and s['review_sha256']==sha(out)
            for row in s['members']:
                p=HERE/row['path'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
    print(json.dumps(dict(passed=True,byte_exact=args.check,review_sha256=sha(out),host_replays=2,target_executed=False)))


if __name__=='__main__':main()
