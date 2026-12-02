"""Historical candidate header and actual marker prefix; no comparator/target execution."""
import argparse,hashlib,importlib.util,json,re,struct,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];SCOPE=HERE.parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT=W/'experiments/tsl9-v4160-startup/build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
HEADER=SCOPE/'original-dec2023/wchble_rom.h';HEX=SCOPE/'original-dec2023/wchble_rom.hex'
DOWNLOAD=SCOPE/'original-dec2023/download.json'
SEGMENT=SCOPE/'carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
PRIOR=SCOPE/'app-version-contract'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_bytes())

def need(c,s):
    if not c:raise ValueError(s)

def proof():
    b=FW.read_bytes();need(len(b)==76800 and sha(FW)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Fixed-original-app')
    need(sha(RECEIPT)=='be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29'and sha(READER)=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Fixed-current640-receipt-and-independent-reader')
    spec=importlib.util.spec_from_file_location('historical_version_ELF',READER);h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h);r=load(RECEIPT);e=h.ELF32(r['modes']['c']['integrated_object'])
    need(hashlib.sha256(e.raw).hexdigest()=='65eb6581e6855ad15771fd3d0348c9d192de19253dbde46f94a7c3a962db03d7'and len(r['allocations'])==640 and len(e.relocations)==8107 and len(e.und())==31,'Actual640-8107-31-object')
    need(Path(r['modes']['cpp']['integrated_object']).read_bytes()==e.raw,'Actual-C-CPP-object-equality')
    need(sha(PRIOR/'contract.json')=='9bbcb3d49001668e9e18dc13f8fa4b146898c775cb934891e95e81a6cf594abd'and sha(PRIOR/'seal.json')=='11fca6a729bd58b0c277c4da67033fdddfb03a25ef84335f462d58694613bf4e','Prior-frozen-app-version-proof-not-modified')
    for n,x in load(PRIOR/'seal.json')['members'].items():need((PRIOR/n).stat().st_size==x['bytes']and sha(PRIOR/n)==x['sha256'],'Prior-all-member-readback')
    raw=lambda pc,n:b[pc-0x8000:pc-0x8000+n]
    def operands(changed=None):
        get=lambda pc,n:(changed or{}).get(pc,int.from_bytes(raw(pc,n),'little'))
        v=get(0x199f0,4);need(v&127==0x37 and(v>>7)&31==8 and v&0xfffff000==0x40000,'Original-base40000')
        for pc,rd,offset in [(0x199f4,15,60),(0x199f6,10,52)]:
            v=get(pc,2);need(v&0xe003==0x4000 and 8+((v>>2)&7)==rd and 8+((v>>7)&7)==8 and((v>>6)&1)*4+((v>>10)&7)*8+((v>>5)&1)*64==offset,'Original-word-load-register-and-slot')
        v=get(0x199fa,2);need(v&0xe003==0x4001 and(v>>7)&31==12 and h.signed((((v>>12)&1)<<5)|((v>>2)&31),6)==21,'Original-requested-length21')
        hi,lo=get(0x199fc,4),get(0x19a00,4);need(hi&127==0x17 and(hi>>7)&31==11 and lo&0x707f==0x13 and(lo>>7)&31==(lo>>15)&31==11 and(0x199fc+h.signed(hi&0xfffff000,32)+h.signed(lo>>20,12))&0xffffffff==0x1ab1c,'Original-a1-materializes1AB1C')
        need(get(0x19a04,2)==0x9782,'Original-indirect-call-a5')
        v=get(0x19a06,2);need(v&0xe003==0xe001 and 8+((v>>7)&7)==10 and h.direct(0x19a06,2,v)==(44,0x19a0a),'Original-fullword-nonzero-pass-polarity')
        v=get(0x19a08,2);need(v&0xe003==0xa001 and h.direct(0x19a08,2,v)==(45,0x19a08),'Original-zero-path-self-loop')
    operands();expected=raw(0x1ab1c,21);need(expected==b'CH32V20x_BLE_LIB_V1.3'and raw(0x1ab31,1)==b'\0','Expected21-and-uncompared-NUL')
    canonical=e.symbol('__tsl9v4160_address_1ab1c');need((canonical['index'],canonical['value'],canonical['type'],canonical['size'],canonical['binding'],canonical['other'])==(0,0,0,0,1,0),'Original-marker-canonical-still-UND')
    refs=[z for z in e.relocations if z['symbol']['name']==canonical['name']];need(len(refs)==1 and refs[0]['type']==23 and refs[0]['addend']==0 and r['allocations'][refs[0]['section']]['originalVA']+refs[0]['offset']==0x199fc,'Actual-current-canonical-HI-reference')
    hi=refs[0];own=[z for z in e.relocations if z['section']==hi['section']and(z['offset'],z['type'])==(hi['offset']+4,24)and z['symbol']['index']==e.bysection[hi['section']]['index']and z['symbol']['value']==hi['offset']and z['addend']==0];need(len(own)==1,'Actual-own-LOW-anchor')
    view=subprocess.run([str(R2),'-q','-a','riscv','-b','32','-m','0x8000','-e','scr.color=0','-c','pDj 40 @ 0x199e2; q',str(FW)],capture_output=True,timeout=25,check=False);need(view.returncode==0,'Static-original-r2');pc=0x199e2;rows=[]
    for x in json.loads(view.stdout):
        need(x['addr']==pc and x['bytes']==raw(pc,x['size']).hex()and x['type']!='ill','Original-gate-boundaries');a=r['allocations'][hi['section']];off=pc-a['originalVA'];need(e.bysection[hi['section']]['data'][off:off+x['size']]==raw(pc,x['size']),'Actual-original-gate-storage');rows.append(dict(PC=pc,bytes=x['size'],raw_hex=x['bytes'],disassembly=x['opcode']));pc+=x['size']
    need(pc==0x19a0a,'Exact40B-gate-view')
    provenance=load(DOWNLOAD);need(provenance['passed']and provenance['repository_commit']=='ec059e0b18046b111ee850e44f105fcd095e775c','Historical-official-commit')
    for item in provenance['files']:
        p=DOWNLOAD.parent/item['name'];data=p.read_bytes();need(len(data)==item['bytes']and sha(p)==item['sha256']and hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==item['git_blob_sha1'],'Historical-file-hash-and-Git-blob')
    need(sha(HEADER)=='647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c'and sha(HEX)=='11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5','Exact-historical-header-and-HEX')
    historical=HEADER.read_text(encoding='utf-8',errors='replace').splitlines();currentpath=W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h';need(sha(currentpath)=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e','Saved-current-header');current=currentpath.read_text(encoding='utf-8',errors='replace').splitlines();definitions=[]
    names=['VER_FILE','LIB_FLASH_BASE_ADDRESSS','UUID_BASE_ADDRESSS','FUNCITON_BASE_ADDRESSS','BLE_LIB_JT(n)','VER_LIB','tmos_memcmp','BLE_LibInit']
    for n in names:
        fields={}
        for mode,lines in [('historical',historical),('current',current)]:
            i=next(i for i,line in enumerate(lines)if re.match(r'^\s*#define\s+'+re.escape(n)+r'(?:\s|$)',line));fields[mode]=dict(line=i+1,text=lines[i])
        definitions.append(dict(name=n,**fields))
    need(any('Version' in x and 'V1.30'in x for x in historical[:20])and any('Date' in x and '2023/07/01'in x for x in historical[:20]),'Historical-header-comment-version-is-not-ROM-marker')
    need(next(x['historical']['text']for x in definitions if x['name']=='VER_FILE').split('"')[1]==expected.decode(),'Historical-VER_FILE-matches-app-literal')
    sb=SEGMENT.read_bytes();need(len(sb)==191078 and sha(SEGMENT)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22','Pinned-historical-strict-carrier-segment')
    u32=lambda p:struct.unpack_from('<I',sb,p-0x40000)[0]
    ptr,target=u32(0x40034),u32(0x4003c);need(ptr==0x6e6a0 and target==0x20000442,'Historical-version-pointer-and-linked-RAM-comparator-word')
    marker=sb[ptr-0x40000:ptr-0x40000+80].split(b'\0')[0];need(marker==b'CH32V20x_BLE_LIB_V1.31','Actual-historical-embedded-marker')
    def prefix(actual,count=21):
        need(count==21 and len(expected)==21 and len(actual)>=count,'Use-proved21-byte-domain-only');return expected==actual[:count]
    need(prefix(marker),'Historical-literal-prefix-condition')
    negative=[]
    for label,pc,n,mut in [('wrong_length22',0x199fa,2,0x4659),('wrong_word40008',0x199f6,2,0x4408),('inverted_pass_branch',0x19a06,2,int.from_bytes(raw(0x19a06,2),'little')^0x2000)]:
        try:operands({pc:mut})
        except ValueError as error:reason=str(error)
        else:raise ValueError('Accepted-original-operand-mutant:'+label)
        negative.append(dict(case=label,PC=pc,original_raw_hex=raw(pc,n).hex(),mutated_raw_hex=mut.to_bytes(n,'little').hex(),rejection=reason,outer_source_hash_used=False))
    changed=marker[:20]+b'4'+marker[21:];need(not prefix(changed),'Compared-byte-mutation-must-fail-prefix-equality')
    suffix=marker[:21]+b'X';need(prefix(suffix),'Uncompared-suffix-may-change-without-prefix-difference')
    need((expected+b'\0')[:22]!=(marker+b'\0')[:22],'22-byte-fullstring-condition-is-not-the-original21-byte-test')
    previous=load(PRIOR/'contract.json');newer=previous['candidate']['actual_marker_ascii'].encode();need(newer==b'CH32V20x_BLE_LIB_V1.40'and not prefix(newer),'Retained-newer-reference-differs-within-domain')
    return dict(schema='ID2966-historical-resident-version-prefix-contract-v1',passed=True,source=dict(path=str(FW),sha256=sha(FW),bytes=len(b)),baseline=dict(receipt=str(RECEIPT),sha256=sha(RECEIPT),actual_object_sha256=hashlib.sha256(e.raw).hexdigest(),allocation_sections=640,RELA=8107,UND=31),original_app_gate=dict(expected_originalVA=0x1ab1c,expected21_ascii=expected.decode(),expected21_hex=expected.hex(),uncompared_NUL=0x1ab31,version_pointer_word=0x40034,comparator_pointer_word=0x4003c,call_PC=0x19a04,branch_PC=0x19a06,returned_a0_test='full32-word nonzero passes to19A0A; zero loops at19A08',actual_HI_PC=0x199fc,actual_own_LOW_PC=0x19a00,canonical_remains_true_UND=True,requested_length_is_original_operand=True,actual_compare_semantics_or_memory_effects_proved=False),original_gate_source_map=rows,historical_origin=dict(path=str(DOWNLOAD),sha256=sha(DOWNLOAD),metadata=provenance),header_comparison=dict(historical_path=str(HEADER),historical_sha256=sha(HEADER),historical_comment_version='V1.30',historical_comment_date='2023/07/01',historical_VER_FILE='CH32V20x_BLE_LIB_V1.3',current_header_path=str(currentpath),current_header_sha256=sha(currentpath),current_VER_FILE='CH32V20x_BLE_LIB_V1.4',critical_definitions=definitions,entire_API_or_target_ABI_equivalence_proved=False),historical_candidate=dict(HEX_path=str(HEX),HEX_sha256=sha(HEX),segment_path=str(SEGMENT),segment_sha256=sha(SEGMENT),segment_base=0x40000,segment_end_exclusive=0x6ea66,word40034=dict(value=ptr,raw_hex=sb[0x34:0x38].hex()),actual_marker_address=ptr,actual_marker_ascii=marker.decode(),actual_marker_with_NUL_hex=(marker+b'\0').hex(),first21_hex=marker[:21].hex(),expected21_prefix_matches=True,uncompared_suffix_ascii=marker[21:].decode(),whole_NUL_terminated_string_equals_app_literal=False,word4003C=dict(value=target,raw_hex=sb[0x3c:0x40].hex(),linked_RAM_target=True,installation_body_comparator_XW_ISA_ABI_proved_here=False),conditional_result='Only the observed21-byte literal-prefix condition is satisfied. If the actual installed comparator implements the expected BOOL equality contract on unchanged operands, it would return nonzero and pass19A06. No execution or target compatibility proof is made.'),previous_newer_reference=dict(contract_path=str(PRIOR/'contract.json'),contract_sha256=sha(PRIOR/'contract.json'),seal_sha256=sha(PRIOR/'seal.json'),actual_marker_ascii=newer.decode(),expected21_prefix_matches=False),raw_operand_negative_fixtures=negative,finite_byte_fixtures=[dict(case='compared_index20_changed',expected_ascii=expected.decode(),synthetic_marker_ascii=changed.decode(),prefix_matches=False),dict(case='uncompared_suffix_changed',synthetic_marker_ascii=suffix.decode(),prefix_matches=True),dict(case='22_bytes_including_app_NUL',matches=False,original_requested_length=False)],limits=['Prefix equality is a data condition, not execution of the unknown linked-RAM comparator or proof its ISA/installation/ABI matches the original target.','Header version, VER_FILE and actual embedded marker are separately pinned observations.','No guard/version bypass, source mutation, code provider or native integration is performed.','All31 original UND remain open; physical chip/board, IRQ/resident/memory and OTA compatibility remain unknown.'],script_sha256=sha(Path(__file__)),reader_sha256=sha(READER),r2_sha256=sha(R2),network=False,target_executed=False,emulation=False,CPU_stepper=False,hardware=False,patch_generated=False,provider_generated=False,native_BIN=False,target_ready=False,ota_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();need(a.write!=a.check,'Choose-mode')
    if a.write:need(not(HERE/'seal.json').exists(),'No-writes-after-seal')
    r=proof();data=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
    if a.write:(HERE/'contract.json').write_bytes(data)
    else:
        need((HERE/'contract.json').read_bytes()==data,'Readonly-byte-exact-historical-contract')
        if(HERE/'seal.json').exists():
            s=load(HERE/'seal.json');need(s['passed']and s['sealed']and s['contract_sha256']==hashlib.sha256(data).hexdigest(),'Seal-contract-binding')
            for n,x in s['members'].items():need((HERE/n).stat().st_size==x['bytes']and sha(HERE/n)==x['sha256'],'Readonly-sealed-member')
    print(json.dumps(dict(passed=True,readonly_byte_exact=a.check,contract_sha256=hashlib.sha256(data).hexdigest(),expected21_prefix_matches=True,provider_compatible_proved=False,UND=31)))
if __name__=='__main__':main()
