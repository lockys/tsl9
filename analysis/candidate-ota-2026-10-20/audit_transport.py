"""Offline data-only linkage: compiled candidate -> saved API pages -> APK framing.

Does not import/execute app or firmware code, send frames, access devices/network,
or retain UID/VIN. Only numeric metadata, byte counts and hashes are reported.
"""
from pathlib import Path
import argparse, hashlib, json, re

RUNTIME_SHA = '32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'

def require(ok, message):
    if not ok:
        raise AssertionError(message)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def record(path):
    return dict(path=str(path.resolve()),bytes=path.stat().st_size,sha256=digest(path.read_bytes()))

def frame(page):
    header = bytes((0x57, len(page) >> 8, len(page) & 255))
    return b'\x55\x7f' + header + page + bytes(((sum(header)+sum(page)) & 255,))

def audit(workspace, project, output):
    workspace, project, output = (Path(p).resolve() for p in (workspace,project,output))
    require(not output.exists(), 'Preserve previous transport audit')
    delivery = project/'candidate-bin/ch32v208-2026-10-20'
    m = load(delivery/'manifest.json')
    candidate = delivery/'tsl9-ch32v208-candidate.bin'
    binary = candidate.read_bytes()
    original_root = workspace/'apk-analysis/tsl9-server-current'
    original_path = original_root/'TSL9-runtime-api-payload.bin'
    require(len(binary) == 76800 and digest(binary) == RUNTIME_SHA and
            binary == original_path.read_bytes(), 'Candidate/original Runtime identity')
    receipts = []
    require({r['mode'] for r in m['actual_builds']} == {'c','cpp'}, 'Both actual compiler paths')
    for row in m['actual_builds']:
        producer_path = Path(row['producer'])
        require(digest(producer_path.read_bytes()) == row['producer_sha256'], 'Native producer identity')
        producer = load(producer_path)
        require(producer['compile_exit'] == producer['link_exit'] == producer['objcopy_exit'] == 0,
                'Real static compile/link/objcopy success')
        native_bin = Path(producer['outputs'][candidate.name]['path'])
        require(native_bin.read_bytes() == binary, 'Delivered candidate is actual linked output')
        audit_path = Path(row['audit'])
        require(digest(audit_path.read_bytes()) == row['audit_sha256'], 'Native audit identity')
        native_audit = load(audit_path)
        require(native_audit['passed'] and not native_audit['target_ready'] and
                not native_audit['ota_verified'], 'Candidate-only native audit')
        receipts.append(dict(mode=row['mode'],producer=record(producer_path),audit=record(audit_path)))
    responses = sorted(original_root.glob('runtime-response-*.json'))
    require(len(responses) == 4, 'Exact retained Runtime response cohort')
    pages, sources, expected_page = [], [], 0
    for path in responses:
        response = load(path)
        require(response['success'] is True and response['PageCount'] == 75 and
                response['BytesCount'] == 76950 and response['PackSize'] == 1026,
                'Stable saved response numeric metadata')
        start = int(re.fullmatch(r'runtime-response-(\d{4})\.json',path.name)[1])
        require(start == expected_page and len(response['hex']) == len(response['CheckCode']),
                'Response sequence and check-array extent')
        sources.append(dict(**record(path),start_page=start,received_pages=len(response['hex']),
                            PageCount=75,BytesCount=76950,PackSize=1026,
                            PageSize_present='PageSize' in response))
        for text, code in zip(response['hex'],response['CheckCode']):
            require(isinstance(text,str) and re.fullmatch(r'(?:[0-9a-fA-F]{2})+',text), 'Hex page data')
            page = bytes.fromhex(text)
            require(len(page) == 1026 and int.from_bytes(page[:2],'big') == expected_page,
                    'Page byte count and BE16 sequence')
            require(type(code) is int and sum(page) & 0xffff == code, 'Vendor additive CheckCode')
            candidate_page = expected_page.to_bytes(2,'big') + binary[1024*expected_page:1024*(expected_page+1)]
            require(candidate_page == page, 'Compiled candidate page matches retained vendor transport')
            framed = frame(candidate_page)
            require(len(framed) == 1032 and framed[:5] == b'\x55\x7f\x57\x04\x02' and
                    framed[-1] == sum(framed[2:-1]) & 255, 'APK W frame structure')
            fragments = {}
            for limit in (20,244):
                parts = [framed[i:i+limit] for i in range(0,len(framed),limit)]
                require(b''.join(parts) == framed and all(0 < len(p) <= limit for p in parts),
                        'Data-only fragmentation roundtrip')
                fragments[str(limit)] = dict(count=len(parts),last_bytes=len(parts[-1]))
            pages.append(dict(index=expected_page,payload_offset=1024*expected_page,
                payload_bytes=1024,transport_bytes=1026,transport_sha256=digest(page),
                additive_check16=code,frame_bytes=len(framed),frame_sum8=framed[-1],
                frame_sha256=digest(framed),fragments=fragments,
                low_address=0x8000+1024*expected_page,
                receiver_flash_alias=0x08008000+1024*expected_page))
            expected_page += 1
    require(expected_page == 75 and sum(p['transport_bytes'] for p in pages) == 76950,
            'Complete transport only, not extra fabricated pages')
    transport = b''.join(int.to_bytes(p['index'],2,'big') +
                         binary[p['payload_offset']:p['payload_offset']+1024] for p in pages)
    retained_transport = original_root/'TSL9-runtime-api-transport.bin'
    require(transport == retained_transport.read_bytes(), 'Complete retained transport matches candidate')
    # APK source is inert; retain exact source identities and bounded excerpts,
    # not identities or control-command bytes from real device responses.
    original_js = workspace/'apk-analysis/miniapp/appservice.app.js'
    original_text = original_js.read_text(encoding='utf-8-sig')
    markers = ['r.PageSize!=e.PackSize','e.PageSize=g/n.length',
               'module.exports={update:null,is_app:0']
    js_evidence = []
    for marker in markers:
        at = original_text.find(marker)
        require(at >= 0, 'APK original source marker: '+marker)
        js_evidence.append(dict(text=marker,character_offset=at,
                               utf8_byte_offset=len(original_text[:at].encode('utf-8'))))
    result = dict(schema='candidate-OTA-data-link-audit-v1',passed=True,
        evidence_type='static files and host integer/byte calculations; no app/firmware execution',
        candidate=record(candidate),original_Runtime=record(original_path),native_builds=receipts,
        retained_transport=record(retained_transport),transport_sha256=digest(transport),
        response_sources=sources,original_apk_JS=record(original_js),js_markers=js_evidence,
        page_count=75,payload_page_bytes=1024,transport_page_bytes=1026,
        frame_command=0x57,frame_bytes=1032,total_W_frame_bytes=77400,
        fragment_count_payload_limit20=3900,fragment_count_payload_limit244=375,
        image_span=[0x8000,0x1ac00],receiver_alias_span=[0x08008000,0x0801ac00],
        all_candidate_pages_equal_retained_vendor_pages=True,
        all_vendor_page_numbers_and_CheckCodes_pass=True,pages=pages,
        client_PageSize_absent_in_all_saved_responses=all(not s['PageSize_present'] for s in sources),
        device_identifier_fields_accessed_or_emitted=False,control_command_token_context_proved=False,
        live_characteristic_binding_proved=False,receiver_auth_or_Flash_success_proved=False,
        ROM_ABI_proved=False,physical_platform_proved=False,ota_verified=False,target_ready=False,
        goal_complete=False,network=False,hardware=False,firmware_or_app_executed=False,
        limits=['Data identity is conditional on retained V4.1.00-associated source, not screenshot V4.1.60.',
                'Host-computed W frames were not transmitted and are not a live OTA transcript.',
                'No S/U/E control frames, UID14 token, download API operation or updater sender is produced.',
                'Checksums prove local data integrity, not a vendor signature, ownership or hardware acceptance.'])
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,pages=75,payload_bytes=76800,transport_bytes=76950,
                         W_frame_bytes=77400,output=str(output),ota_verified=False,target_ready=False)))

if __name__ == '__main__':
    p=argparse.ArgumentParser()
    for name in ('workspace','project','output'):
        p.add_argument('--'+name,required=True)
    a=p.parse_args();audit(a.workspace,a.project,a.output)
