"""Original application version gate and bounded candidate data comparison only."""
import argparse,hashlib,importlib.util,json,struct,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];SCOPE=HERE.parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT=W/'experiments/tsl9-v4160-startup/build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
SDK=W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h'
SEGMENT=SCOPE/'carrier/REFERENCE-CANDIDATE-ONLY-00040000-0006EC56.bin'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def need(c,s):
    if not c:raise ValueError(s)

def proof():
    b=FW.read_bytes();need(len(b)==76800 and sha(FW)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Original-ID2966')
    need(sha(RECEIPT)=='be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29'and sha(READER)=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Current640-and-independent-parser')
    spec=importlib.util.spec_from_file_location('version_actual_ELF',READER);h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);r=json.loads(RECEIPT.read_bytes());e=h.ELF32(r['modes']['c']['integrated_object'])
    need(sha(Path(r['modes']['c']['integrated_object']))==r['modes']['c']['integrated_sha256']=='65eb6581e6855ad15771fd3d0348c9d192de19253dbde46f94a7c3a962db03d7'and len(r['allocations'])==640 and len(e.relocations)==8107 and len(e.und())==31,'Actual-current640-object')
    need(Path(r['modes']['cpp']['integrated_object']).read_bytes()==e.raw,'Actual-CPP-object-identical')
    raw=lambda pc,n:b[pc-0x8000:pc-0x8000+n]
    def word(pc,n,changed=None):return changed.get(pc,int.from_bytes(raw(pc,n),'little'))if changed else int.from_bytes(raw(pc,n),'little')
    def critical(changed=None):
        get=lambda pc,n:word(pc,n,changed)
        v=get(0x199e2,4);need(v&127==0x37 and(v>>7)&31==15 and v&0xfffff000==0x20000000,'Original-load-base-is20000000-not40000')
        def clw(pc,rd,base,imm):
            v=get(pc,2);need(v&0xe003==0x4000 and 8+((v>>2)&7)==rd and 8+((v>>7)&7)==base and((v>>6)&1)*4+((v>>10)&7)*8+((v>>5)&1)*64==imm,'Original-C-LW-register-and-offset')
        clw(0x199e6,15,15,8)
        v=get(0x199ec,4);need(v&0x707f==0x2023 and(v>>15)&31==3 and(v>>20)&31==15 and h.signed(((v>>25)<<5)|((v>>7)&31),12)==384,'Original-RAM-word-preserved-to-GP384')
        v=get(0x199f0,4);need(v&127==0x37 and(v>>7)&31==8 and v&0xfffff000==0x40000,'Fresh-local-ROM-table-base')
        clw(0x199f4,15,8,60);clw(0x199f6,10,8,52)
        v=get(0x199fa,2);need(v&0xe003==0x4001 and(v>>7)&31==12 and h.signed((((v>>12)&1)<<5)|((v>>2)&31),6)==21,'Caller-requested-exact21-byte-count')
        hi,lo=get(0x199fc,4),get(0x19a00,4);need(hi&127==0x17 and(hi>>7)&31==11 and lo&0x707f==0x13 and(lo>>15)&31==11 and(lo>>7)&31==11 and(0x199fc+h.signed(hi&0xfffff000,32)+h.signed(lo>>20,12))&0xffffffff==0x1ab1c,'Original-expected-string-materialized-in-a1')
        need(get(0x19a04,2)==0x9782,'Original-C-JALR-a5-link')
        v=get(0x19a06,2);need(v&0xe003==0xe001 and 8+((v>>7)&7)==10 and h.direct(0x19a06,2,v)==(44,0x19a0a),'Full-word-C-BNEZ-a0-nonzero-continues')
        v=get(0x19a08,2);need(v&0xe003==0xa001 and h.direct(0x19a08,2,v)==(45,0x19a08),'Zero-path-local-unconditional-self-loop')
        need(h.direct(0x900c,2,get(0x900c,2))==(45,0x9250)and h.direct(0x9268,2,get(0x9268,2))==(45,0x8e88)and h.direct(0x8ea8,4,get(0x8ea8,4))==(17,0x199e2),'Original-ordinary-initialization-call-chain')
    critical();negative=[]
    for name,pc,n,mut in [('length22_not21',0x199fa,2,0x4659),('wrong_version_word40008',0x199f6,2,0x4408),('invert_branch_polarity',0x19a06,2,word(0x19a06,2)^0x2000),('RAM_load_mislabelled_ROM',0x199e2,4,0x000407b7)]:
        try:critical({pc:mut})
        except ValueError as error:reason=str(error)
        else:raise ValueError('Accepted-raw-version-gate-mutant:'+name)
        negative.append(dict(case=name,PC=pc,original_raw_hex=raw(pc,n).hex(),mutated_raw_hex=mut.to_bytes(n,'little').hex(),same_operand_predicate_rejection=reason,outer_firmware_hash_used=False))
    expected=raw(0x1ab1c,21);need(expected==b'CH32V20x_BLE_LIB_V1.3'and raw(0x1ab31,1)==b'\0','Original-exact-version-literal-and-excluded-NUL')
    references=[]
    for name,target in [('__tsl9v4160_address_b0d0',0xb0d0),('__tsl9v4160_address_11442',0x11442),('__tsl9v4160_address_1ab1c',0x1ab1c)]:
        s=e.symbol(name);need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other'])==(0,0,0,0,1,0),'Original-canonical-still-real-UND');sites=[]
        for z in e.relocations:
            if z['symbol']['name']!=name:continue
            need(z['type']==23 and z['addend']==0,'Canonical-reference-is-HI-address-role');pc=r['allocations'][z['section']]['originalVA']+z['offset'];hi,lo=struct.unpack('<II',raw(pc,8));need((pc+h.signed(hi&0xfffff000,32)+h.signed(lo>>20,12))&0xffffffff==target,'Actual-HI-original-numeric-target')
            own=[x for x in e.relocations if x['section']==z['section']and(x['offset'],x['type'])==(z['offset']+4,24)and x['symbol']['index']==e.bysection[z['section']]['index']and x['symbol']['value']==z['offset']and x['addend']==0];need(len(own)==1,'Each-own-LOW-real-HI-anchor');sites.append(dict(HI_PC=pc,LOW_PC=pc+4,HI_raw_hex=raw(pc,4).hex(),LOW_raw_hex=raw(pc+4,4).hex()))
        references.append(dict(canonical=name,originalVA=target,actual_HI_references=sites,canonical_UND=True))
    need([[s['HI_PC']for s in x['actual_HI_references']]for x in references]==[[0xb128],[0x12632],[0x199fc]],'Bounded-current-three-reference-ledger')
    contexts=[]
    for label,start,end in [('version-and-BLE-init',0x199e2,0x19b16),('main',0x9008,0x901a),('initialization-chain',0x9250,0x9290),('caller-before-version',0x8e88,0x8eb0),('B0D0-event-body',0xb0d0,0xb0fc),('11442-event-body',0x11442,0x114e2),('IRQ-pointer-consumer',0x84d4,0x84de),('B0D0-registration-slice',0xb124,0xb136),('11442-registration-slice',0x1262e,0x12640)]:
        result=subprocess.run([str(R2),'-q','-a','riscv','-b','32','-m','0x8000','-e','scr.color=0','-c',f'pDj {end-start} @ {start}; q',str(FW)],capture_output=True,timeout=25,check=False);need(result.returncode==0,'Static-original-r2-view');pc=start;rows=[]
        for x in json.loads(result.stdout):
            need(x['addr']==pc and x['bytes']==raw(pc,x['size']).hex()and x['type']!='ill','Original-view-instruction-partition');owners=[(n,a)for n,a in r['allocations'].items()if a['kind']=='code'and a['originalVA']<=pc and pc+x['size']<=a['originalVA']+a['bytes']];need(len(owners)==1,'Current640-instruction-storage-once');n,a=owners[0];off=pc-a['originalVA'];need(e.bysection[n]['data'][off:off+x['size']]==raw(pc,x['size']),'Actual-object-original-instruction');rows.append(dict(PC=pc,raw_hex=x['bytes'],bytes=x['size'],disassembly=x['opcode']));pc+=x['size']
        need(pc==end,'Bounded-view-exact-end');contexts.append(dict(label=label,originalVA=start,end_exclusive=end,bytes=end-start,sha256=hashlib.sha256(raw(start,end-start)).hexdigest(),instructions=rows,original_C_function_extent_proved=False))
    sdk=SDK.read_bytes();need(sha(SDK)=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e','Saved-candidate-header');lines=sdk.decode('utf-8',errors='replace').splitlines();header=[]
    for name in ['VER_FILE','VER_LIB','UUID_BASE_ADDRESSS','FUNCITON_BASE_ADDRESSS','BLE_LIB_JT(n)','tmos_memcmp']:
        i=next(i for i,x in enumerate(lines)if x.lstrip().startswith('#define')and name in x.split());header.append(dict(name=name,line=i+1,text=lines[i]))
    hexfile=SCOPE/'original/wchble_rom.hex';origin=json.loads((SCOPE/'public-download.json').read_bytes());need(hexfile.stat().st_size==527568 and sha(hexfile)==origin['sha256']=='5a4331c80f71dda3fc28e13481e185bda6877d8be7977cbfa0238c2f0baadf23','Candidate-official-source-HEX-identity')
    need(hashlib.sha1(b'blob '+str(hexfile.stat().st_size).encode()+b'\0'+hexfile.read_bytes()).hexdigest()==origin['github_blob_sha1'],'Original-downloaded-Git-blob')
    sb=SEGMENT.read_bytes();need(len(sb)==191574 and sha(SEGMENT)=='b02cf8ec6829425a558887bd6bc10d28ae1f0e2e9e1850333f0bab6088e9e941','Strict-carrier-selected-contiguous-segment')
    u32=lambda a:struct.unpack_from('<I',sb,a-0x40000)[0]
    ptr,callee,uuidword=u32(0x40034),u32(0x4003c),u32(0x40008);need(ptr==0x6e890 and callee==0x20000442 and uuidword==0x18011800,'Candidate-actual-three-words')
    tail=sb[ptr-0x40000:ptr-0x40000+64];marker=tail.split(b'\0')[0];need(marker==b'CH32V20x_BLE_LIB_V1.40','Candidate-embedded-marker-not-header-assumption');prefix=marker[:21];diff=[dict(index=i,expected_byte=a,candidate_byte=c)for i,(a,c)in enumerate(zip(expected,prefix))if a!=c];need(diff==[dict(index=20,expected_byte=ord('3'),candidate_byte=ord('4'))],'First21-byte-version-mismatch')
    fixture=[dict(raw_return=v,local_target=0x19a0a if v!=0 else 0x19a08)for v in(0,1,0x80,0x100,0x80000000,0xffffffff)]
    return dict(schema='ID2966-original-expected-resident-version-contract-v1',passed=True,source=dict(path=str(FW),sha256=sha(FW),bytes=len(b),base=0x8000),baseline=dict(receipt=str(RECEIPT),sha256=sha(RECEIPT),actual_object_sha256=hashlib.sha256(e.raw).hexdigest(),allocation_sections=640,RELA=8107,UND=31),original_gate=dict(entry=0x199e2,compare_target_load_PC=0x199f4,compare_nominal_slot=0x4003c,version_pointer_load_PC=0x199f6,version_pointer_word_address=0x40034,expected_HI_PC=0x199fc,expected_originalVA=0x1ab1c,expected_ascii=expected.decode(),requested_bytes=21,expected_raw_hex=expected.hex(),NUL_PC=0x1ab31,NUL_compared=False,call_PC=0x19a04,register_arguments={'a0':'word loaded from40034','a1':0x1ab1c,'a2':21},returned_a0_test='full32-word nonzero, no uint8 narrowing',nonzero_target=0x19a0a,zero_target=0x19a08,zero_path='unconditional local self-loop; no local return/exit; IRQ/debug/reset/external mutation not excluded',marker_role='Expected resident version gate on ordinary initialization path; not evidence of actual installed resident version.',actual_callee_comparison_or_read_extent_proved=False,partial_effect_before_gate='read32(20000008), store GP+384; stack frame setup/saves occur before compare; no rollback before local zero loop',startup_context='If resident reaches9008 and prior calls return:900C→9250,9268→8E88,8EA8→199E2. Failing local gate prevents19A0A setup/19AEC candidateBLE_LibInit and normal return to8EAC/remaining main flow.',branch_fixture=fixture),RAM_plus8_clarification=dict(source_LUI_PC=0x199e2,load_PC=0x199e6,source_address=0x20000008,store_PC=0x199ec,destination_if_GP20004000=0x20004180,consumer_PC=0x84d4,consumer_load_PC=0x84d8,indirect_transfer_PC=0x84da,version_pointer=False,pointer_lifetime_or_IRQ_ABI_proved=False),current_canonical_references=references,source_map=contexts,unrelated_entry_scope=dict(B0D0='Captured local body handles entry event bit0 and updates GP193..195; not the direct version comparison.',entry11442='Captured local body dispatches event bits2/1/16/8/4; not the direct version comparison.',negative_scope='Only these bounded original bodies and current640 references; no global exclusion of checks in opaque/transitive callees or uncaptured paths.'),candidate=dict(original_HEX=str(hexfile),original_HEX_sha256=sha(hexfile),public_origin_path=str(SCOPE/'public-download.json'),public_origin_sha256=sha(SCOPE/'public-download.json'),origin=origin,segment=str(SEGMENT),segment_sha256=sha(SEGMENT),segment_base=0x40000,segment_end_exclusive=0x6ec56,version_pointer_word=dict(address=0x40034,value=ptr,raw_hex=sb[0x34:0x38].hex()),actual_marker_address=ptr,actual_marker_ascii=marker.decode(),actual_marker_raw_hex=(marker+b'\0').hex(),first21_raw_hex=prefix.hex(),expected21_matches=False,differing_compared_bytes=diff,compare_word=dict(address=0x4003c,value=callee,raw_hex=sb[0x3c:0x40].hex(),linked_RAM_target=True,callee_bytes_or_installation_proved_here=False),word40008=dict(value=uuidword,raw_hex=sb[8:12].hex(),candidate_UUID_halfwords=list(struct.unpack_from('<HH',sb,8)),not_the_app_version_pointer=True),conditional_consequence='If the candidate-linked-RAM comparison provider implements the saved BOOL equality contract and receives these bytes unchanged, mismatch returns0 and the original app locally loops at19A08 before BLE init.',actual_candidate_execution_or_compatibility_proved=False),saved_header=dict(path=str(SDK),sha256=sha(SDK),selected_definitions=header,header_VER_FILE='CH32V20x_BLE_LIB_V1.4',header_API_label_not_actual_ROM_measurement=True,JT0_is_data_pointer_not_call_target=True),raw_operand_negative_fixtures=negative,limits=['The string is an expected-version operand, not a measurement proving actual target V1.3.','Candidate marker differs within the21 requested bytes; no patch, bypass, altered comparison or version relabeling was made.','The candidate compare word points to linked RAM20000442; this scope does not prove its installation/body/ABI, so execution consequences remain conditional.','Original pointers, bytes read beyond requested length, clobbers, IRQ ordering and arbitrary mutations remain open.','No provider or literal carrier was generated and all31 original UND remain open.'],script_sha256=sha(Path(__file__)),reader_sha256=sha(READER),r2_sha256=sha(R2),network=False,target_executed=False,emulation=False,CPU_stepper=False,hardware=False,patch_generated=False,provider_generated=False,native_BIN=False,target_ready=False,ota_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();need(a.write!=a.check,'Choose-mode')
    if a.write:need(not(HERE/'seal.json').exists(),'No-writes-to-sealed-proof')
    r=proof();b=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
    if a.write:(HERE/'contract.json').write_bytes(b)
    else:
        need((HERE/'contract.json').read_bytes()==b,'Readonly-byte-exact-contract')
        if(HERE/'seal.json').exists():
            s=json.loads((HERE/'seal.json').read_bytes());need(s['passed']and s['sealed']and s['contract_sha256']==hashlib.sha256(b).hexdigest(),'Final-seal-contract-binding')
            for n,x in s['members'].items():need((HERE/n).stat().st_size==x['bytes']and sha(HERE/n)==x['sha256'],'Readonly-sealed-member')
    print(json.dumps(dict(passed=True,readonly_byte_exact=a.check,contract_sha256=hashlib.sha256(b).hexdigest(),candidate_marker_matches_expected21=False,raw_negative_cases=len(r['raw_operand_negative_fixtures']),provider_generated=False)))
if __name__=='__main__':main()
