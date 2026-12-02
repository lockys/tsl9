"""Offline numeric/byte review only; reads artifacts, never executes target code."""
from pathlib import Path
import hashlib,json,re,struct
W=Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
D=Path('C:/Users/locky/Documents/projects/re-tsl9')
OUT=Path(__file__).parent
A=W/'apk-analysis/tsl9-reconstruction-analysis'
B=W/'apk-analysis/tsl9-server-current/TSL9-boot-api-payload.bin'
R=W/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
M=D/'experiments/tsl9-contract-model/src/model.c'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(x,msg):
    if not x:raise AssertionError(msg)
boot=B.read_bytes();runtime=R.read_bytes()
files=[M,B,R]+[A/n for n in ('boot-ota-dispatch.txt','boot-secondary-ota-dispatch.txt','runtime-ota-dispatch.txt')]
evidence=[]
for p in files[3:]:
    raw,base=(runtime,0x8000) if p.name.startswith('runtime') else (boot,0x1000)
    count=0
    for line in p.read_text().splitlines():
        m=re.match(r'^([0-9a-fA-F]{8})\s+([0-9a-fA-F]+)\s+',line)
        if not m:continue
        pc=int(m[1],16);bits=bytes.fromhex(m[2]);off=pc-base
        check(raw[off:off+len(bits)]==bits,'saved disassembly bytes differ at '+hex(pc))
        count+=1
    check(count>0,'disassembly has instructions')
    evidence.append(dict(file=str(p),instruction_rows_checked=count,all_bytes_match_saved_binary=True))
def u32(raw,base,pc):return struct.unpack_from('<I',raw,pc-base)[0]
def sx(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
def imm(raw,base,pc):
    w=u32(raw,base,pc);check(w&127==0x13 and (w>>12)&7==0,'ADDI instruction');return sx(w>>20,12)
def upper(raw,base,pc):
    w=u32(raw,base,pc);check(w&127==0x37,'LUI instruction');return w&0xfffff000
boot_origin=((upper(boot,0x1000,0x222a)+imm(boot,0x1000,0x222e))<<10)&0xffffffff
boot_sub=upper(boot,0x1000,0x2218)
runtime_origin=((upper(runtime,0x8000,0x9c18)+4)<<10)&0xffffffff
runtime_sub=upper(runtime,0x8000,0x9c06)
boot_limit=0x18000+imm(boot,0x1000,0x223c)
runtime_limit=0x7000+imm(runtime,0x8000,0x9c28)
check(boot_origin==0x08008000 and runtime_origin==0x08001000,'write address bases')
check(boot_sub==0xf7ff8000 and runtime_sub==0xf7fff000,'subtraction aliases')
check(boot_limit==0x17f00 and runtime_limit==0x6f00,'unsigned start-offset limits')
boot_pages=[p for p in range(65536) if (((boot_origin+p*1024)&0xffffffff)+boot_sub)&0xffffffff<=boot_limit]
runtime_pages=[p for p in range(65536) if (((runtime_origin+p*1024)&0xffffffff)+runtime_sub)&0xffffffff<=runtime_limit]
check(boot_pages==list(range(96)) and runtime_pages==list(range(28)),'exact all-u16 page bounds')
for raw,base,helper in ((boot,0x1000,0x1c82),(runtime,0x8000,0x92d0)):
    check(raw[helper-base:helper-base+2]==bytes.fromhex('b947'),'UID compare helper length14')
    check(raw[helper-base+0x14:helper-base+0x16]==bytes.fromhex('b946'),'UID compare loop count14')
check(imm(boot,0x1000,0x2208)==1026 and imm(runtime,0x8000,0x9bf6)==1026,'GATT write payload length')
check(upper(boot,0x1000,0x28fc)==boot_sub and upper(boot,0x1000,0x290a)+imm(boot,0x1000,0x290e)==0x20020,'secondary write address expression')
check(0x18000+imm(boot,0x1000,0x291c)==boot_limit,'secondary limit')
check(len(runtime)==75*1024,'candidate exact page count')
model=M.read_text(encoding='utf-8-sig')
anchors=[]
for n,line in enumerate(model.splitlines(),1):
    if any(k in line for k in ('static tc_truth token','if((uint8_t)(n-1)','if(command==','else if(command==','page>','address=(m->image','address=0x08008000','if(!m->active || n!=1026)','m->uart_session!=','p->command==','if(p->clock_set','case 0:p->state','case 1:if(b==','if(transport==TC_GATT)p->state','limit=transport==TC_GATT')):
        anchors.append(dict(line=n,text=line.strip()))
report=dict(schema='independent-OTA-receiver-numeric-review-v1',passed=True,method='saved disassembly rows checked bytewise against saved BIN; own static instruction immediate decoding and exhaustive u16 integer page-bound comparison; current C model cross-read; no target execution or model test execution',source_hashes=[dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)) for p in files],disassembly_byte_evidence=evidence,model_source_anchors=anchors,
    routes={
      'BOOT_GATT':dict(start_alias_hex='0x08008000',analysis_image_base_hex='0x8000',page_size=1024,payload_size=1026,page_endian='big',accepted_page_min=0,accepted_page_max=95,guard_max_start_offset_hex='0x17F00',maximum_page_start_hex='0x0801FC00',maximum_page_end_exclusive_hex='0x08020000',active_session_required=True,start_command='S 0x53',start_mode_byte=1,start_identity_bytes=14,finish_command='E 0x45',finish_gate='active session; no explicit complete image/page-count/full-image hash check in this OTA core'),
      'Runtime_GATT':dict(start_alias_hex='0x08001000',analysis_image_base_hex='0x1000',page_size=1024,payload_size=1026,page_endian='big',accepted_page_min=0,accepted_page_max=27,guard_max_start_offset_hex='0x6F00',maximum_page_end_exclusive_hex='0x08008000',start_command='S 0x53',start_mode_byte=0,start_identity_bytes=14,purpose='writes BOOT region, not 75-page Runtime region',request_BOOT_transition='U 0x55, canonical payload mode1 + matching14-byte identity; scheduled effects remain conditional'),
      'BOOT_secondary_UART':dict(start_alias_hex='0x08008000',accepted_page_min=0,accepted_page_max=95,page_size=1024,session_sequence='I -> S(valid dynamic session key) -> W(session2, transformed payload) -> E(valid dynamic key XOR accumulated decoded-byte sum)',same_raw_GATT_packets=False)},
    candidate=dict(bytes=76800,page_size=1024,page_count=75,first_page=0,last_page=74,first_write_alias_hex='0x08008000',last_page_start_alias_hex='0x0801A800',last_page_end_exclusive_alias_hex='0x0801AC00',last_page_start_model_VA_hex='0x1A800',last_page_end_exclusive_model_VA_hex='0x1AC00',fits_BOOT_numeric_receiver_bounds=True,fits_Runtime_direct_write_bounds=False,padding_required=False),
    identity=dict(actual_identifiers_read_or_printed=False,canonical_GATT_start_payload_bytes=15,comparison_bytes=14,comparison='all14 bytes at payload[1..14] must equal receiver-generated identity',length_predicate='uint8(n-1)==14',canonical_length_not_exclusive=True,model_parser_length_ceiling=1040,model_parser_congruent_lengths=[15,271,527,783,1039],identity_construction='two ROM-copy calls:8 bytes from fixed UID source then6 bytes from another fixed UID source; composite14-byte value, not an assumed generic12-byte identifier',identity_or_actual_device_unknown=True),
    target_ready=False,ota_verified=False,physical_flash_alias_proved=False,UID_acceptance_verified=False,network=False,target_executed=False,emulation=False,hardware=False,model_tests_rerun=False)
p=OUT/'review.json';check(not p.exists(),'preserve existing review');p.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(passed=True,evidence_rows=[e['instruction_rows_checked'] for e in evidence],BOOT_page_max=95,Runtime_page_max=27,candidate_last_page=74,last_page_end='0x0801AC00',review=str(p))))
