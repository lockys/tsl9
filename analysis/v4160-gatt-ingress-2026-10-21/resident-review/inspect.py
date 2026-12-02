"""Bounded static/header comparison; no target execution or network."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import struct

HERE = Path(__file__).resolve().parent
FW_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
HEADER_SHA = 'fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e'
COPY = 'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/copy-source-proof.json'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_bytes())


def encoded(o):
    return (json.dumps(o, sort_keys=True, indent=2, ensure_ascii=True)+'\n').encode()


def inspect(w):
    fw = w/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
    assert sha(fw) == FW_SHA and fw.stat().st_size == 76800
    raw = fw.read_bytes()
    selected = read(HERE/'selected-original-rows.json')
    assert sha(HERE/'selected-original-rows.json') == 'd0caca1495ec76121ac8e15d8a4ba4c1793bde8ece859790f1cfb87cc8849efd'
    assert selected['source_firmware_sha256'] == FW_SHA
    rows = {}
    for x in selected['instructions']:
        a = x['va']; b = bytes.fromhex(x['raw_hex'])
        assert len(b) == x['bytes'] and b == raw[a-0x8000:a-0x8000+len(b)]
        rows[a] = x
    registration = read(HERE/'registration-raw.json')
    assert sha(HERE/'registration-raw.json') == 'ddf2c1049e495e2a11e0d0eb32607d0430dbeea942c76f6cf95513c994bd0c53'
    for x in registration['instructions']:
        a = x['PC']; b = bytes.fromhex(x['raw_hex'])
        assert b == raw[a-0x8000:a-0x8000+len(b)] and len(b) == x['bytes']
        rows[a] = dict(va=a, disassembly=x['disassembly'], raw_hex=x['raw_hex'], bytes=x['bytes'])
    required = {
        0x888c: 'lbu a6, 8(a1)', 0x8890: 'andi a6, a6, 32',
        0x8898: 'lbu a7, 0(a1)', 0x889c: 'li a6, 2',
        0x88a6: 'lw a6, 4(a1)', 0x88b0: 'lhu a6, 0(a6)',
        0x88c2: 'lw t1, 324(a5)', 0x88c6: 'li a5, 1',
        0x88ce: 'lw a4, 36(a4)', 0x88d8: 'lhu a4, 10(a1)',
        0x88dc: 'lhu a5, 42(gp)', 0x8900: 'mv s3, a0',
        0x8902: 'mv s4, a2', 0x8904: 'mv s2, a3',
        0x8a52: 'li a0, 8', 0x8f5e: 'lui s0, 0x40',
        0x8fb8: 'lw a5, 304(s0)', 0x8fc4: 'li a2, 16',
        0x8fc6: 'li a1, 4', 0x8fc8: 'mv a0, gp',
        0x8fcc: 'jalr a5', 0x155ae: 'li a2, 12',
        0x155b8: 'addi a0, sp, 4', 0x155ba: 'jal ra, 0x19bf0',
    }
    for pc, asm in required.items():
        assert rows[pc]['disassembly'] == asm, (hex(pc), asm)

    def pair(pc):
        high = int.from_bytes(bytes.fromhex(rows[pc]['raw_hex']), 'little')
        low = int.from_bytes(bytes.fromhex(rows[pc+4]['raw_hex']), 'little')
        assert high & 127 == 0x17 and low & 127 == 0x13
        assert (high >> 7)&31 == (low >> 7)&31 == (low >> 15)&31
        imm = low >> 20
        if imm & 0x800: imm -= 4096
        return (pc+(high & 0xfffff000)+imm)&0xffffffff

    assert pair(0x8fbc) == 0x19dfc and pair(0x155b0) == 0x19dd4
    record = raw[0x19dfc-0x8000:0x19e08-0x8000]
    assert struct.unpack('<III', record) == (0, 0x888c, 0)
    header = w/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h'
    manifest = w/'apk-analysis/tsl9-function-hardware/hardware/official-source-manifest.json'
    assert sha(header) == HEADER_SHA
    assert sha(manifest) == '25f730b045cf1d5ce27ee255c5770be87a62c584c39bf779505a9a7f48ffe398'
    source, = [x for x in read(manifest) if x.get('filename') == 'wchble_rom.h']
    assert source['sha256'] == HEADER_SHA
    layout = read(HERE/'layout.json')
    assert layout['passed'] and layout['syntax_only'] and layout['exit_code'] == 0 and layout['compile_time_assertions'] == 22
    assert sha(HERE/'layout-probe.c') == layout['probe_sha256']
    assert sha(Path(layout['command'][0])) == layout['compiler_sha256']
    for n, h in layout['dependency_sha256'].items(): assert sha(Path(n)) == h
    assert (HERE/'layout-probe.c').read_text(encoding='utf-8').count('_Static_assert') == 22

    cp = read(w/COPY)
    assert sha(w/COPY) == '239bc1096bd43554712a6e09d7bb79d47ddd3a07ae5847ebc70fd1b02cc1477c'
    assert cp['helper']['originalVA'] == 0x19bf0 and cp['helper']['bytes'] == 182
    assert hashlib.sha256(raw[0x19bf0-0x8000:0x19ca6-0x8000]).hexdigest() == cp['helper']['sha256']
    # An interval partition derived from the visible branch guards, not CPU stepping.
    partitions = []
    for destination_mod4 in range(4):
        accesses = [(off, 4) for off in (0, 4, 8)] if destination_mod4 == 0 else [(off, 1) for off in range(12)]
        covered = [i for off, width in accesses for i in range(off, off+width)]
        assert covered == list(range(12))
        partitions.append(dict(destination_mod4=destination_mod4, source_reads=[dict(offset=o, width=n) for o, n in accesses], exact_union_bytes=12, unroll36_reached=False))

    receipt = Path(selected['baseline_receipt'])
    assert sha(receipt) == selected['baseline_receipt_sha256'] == 'e6fa3ef7ea0fc3263a4f9c41659a0936cde86f9cc3aadf501c3e1f3b6f523325'
    baseline = read(receipt)
    parser = w/'experiments/tsl9-v4160-startup/verify.py'
    assert sha(parser) == 'f97ce005f70f21b8f485a3191f1f213335664e741e263feedd5435f93919fc84'
    ELF = runpy.run_path(str(parser))['ELF']
    modes = {}
    for mode in ['c', 'cpp']:
        r = baseline['modes'][mode]; obj_path = Path(r['integrated_object'])
        witness_path = receipt.parent/mode/'ADDRESS-WITNESS-ONLY.elf'
        assert sha(obj_path) == r['integrated_sha256'] and sha(witness_path) == r['numeric_witness_sha256']
        obj, witness = ELF(obj_path), ELF(witness_path)
        assert len(r['undefined_symbols']) == 31
        for name in r['undefined_symbols']:
            s = obj.symbol[name]
            assert (s['index'], s['type'], s['size'], s['bind']) == (0, 0, 0, 1)
        overlaps = {}
        for start, end in [(0x19dd4, 0x19de0), (0x19dfc, 0x19e08)]:
            hit = [s['name'] for s in witness.sections if s['flags']&2 and s['address'] < end and start < s['address']+s['size']]
            assert hit == []
            overlaps[hex(start)] = hit
        helper = witness.byname[cp['helper']['section']]
        assert (helper['address'], helper['size'], helper['type'], helper['flags']) == (0x19bf0, 182, 1, 6)
        assert hashlib.sha256(helper['data']).hexdigest() == cp['helper']['sha256']
        modes[mode] = dict(object_sha256=r['integrated_sha256'], witness_sha256=r['numeric_witness_sha256'], allocations=r['allocation_sections'], canonical_UND=31, selected_data_overlaps=overlaps, existing_copy_helper_bytes=182)

    return dict(
        schema='ID2966-GATT-candidate-resident-and-copy12-contract-v1', passed=True, blocking_findings=[],
        source_firmware_sha256=FW_SHA,
        SDK_candidate=dict(header_sha256=HEADER_SHA, version='V1.40', date='2024/01/02', source_url=source['source_url'], commit=source['repository_commit'], layout_assertions=22, attribute_bytes=16, attr_fields=dict(UUID_len=0, UUID_pointer=4, permissions=8, handle=10, value_pointer=12), callbacks_bytes=12, callbacks_fields=dict(read=0, write=4, authorize=8), exact_resident_library_located=False),
        registration=dict(record_address=0x19dfc, record_bytes=12, record_sha256=hashlib.sha256(record).hexdigest(), words=[0, 0x888c, 0], record_materialization_PCs=[0x8fbc, 0x8fc0], slot_load_PC=0x8fb8, nominal_slot=0x40130, call_PC=0x8fcc, raw_arguments=dict(a0='gp', a1=4, a2=16, a3='0x19DFC'), candidate_interpretation='four attributes, encKeySize16, NULL read / write888C / NULL authorize'),
        callback_field_correlations=[dict(raw_PC=0x888c, raw_offset=8, candidate='permissions', mask=32, raw_failure_PC=0x8a52, raw_failure_return=8), dict(raw_PC=0x8898, raw_offset=0, candidate='type.len', raw_required=2), dict(raw_PC=0x88a6, raw_offset=4, candidate='type.uuid', pointed_UUID_read_width=2), dict(raw_PC=0x88d8, raw_offset=10, candidate='handle', compared_to='u16[gp+42]'), dict(raw_PC=0x88ce, raw_offset=36, candidate='attribute[2].type.uuid when attribute array base is gp'), dict(candidate_offset=12, candidate='pValue', observed_read_by_888C=False)],
        CCC_candidate=dict(raw_UUID=0x2902, raw_tail_PC=0x88c8, nominal_slot=0x40144, raw_a5_validCfg=1, candidate='GATTServApp_ProcessCCCWriteReq/JT68'),
        callback_parameter_correlations=dict(a0='saved at8900 as connection/context', a1='attribute-like pointer', a2='saved at8902 as source data pointer', a3='saved at8904 as length', a4='candidate offset; no local normal-path validation proved', a5='candidate method; overwritten to1 on CCC tail'),
        fixed_copy12=dict(caller_entry=0x15584, length_PC=0x155ae, source_HI_PC=0x155b0, source_LOW_PC=0x155b4, destination_PC=0x155b8, call_PC=0x155ba, callee=0x19bf0, source_address=0x19dd4, source_bytes=12, source_end_exclusive=0x19de0, source_sha256=hashlib.sha256(raw[0x19dd4-0x8000:0x19de0-0x8000]).hexdigest(), destination='SP+4', assumptions=['normal observed caller setup reaches this call', 'destination D>=32', 'D+12 has no uint32 wrap', 'source/destination accesses valid and operations return'], partitions=partitions, source_extent_proved_under_assumptions=True, all_arbitrary_incoming_contexts_proved=False, original_C_object_extent_proved=False, physical_SP_or_RAM_proved=False),
        modes=modes,
        source_evidence_sha256={COPY:sha(w/COPY), 'experiments/tsl9-v4160-startup/verify.py':sha(parser), 'apk-analysis/tsl9-function-hardware/hardware/official-source-manifest.json':sha(manifest)},
        limits=dict(original_resident_slot_contents_proved=False, resident_registration_or_callback_invocation_observed=False, original_C_ABI_proved=False, attribute_initial_bytes_or_FFFx_UUID_proved=False, handle_assignment_observed=False, record_lifetime_or_IRQ_order_proved=False, physical_chip_SKU_proved=False, canonical_contracts_closed=0, target_executed=False, emulation=False, network=False, hardware=False, D_modified=False, ROOT_modified=False, native_BIN=False, OTA_ready=False),
    )


def main():
    a = argparse.ArgumentParser(); a.add_argument('--workspace',type=Path,default=HERE.parents[2]);g=a.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');args=a.parse_args()
    data=encoded(inspect(args.workspace.resolve(strict=True)));out=HERE/'review.json'
    if args.write:
        assert not (HERE/'final-audit.json').exists(), 'sealed scope';out.write_bytes(data)
    else:
        assert out.read_bytes()==data, 'not byte-exact'
        if (HERE/'final-audit.json').exists():
            s=read(HERE/'final-audit.json');assert s['passed'] and s['sealed'] and s['review_sha256']==sha(out)
            for r in s['members']:
                p=HERE/r['path'];assert p.stat().st_size==r['bytes'] and sha(p)==r['sha256']
    print(json.dumps(dict(passed=True,byte_exact=args.check,review_sha256=sha(out),target_executed=False)))


if __name__=='__main__':main()
