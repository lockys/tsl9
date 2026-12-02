"""Selected BOOT/Runtime software-shape facts; no packet, target or network I/O."""
import argparse
import hashlib
import json
import runpy
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
ARCHIVE = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20'
BOOT = ARCHIVE / 'BINs/ID-2580-V1.0.00-decoded.bin'
RUNTIME = ARCHIVE / 'BINs/ID-2966-V4.1.60-decoded.bin'
API = W / 'apk-analysis/tsl9-server-current'
PRIOR = W / 'apk-analysis/tsl9-ota-image-contract-2026-10-21/boot-contract'
APK = W / 'experiments/tsl9-apk-ota-contract'
OLD_MODEL = W / 'experiments/tsl9-contract-model'
NEW_MODEL = W / 'experiments/tsl9-v4160-ota-contract-model'
FLAT_RECEIPT = W / 'experiments/tsl9-v4160-startup/build/image-fidelity-999d8125159a4d80bd6df9153f267002/verification.json'
DECODER = W / 'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/gap-code/check-gap.py'
SHA = lambda b: hashlib.sha256(b).hexdigest()
LOAD = lambda p: json.loads(Path(p).read_bytes())
ENC = lambda j: (json.dumps(j, indent=2, ensure_ascii=False) + '\n').encode()
REL = lambda p: Path(p).resolve().relative_to(W).as_posix()
SX = lambda v, n: v - (1 << n) if v & (1 << (n - 1)) else v


def u(raw, pc, n=4):
    return int.from_bytes(raw[pc - 0x1000:pc - 0x1000 + n], 'little')


def imm(raw, pc):
    x = u(raw, pc)
    assert x & 127 == 0x13
    return SX(x >> 20, 12)


def cli(raw, pc):
    x = u(raw, pc, 2)
    assert x & 0xE003 == 0x4001
    return SX(((x >> 12) & 1) * 32 + ((x >> 2) & 31), 6)


def branch(raw, pc):
    x = u(raw, pc)
    assert x & 127 == 0x63
    d = ((x >> 31) & 1) << 12 | ((x >> 25) & 63) << 5 | ((x >> 8) & 15) << 1 | ((x >> 7) & 1) << 11
    return ((x >> 12) & 7, (x >> 15) & 31, (x >> 20) & 31, pc + SX(d, 13))


def guards(raw):
    assert imm(raw, 0x2208) == 1026
    assert branch(raw, 0x220C) == (1, 13, 15, 0x21E2)
    assert branch(raw, 0x2240) == (6, 15, 14, 0x21E2)
    assert cli(raw, 0x22E6) == 1 and branch(raw, 0x22E8) == (1, 15, 14, 0x2312)
    assert cli(raw, 0x1C82) == cli(raw, 0x1C96) == 14 and branch(raw, 0x1C84) == (1, 11, 15, 0x1CC0)
    assert cli(raw, 0x1CB2) == 0 and cli(raw, 0x1CBC) == cli(raw, 0x1CC0) == 1
    assert imm(raw, 0x25F8) == 0x6F and imm(raw, 0x3068) == 256
    x = u(raw, 0x231E)
    assert (x & 127, (x >> 12) & 7, (x >> 15) & 31, x >> 20) == (3, 4, 3, 139)
    assert cli(raw, 0x2326) == 0 and imm(raw, 0x2328) == 200
    return True


def read_api(kind, expected_payload):
    response_files = sorted(API.glob(kind + '-response-*.json'))
    pages = []; metadata = None; source_files = []
    for p in response_files:
        j = LOAD(p); start = int(p.stem.rsplit('-', 1)[1])
        assert j['success'] is True and start == len(pages)
        current = {k: j[k] for k in ('PageCount', 'BytesCount', 'PackSize')}
        assert all(type(v) is int and v > 0 for v in current.values())
        assert metadata is None or current == metadata
        metadata = current
        assert len(j['hex']) == len(j['CheckCode']) > 0
        if 'PageSize' in j:
            assert j['PageSize'] == j['PackSize']
        for h, code in zip(j['hex'], j['CheckCode']):
            assert isinstance(h, str) and len(h) % 2 == 0 and all(x in '0123456789abcdefABCDEF' for x in h)
            data = bytes.fromhex(h)
            assert len(data) == j['PackSize'] == 1026 and int.from_bytes(data[:2], 'big') == len(pages)
            assert type(code) is int and (sum(data) & 65535) == code
            pages.append(data)
        source_files.append(dict(path=REL(p), bytes=p.stat().st_size, sha256=SHA(p.read_bytes()),
                                 first_page=start, entries=len(j['hex']), PageSize_present='PageSize' in j))
    transport = b''.join(pages); payload = b''.join(page[2:] for page in pages)
    assert metadata['PageCount'] == len(pages) and metadata['BytesCount'] == len(transport) == 1026 * len(pages)
    assert payload == expected_payload
    return dict(kind=kind, **metadata, PageSize_is_not_a_returned_key=all(not r['PageSize_present'] for r in source_files),
                payload_bytes=len(payload), payload_sha256=SHA(payload), transport_bytes=len(transport),
                transport_sha256=SHA(transport), all_page_ordinals_BE16_valid=True, all_sum16_CheckCodes_valid=True,
                checksum_is_authentication_or_signature=False, source_files=source_files)


def derive():
    boot = BOOT.read_bytes(); app = RUNTIME.read_bytes()
    assert len(boot) == 12288 and SHA(boot) == '650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb'
    assert boot == (API / 'TSL9-boot-api-payload.bin').read_bytes()
    assert len(app) == 76800 and SHA(app) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert SHA(FLAT_RECEIPT.read_bytes()) == '2e6585594c1b02de058e2fbb5838f591a5915efed7bc461b9083e99a2e97b8bd'
    flat_receipt = LOAD(FLAT_RECEIPT)
    flat_artifacts = []
    for mode in ('c', 'cpp'):
        p = Path(flat_receipt['modes'][mode]['flat_fixture'])
        assert p.read_bytes() == app
        flat_artifacts.append(dict(mode=mode, path=REL(p), bytes=len(app), sha256=SHA(p.read_bytes())))
    assert SHA(DECODER.read_bytes()) == '124f2676dbec9084a4ab8ad00ec583842e4e7d16b8418ed8b5d37f3a08fd92a0'
    direct = runpy.run_path(str(DECODER), run_name='control_fields_only')['direct']
    prior_seal = LOAD(PRIOR / 'seal.json')
    assert SHA((PRIOR / 'seal.json').read_bytes()) == '1252de8f251635284f0c9cd1476baad228ea24e1f69da6d7ae65e1d86e94c79b'
    assert prior_seal['passed']
    for row in prior_seal['members']:
        p = PRIOR / row['path']; assert p.stat().st_size == row['bytes'] and SHA(p.read_bytes()) == row['sha256']
    prior = LOAD(PRIOR / 'review.json')
    ops = {}
    for row in prior['source_instruction_rows']:
        pc = row['addr']; rb = bytes.fromhex(row['bytes'])
        assert boot[pc - 0x1000:pc - 0x1000 + len(rb)] == rb and row['size'] == len(rb)
        ops[pc] = row
    for p in sorted(HERE.glob('*.json')):
        if p.name not in ('identity.json', 'response-wrappers.json', 'flash-wrapper.json'):
            continue
        rows = LOAD(p); nextpc = rows[0]['addr']
        for row in rows:
            pc = row['addr']; rb = bytes.fromhex(row['bytes'])
            assert pc == nextpc and rb == boot[pc - 0x1000:pc - 0x1000 + len(rb)] and len(rb) == row['size']
            assert len(rb) == (4 if rb[0] & 3 == 3 else 2)
            if pc in ops:
                assert ops[pc]['bytes'] == row['bytes']
            ops[pc] = row; nextpc += len(rb)
    guards(boot)
    assert direct(0x1000, 4, u(boot, 0x1000))[1] == 0x2BD8
    assert struct.unpack_from('<I', boot, 0x38)[0] == 0x1000
    assert direct(0x22DA, 2, u(boot, 0x22DA, 2))[1] == direct(0x22AC, 2, u(boot, 0x22AC, 2))[1] == 0x1C82
    assert direct(0x2272, 2, u(boot, 0x2272, 2))[1] == 0x20E6
    base = (((u(boot, 0x222A) & 0xFFFFF000) + imm(boot, 0x222E)) << 10) & 0xFFFFFFFF
    bias = u(boot, 0x2218) & 0xFFFFF000
    h = u(boot, 0x2238, 2)
    limit = (SX(((h >> 12) & 1) * 32 + ((h >> 2) & 31), 6) << 12) + imm(boot, 0x223C)
    accepted = [i for i in range(65536) if (((base + i * 1024 + bias) & 0xFFFFFFFF) <= limit)]
    assert base == 0x08008000 and limit == 0x17F00 and accepted == list(range(96))
    assert len(app) % 1024 == 0 and len(app) // 1024 == 75 and app[0] == 0x6F
    candidate_pages = [dict(page=i, payload_file_offset=i * 1024, payload_bytes=1024,
                            modeled_Flash_address=base + i * 1024, receiver_page_guard=True,
                            payload_sha256=SHA(app[i * 1024:(i + 1) * 1024])) for i in range(75)]
    # Verify selected identity and source extents without reading any device identifier.
    identities = []
    catalog = LOAD(ARCHIVE / 'catalog.json')
    for identifier in (2580, 2966):
        row = next(x for x in catalog['images'] if x['FirmwareID'] == identifier)
        info = next(v for k, v in row['files'].items() if k.endswith('-decoded.bin'))
        p = ARCHIVE / info['path']
        assert p.stat().st_size == info['bytes'] and SHA(p.read_bytes()) == info['sha256']
        identities.append(dict(catalogID=identifier, label=row['server_version_label'], path=REL(p),
                               bytes=p.stat().st_size, sha256=SHA(p.read_bytes()),
                               installed_identity_or_hardware_applicability_proved=False))
    old_api_payload = (API / 'TSL9-runtime-api-payload.bin').read_bytes()
    assert SHA(old_api_payload) == '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
    api_rows = [read_api('boot', boot), read_api('runtime', old_api_payload)]
    legacy2966 = ARCHIVE / 'evidence/ID-2966-V4.1.60/http-response.txt'
    try:
        json.loads(legacy2966.read_bytes())
    except json.JSONDecodeError:
        legacy_is_page_json = False
    else:
        raise AssertionError('unexpected new JSON carrier; review its metadata explicitly')
    critical = [0x2202, 0x2208, 0x220C, 0x2210, 0x2214, 0x2218, 0x222A, 0x222E, 0x2238, 0x223C, 0x2240,
                0x2250, 0x225E, 0x2272, 0x2282, 0x2288, 0x228A, 0x2294, 0x2296,
                0x22A0, 0x22A8, 0x22AE, 0x22CE, 0x22D2, 0x22DA, 0x22E0, 0x22E2, 0x22E6, 0x22E8,
                0x22EC, 0x22F4, 0x2312, 0x2318, 0x231E, 0x2326, 0x2328, 0x2336, 0x2352, 0x2354,
                0x1C82, 0x1C84, 0x1C96, 0x1C9C, 0x1CA4, 0x1CA8, 0x1CB2, 0x1CBC,
                0x20F6, 0x2102, 0x2108, 0x2110, 0x2118, 0x304C, 0x3068, 0x25F4, 0x25F8, 0x25FC]
    mutants = []
    for name, pc, value, width in [
        ('W_n1025', 0x2208, u(boot, 0x2208) ^ 0x00300000, 4),
        ('W_signed_guard', 0x2240, u(boot, 0x2240) ^ 0x2000, 4),
        ('S_mode0', 0x22E6, u(boot, 0x22E6, 2) ^ 4, 2),
        ('UID_length13', 0x1C82, u(boot, 0x1C82, 2) ^ 12, 2),
        ('UID_success_result1', 0x1CB2, u(boot, 0x1CB2, 2) ^ 4, 2),
        ('APP_firstbyte7F', 0x25F8, u(boot, 0x25F8) ^ 0x01000000, 4),
        ('program128', 0x3068, u(boot, 0x3068) ^ 0x18000000, 4),
        ('E_active_different_offset', 0x231E, u(boot, 0x231E) ^ 0x00100000, 4),
    ]:
        data = bytearray(boot); data[pc - 0x1000:pc - 0x1000 + width] = value.to_bytes(width, 'little')
        try:
            guards(data)
        except AssertionError:
            mutants.append(dict(case=name, PC=pc, mutated_raw_hex=value.to_bytes(width, 'little').hex(),
                                rejected=True, gate='raw operand facts; no whole-file hash gate'))
        else:
            raise AssertionError('accepted raw-field counterexample ' + name)
    requested = [(0x1C4A, 122, 'identity-builder-and-comparator'), (0x21BE, 414, 'selected-BOOT-GATT-command'),
                 (0x20E6, 64, 'BOOT-quarter-page-wrapper'), (0x2AA0, 48, 'BOOT-response-wrapper'),
                 (0x2AD0, 142, 'generic-GATT-dispatch'), (0x3044, 100, 'program256-worker'),
                 (0x2542, 216, 'startup-APP-byte-policy')]
    spans = [dict(originalVA=a, bytes=n, source_file_offset=a - 0x1000,
                  sha256=SHA(boot[a - 0x1000:a - 0x1000 + n]), role=role) for a, n, role in requested]
    files = [BOOT, RUNTIME, ARCHIVE / 'catalog.json', API / 'TSL9-boot-api-payload.bin', API / 'TSL9-runtime-api-payload.bin',
             PRIOR / 'seal.json', PRIOR / 'review.json', PRIOR / 'README.md', FLAT_RECEIPT, DECODER,
             APK / 'source-map.json', APK / 'src/apk_ota.c', APK / 'src/apk_ota.h', APK / 'README.md',
             OLD_MODEL / 'src/model.c', OLD_MODEL / 'src/flash_page.c', OLD_MODEL / 'src/boot_startup.c', OLD_MODEL / 'fixtures/evidence.json',
             NEW_MODEL / 'source-map.json', NEW_MODEL / 'README.md', NEW_MODEL / 'src/ota_contract.c', legacy2966]
    files += sorted(API.glob('*-response-*.json')) + [HERE / n for n in ('identity.json', 'response-wrappers.json', 'flash-wrapper.json')]
    inputs = {REL(p): SHA(p.read_bytes()) for p in files}
    source_map = dict(schema='TSL9-selected-BOOT-acceptance-source-map-v1', passed=True, inputs=inputs,
                      selected_boot_sha256=SHA(boot), catalog_ID=2580, analysis_base=0x1000,
                      base_evidence=dict(header_LE32_offset0x38=0x1000, reset_JAL_PC=0x1000, reset_JAL_target=0x2BD8),
                      source_spans=spans, critical_instruction_rows=[{k:ops[a][k] for k in ('addr','size','bytes','opcode')} for a in critical],
                      reused_sealed_raw_rows_verified=len(prior['source_instruction_rows']), identifier_values_read=False,
                      network=False, target_executed=False, emulation=False)
    facts = dict(schema='TSL9-selected-BOOT-runtime-acceptance-facts-v1', passed=True, blocking_findings=[],
        software_shape_fit=True, runtime_or_hardware_compatibility_proved=False,
        software_shape_fit_scope='original76800B length,1024B pages,BE16 index and selectedBOOT W numeric bounds only; not end-to-end OTA compatibility',
        selected_sources=identities, source_identical_native_flat_fixtures=flat_artifacts,
        selected_boot_source_range=[0x1000,0x4000], missing_root_loader_range=[0,0x1000],
        write_contract=dict(command='W', entry=0x2202, active_address='gp+139', active_required=True,
            exact_payload_bytes=1026, index_encoding='BE16', index_bytes=2, page_data_bytes=1024,
            alias_base=base, unsigned_start_offset_limit=limit, exhaustive_u16_index_check=65536,
            accepted_page_range=[0,95], capacity_range=[0x08008000,0x08020000],
            selected_runtime_pages=75, selected_runtime_page_range=[0,74], selected_runtime_alias_range=[0x08008000,0x0801AC00],
            unprovided_receiver_capacity_pages=[75,95], quarter_bytes=256, quarter_offsets=[0,256,512,768],
            program_wrapper=0x20E6, wrapper_CSR_clear_set=[0x800,136], wrapper_status_write_value=49,
            wrapper_is_not_Runtime9C0A_or197BE=True, program_return_value_status_checked=False,
            unaligned_copy=dict(test_PC=0x2248, call_PC=0x225E, nominal_slot=0x4004C, bytes=1024,
                source='uint32(payload+2)', destination='uint32(source-(source&3))', overlapping_forward_move_possible=True,
                memmove_or_copy_ABI_proved=False),
            readback=dict(width=4, offsets=[0,1020,4], Flash_load_PC=0x2282, live_source_load_PC=0x2288,
                compare_PC=0x228A, Flash_before_source=True, first_mismatch='silent return21E2',
                mismatches_do_not_emit_Runtime_FF_reply=True),
            success_response=dict(length=0, pointer=0, request_PC=[0x2294,0x2296], downstream=[0x22FE,0x2AA0,0x1848],
                empty_wire_request_only_not_a_transmitted_observation=True),
            image_page_count_bitmap_sequence_or_whole_hash_guard_found_in_case=False,
            global_absence_of_other_loader_guards_proved=False),
        commands=dict(
            UID=dict(helper=0x1C82, length_required=14, success_raw_result=0, failure_raw_result=1,
                byte_comparison_count=14, actual_identifier_values_obtained=False,
                construction_requests=[dict(source_numeric_address=0x1FFFF7EC, bytes=8, destination='out'),
                                       dict(source_numeric_address=0x1FFFF7E8, bytes=6, destination='out+8')],
                construction_nominal_copy_slot=0x4004C, physical_access_or_original_ROM_ABI_proved=False),
            S=dict(mode_required=1, length_condition='uint8(n-1)==14', canonical_payload_shape_bytes=15,
                helper_call=0x22DA, mode_read_after_UID_return=0x22E2,
                success=['active=1','cancel startup250E','call selector2184 with2; ignore its returned numeric result','echo original live payload/n'],
                failed_mode_or_identity=['active=0','payload[0]=255','echo payload/n'],
                metadata_persistence_proved_by_S_response=False),
            U=dict(clear_active_PC=0x22A8, identity_call_PC=0x22AC, length_condition='uint8(n-1)==14',
                clears_active_before_identity_result=True, success_reply_requested_byte=0, starts_write_session=False),
            E=dict(entry=0x231E, active_required=True, command_case_payload_or_length_or_UID_revalidated=False,
                incoming_length_overwritten_at=0x2326, incoming_payload_register_overwritten_at=0x2328,
                clear_active_PC=0x2336, schedules=[[0x192C,200],[0x20E2,400]],
                response_length=0, whole_image_completion_proved=False,
                selector1_written_in_this_case=False, destination_APP_jump=0x8000),
            R=dict(GATT_page_read_route_established=False, generic_compared_command_constants=[0x55,0x45,0x53,0xA0,0xA5,0x57],
                secondary_R_is_different_reset_event_not_page_read=True),
            version=dict(FirmwareID_or_RuntimeVersion_checked_in_audited_GATT_cases=False,
                catalog_label_is_installed_version_proof=False, original_UID14_is_vendor_signature=False)),
        startup_contract=dict(APP_first_byte_check=[0x8000,0x6F], selected_runtime_passes_weak_firstbyte_shape=True,
            complete_header_SP_CRC_hash_signature_check_proved=False,
            E_scheduled_jump_does_not_pass_this_firstbyte_guard=True,
            metadata=dict(address=0x08077B00, request_copy_bytes=8, selector_byte4=True,
                local_program_buffer_bytes=256, local_explicit_initialized_bytes=8, other248_bytes_unknown=True,
                selector_retry_attempts=5, final_write_is_not_followed_by_readback=True,
                S_ignores_selector_return=True, physical_persistence_unproved=True)),
        captured_API_metadata=api_rows,
        API_scope_limit=dict(old_runtime_API_sha256=SHA(old_api_payload), current_runtime_sha256=SHA(app),
            equal_payloads=False, old_Runtime_CheckCodes_not_reused_for_ID2966=True,
            inspected_ID2966_legacy_response=dict(path=REL(legacy2966), sha256=SHA(legacy2966.read_bytes()), is_page_JSON=legacy_is_page_json),
            no_ID2966_modern_PageCount_CheckCode_capture_established_in_inspected_files=True,
            PackSize_to_APK_PageSize_mapping_not_assumed_from_JSON_key_names=True),
        candidate_page_software_shape=candidate_pages,
        corrected_prior_claim=dict(claim='empty BOOT W necessarily fails APK PageSize1026 acceptance',
            current_judgment='not justified',
            reason='sealed APK parser retains buffer on zero declared length; clean buffer[0] plus ak_w_accepts singlezero shortcut can accept; stale buffer has other conditions',
            accepted_empty_ACK_does_not_prove_Flash_echo_or_full_page_Verify=True,
            older_sealed_reports_not_modified=True),
        actual_model_reuse=dict(old_TC_BOOT_command_model_exists=True, old_FP_BOOT_program256_model_exists=True,
            old_boot_startup_RAM_models_exist=True, APK_parser_W_accepts_model_exists=True,
            V4160_Runtime_command_model_updates_BOOT_not_APP=True,
            minimal_useful_next_contract='selected-ID2580 numeric/live command adapter composed with existing BOOT flash/startup/APK contracts',
            source_bound_gaps=['Preserve raw0 UID-match and actual UID primitive/copy flow; no actual identifier or C ABI assumption.',
                'Read S mode only after UID returns, retain live request/response aliasing and explicit HALT/TRANSFER boundaries.',
                'Expose numeric unaligned overlapping source copy and separate Flash-first/source-second readback transactions at2282/2288.',
                'Keep returned metadata numeric result ignored by S while retaining backend unknown/fault/nonreturn effects.',
                'Use existing selected BOOT20E6/3044 worker, not V4.1.60 Runtime9C0A or SNV197BE; do not redo unrelated flash engine.',
                'Compose empty-W request with clean/stale APK parser state and outer index/retry/completion controls; those controls are outside ak_w_accepts.',
                'Do not invent PageCount/coverage/hash completion guard for E; distinguish source-shape fit from actual update completion.']),
        raw_operand_counterexamples=mutants,
        nonstatic_compatibility_gaps=['Installed BOOT exact bytes/catalog association and root-loader0..1000 policy.',
            'Correct physical MCU/ISA/resident and Flash alias/partition/capacity, RAM/stack/IRQ conditions.',
            'Fresh authorized identity match and successful nominal ROM copy/UID/allocator/TX/timer operations.',
            'Actual BLE session/notification ordering, clean or stale client parser state, transport delivery and retry behavior.',
            'Metadata program256 uses248 locally uninitialized bytes; persistence, power loss and rollback behavior are not proved.',
            'Whole image presence, original source-exterior1144B read-domain data, resident handoff and startup/runtime behavior.'],
        boundary_of_pass='source-bound selected-BOOT software-shape audit, not OTA-ready or hardware acceptance',
        ROOT_modified=False,D_modified=False,network=False,target_executed=False,emulation=False,hardware=False,
        UID_values_output=False,real_UID_packet_created=False,provider_generated=False,OTA_ready=False)
    return facts, source_map


def main():
    ap=argparse.ArgumentParser();g=ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');args=ap.parse_args()
    facts,maps=derive()
    for name,value in [('facts.json',facts),('source-map.json',maps)]:
        p=HERE/name;data=ENC(value)
        if args.write:
            assert not(HERE/'final-audit.json').exists(),'sealed scope is immutable';p.write_bytes(data)
        else:assert p.read_bytes()==data,'readonly byte-exact replay: '+name
    print(json.dumps(dict(passed=True,readonly=not args.write,software_shape_only=True,
        facts_sha256=SHA(ENC(facts)),source_map_sha256=SHA(ENC(maps)),BOOT_catalogID=2580,
        runtime_pages=75,receiver_max_page=95,raw_counterexamples_rejected=8,OTA_ready=False)))


if __name__=='__main__':main()
