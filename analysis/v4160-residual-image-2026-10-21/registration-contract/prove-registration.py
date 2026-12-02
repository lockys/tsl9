"""Offline raw registration/reset evidence; no target execution or provider."""
import argparse,hashlib,importlib.util,json,struct,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];BASE=0x8000
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT=W/'experiments/tsl9-v4160-startup/build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json'
SDK=W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
CLANG=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin/clang.exe')
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(c,s):
    if not c:raise ValueError(s)
def signed(x,n):return x-(1<<n)if x&(1<<(n-1))else x
def proof():
    b=FW.read_bytes();need(sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'and len(b)==76800,'Fixed-ID2966-original')
    need(sha(RECEIPT.read_bytes())=='8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852','Actual-current638-receipt')
    need(sha(READER.read_bytes())=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Pinned-independent-ELF-parser')
    need(sha(SDK.read_bytes())=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e','Retained-candidate-header-V1.40')
    spec=importlib.util.spec_from_file_location('registration_actual_ELF',READER);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    r=json.loads(RECEIPT.read_bytes());e=helper.ELF32(r['modes']['c']['integrated_object']);need(sha(e.raw)==r['modes']['c']['integrated_sha256']and len(r['allocations'])==638,'Actual638-object')
    raw=lambda pc,n:b[pc-BASE:pc-BASE+n]
    word=lambda pc:int.from_bytes(raw(pc,4),'little')
    checks=[]
    def exact(pc,h):need(raw(pc,len(bytes.fromhex(h))).hex()==h,'Raw-'+hex(pc));checks.append(dict(PC=pc,raw_hex=h))
    def pair(pc):
        hi,lo=word(pc),word(pc+4);need(hi&127==0x17 and lo&127==0x13 and(hi>>7)&31==(lo>>15)&31,'Raw-normal-AUIPC-ADDI');return(pc+signed(hi&0xfffff000,32)+signed(lo>>20,12))&0xffffffff
    need(pair(0x186aa)==0x20004000 and pair(0x186ba)==0x1ab60,'Raw-GP-and-initializer-addresses')
    reset={0x186c2:'93850100',0x186c6:'13860108',0x186ca:'63fac500',0x186ce:'83220500',0x186d2:'23a05500',0x186d6:'1105',0x186d8:'9105',0x186da:'e3eac5fe',0x186de:'13850108',0x186ea:'6377b500',0x186ee:'23200500',0x186f2:'1105',0x186f4:'e36db5fe',0x18724:'9712ffff',0x18728:'9382428e',0x1872c:'73901234',0x18730:'6f70120d'}
    for pc,h in reset.items():exact(pc,h)
    need(helper.direct(0x186ca,4,word(0x186ca))==(16,0x186de)and helper.direct(0x186da,4,word(0x186da))==(16,0x186ce),'Original-copy-loop-guards')
    need(helper.direct(0x18730,4,word(0x18730))==(17,0x40000),'Original-opaque-ROM-handoff')
    initializer=raw(0x1ab60,128);sec=e.bysection['.rodata.tsl9v4160.initializer'];sym=e.symbol('__tsl9v4160_initializer')
    need((sec['type'],sec['flags'],sec['size'],sec['data'])==(1,2,128,initializer)and(sym['index'],sym['type'],sym['size'])==(sec['index'],1,128),'Actual-original-OBJECT128-initializer-once')
    attrs=[]
    for i in range(4):
        z=initializer[16*i:16*i+16];attrs.append(dict(index=i,source_originalVA=0x1ab60+16*i,RAM_originalVA=0x20004000+16*i,raw_hex=z.hex(),candidate_uuid_length=z[0],candidate_uuid_pointer=struct.unpack_from('<I',z,4)[0],candidate_permissions=z[8],candidate_handle=struct.unpack_from('<H',z,10)[0],candidate_value_pointer=struct.unpack_from('<I',z,12)[0]))
    need([x['candidate_uuid_pointer']for x in attrs]==[0x4000c,0x40012,0x1ab44,0x40018]and[x['candidate_permissions']for x in attrs]==[1,1,2,3]and all(x['candidate_handle']==0 for x in attrs),'Exact-four-raw-candidate-attribute-records')
    def overlaps(start,n):
        out=[]
        for name,x in r['allocations'].items():
            low=max(start,x['originalVA']);high=min(start+n,x['originalVA']+x['bytes'])
            if low<high:out.append(dict(section=name,section_originalVA=x['originalVA'],section_bytes=x['bytes'],kind=x['kind'],overlap_start=low,overlap_end_exclusive=high))
        return out
    # Exact caller operands. Candidate names below do not substitute for ROM code.
    for pc,h in {0x8686:'93f78500',0x868a:'6394071e',0x8872:'b7070400',0x8876:'83a7471a',0x8882:'8145',0x8884:'8297',0x8886:'13458400',0x888a:'cdb3',0x8b70:'a307a100',0x8b74:'b7070400',0x8b78:'83a74717',0x8b7e:'1306f100',0x8b82:'8545',0x8b84:'13055030',0x8b88:'8297',0x8db0:'83274917',0x8dbc:'b545',0x8dbe:'13056030',0x8dc2:'8297',0x8ee4:'83274417',0x8ef0:'b545',0x8ef2:'13056030',0x8ef6:'8297',0x8fb8:'83270413',0x8fc4:'4146',0x8fc6:'9145',0x8fc8:'13850100',0x8fcc:'8297',0x8fce:'3c48',0x8fd0:'a145',0x8fd2:'03c5d109',0x8fd6:'8297'}.items():exact(pc,h)
    need(pair(0x887a)==0x19de0 and pair(0x8db4)==pair(0x8ee8)==0x19dec and pair(0x8fbc)==0x19dfc,'Actual-four-record-materialization-sites')
    refs=[]
    for start,size,shape in[(0x19de0,12,'candidate GAP role callback record'),(0x19dec,13,'AD-like TLV payload with caller-declared length13'),(0x19dfc,12,'candidate GATT service callback record')]:
        name='__tsl9v4160_address_'+format(start,'x');s=e.symbol(name);need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other'])==(0,0,0,0,1,0),'Original-canonical-remains-real-UND')
        sites=[]
        for z in e.relocations:
            if z['symbol']['name']!=name:continue
            need(z['type']==23 and z['addend']==0,'Canonical-reference-is-address-only-HI');pc=r['allocations'][z['section']]['originalVA']+z['offset'];need(pair(pc)==start,'Canonical-actual-raw-PCREL-value')
            lows=[v for v in e.relocations if v['section']==z['section']and v['type']==24 and v['offset']==z['offset']+4 and v['symbol']['index']==e.bysection[z['section']]['index']and v['symbol']['value']==z['offset']and v['addend']==0];need(len(lows)==1,'Own-LOW-exact-HI-anchor');sites.append(dict(HI_PC=pc,LOW_PC=pc+4,HI_raw=raw(pc,4).hex(),LOW_raw=raw(pc+4,4).hex(),role='address materialization to opaque resident call'))
        refs.append(dict(originalVA=start,proposed_snapshot_bytes=size,raw_hex=raw(start,size).hex(),sha256=sha(raw(start,size)),shape=shape,canonical=name,canonical_UND=True,actual_materializations=sites,current638_allocated_overlaps=overlaps(start,size),original_object_extent_proved=False,original_ROM_read_domain_proved=False))
    need([len(x['actual_materializations'])for x in refs]==[1,2,1]and not any(x['current638_allocated_overlaps']for x in refs),'Bounded-current-reference-counts-and-no-record-storage')
    ad=raw(0x19dec,13);tlvs=[];off=0
    while off<len(ad):
        n=ad[off];need(n>=1 and off+1+n<=len(ad),'Bounded-self-describing-AD-fields');tlvs.append(dict(offset=off,length_byte=n,type_byte=ad[off+1],data_hex=ad[off+2:off+1+n].hex()));off+=1+n
    need(off==13 and[(x['length_byte'],x['type_byte'])for x in tlvs]==[(2,1),(3,2),(5,9)],'Three-exact-AD-like-TLV-fields')
    # Scope-limited negative scan, with an explicit alias counterexample in reset.
    direct_stores=[];instruction_count=0
    for name,x in r['allocations'].items():
        if x['kind']!='code':continue
        data=e.bysection[name]['data'];off=0
        while off<len(data):
            width=4 if int.from_bytes(data[off:off+2],'little')&3==3 else 2;v=int.from_bytes(data[off:off+width],'little');pc=x['originalVA']+off
            need(data[off:off+width]==raw(pc,width),'Every-current-code-instruction-original-bits')
            if width==4 and v&127==35 and(v>>15)&31==3:
                imm=signed(((v>>25)<<5)|((v>>7)&31),12)
                if 0<=imm<64:direct_stores.append(dict(PC=pc,offset=imm,raw_hex=data[off:off+width].hex()))
            instruction_count+=1;off+=width
    need(not direct_stores,'Current638-no-direct-rs1-GP-store-in-first64')
    context=[]
    for label,start,end in[('reset',0x186aa,0x18734),('initialization',0x8e88,0x9008),('role-event-caller',0x8614,0x888c),('second-AD-caller-slice',0x8da6,0x8dc4),('advertising-enable-wrapper',0x8b6e,0x8b90)]:
        result=subprocess.run([str(R2),'-q','-a','riscv','-b','32','-m','0x8000','-e','scr.color=0','-c',f'pDj {end-start} @ {start}; q',str(FW)],capture_output=True,timeout=25,check=False);need(result.returncode==0,'Static-r2-success');rows=json.loads(result.stdout);pc=start;out=[]
        for z in rows:
            need(z['addr']==pc and z['bytes']==raw(pc,z['size']).hex()and z['type']!='ill','Raw-r2-instruction-partition');out.append(dict(PC=pc,bytes=z['size'],raw_hex=z['bytes'],disassembly=z['opcode']));pc+=z['size']
        need(pc==end,'Exact-local-view-no-partial-instruction');context.append(dict(label=label,start=start,end_exclusive=end,bytes=end-start,sha256=sha(raw(start,end-start)),instructions=out,bounded_raw_view_complete=True,original_C_function_extent_proved=False))
    probe=HERE/'candidate-layout.c';syntax={}
    for mode,std,lang in[('c','c11','c'),('cpp','c++17','c++')]:
        command=[str(CLANG),'--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fsyntax-only','-x',lang,'-std='+std,str(probe)];result=subprocess.run(command,capture_output=True,timeout=30,check=False);need(result.returncode==0,'Candidate-RV32-header-layout-syntax-probe');syntax[mode]=dict(passed=True,command=command,exit_code=result.returncode,stdout_sha256=sha(result.stdout),stderr_sha256=sha(result.stderr),target_executed=False,object_generated=False)
    return dict(schema='ID2966-bounded-registration-contract-v1',passed=True,source=dict(path=str(FW),sha256=sha(b),bytes=len(b),model_base=BASE),baseline=dict(receipt=str(RECEIPT),sha256=sha(RECEIPT.read_bytes()),actual_object_sha256=sha(e.raw),allocation_sections=638,semantic_RELA=len(e.relocations)),critical_raw_checks=checks,source_map=context,records=refs,record_words=dict(role_19de0=list(struct.unpack('<3I',raw(0x19de0,12))),service_19dfc=list(struct.unpack('<3I',raw(0x19dfc,12)))),AD_payload=dict(originalVA=0x19dec,caller_declared_length=13,TLVs=tlvs,trailing_three_observed_bytes=dict(originalVA=0x19df9,raw_hex=raw(0x19df9,3).hex(),included_in_payload_or_proposed_carrier=False)),calls=[dict(PC=0x8884,nominal_slot=0x401a4,record=0x19de0,args={'a0':'unchanged original role-event entry a0; SDK candidate uint8 taskID only','a1':0,'a2':0x19de0},entry_path='signed16(event)>=0 and event&8 != 0',return_effect='a0=original event word XOR8; slot status ignored',candidate='GAPRole_PeripheralStartDevice/JT92'),dict(PC=0x8dc2,nominal_slot=0x40174,record=0x19dec,args={'a0':0x306,'a1':13,'a2':0x19dec},candidate='GAPRole_SetParameter/JT80; GAPROLE_ADVERT_DATA'),dict(PC=0x8ef6,nominal_slot=0x40174,record=0x19dec,args={'a0':0x306,'a1':13,'a2':0x19dec},candidate='GAPRole_SetParameter/JT80; GAPROLE_ADVERT_DATA'),dict(PC=0x8fcc,nominal_slot=0x40130,record=0x19dfc,args={'a0':0x20004000,'a1':4,'a2':16,'a3':0x19dfc},return_effect='not checked; next opaque call loads a0 fromGP157 and a1=8',candidate='GATTServApp_RegisterService/JT63'),dict(PC=0x8b88,nominal_slot=0x40174,record=None,args={'a0':0x305,'a1':1,'a2':'SP+15 containing incoming lowbyte'},candidate='advertising-enable-like wrapper; not19DE0 materialization')],candidate_header=dict(path=str(SDK),sha256=sha(SDK.read_bytes()),function_base=0x40034,slot_formula='FUNCTION_BASE + 4*JT_index',UUID_base=0x40008,role_fields=['state-change8B90','RSSI-null','parameter-update85C8'],service_fields=['read-null','write888C','authorize-null'],actual_target_ROM_ABI_proved=False),candidate_layout_probe=dict(source=str(probe),source_sha256=sha(probe.read_bytes()),compiler=str(CLANG),compiler_sha256=sha(CLANG.read_bytes()),static_assertions=16,modes=syntax),reset_snapshot=dict(source=0x1ab60,bytes=128,sha256=sha(initializer),destination=0x20004000,copy_word_width=4,copy_iterations=32,all_word_offsets=list(range(0,128,4)),candidate_attr_stride=16,candidate_attr_count=4,candidate_attrs=attrs,third_uuid_original_bytes=dict(address=0x1ab44,width=2,raw_hex=raw(0x1ab44,2).hex(),interpretation='FFF1 only if this initialized pointer remains current'),snapshot_after_copy_only=True,physical_memory_validity_proved=False),mutation_boundary=dict(reset_handoff_PC=0x18730,nominal_ROM_entry=0x40000,registration_PC=0x8fcc,initializer_still_current_at_registration_proved=False,opaque_calls_intervene=True,candidate_service_registration_may_assign_handles=True,all_possible_writers_closed=False,direct_GP_first64_scan=dict(captured_current_instructions=instruction_count,scope='only opcodeSTORE with rs1=GP and immediate0..63 in current638 code',matches=direct_stores,does_not_include=['reset SW througha1 alias','register-derived address aliases','PCREL/absolute pointer stores','copy destinations from arguments','resident effects','interrupts or uncaptured/dynamic execution']),explicit_alias_counterexample=dict(PC=0x186d2,raw_hex=raw(0x186d2,4).hex(),operation='SW t0,0(a1) with a1=GP+offset; direct-GP scan cannot establish absence of writes'),record_pointer_last_use_closed=False,why='Unknown callees may read beyond candidate structs or preserve pointers in caller-saved registers/own state; header prototypes do not prove actual reads, writes or retention.'),private_RO_carrier_conditions=['Separate private observed-byte identities only:12B role snapshot,13B AD-like payload,12B service snapshot; never one40B object or include three unrequested trailing zero bytes.','Keep all three original canonical names true UND; do not use same numericVA as original ABI/provider proof.','Raw callback pointer words are addresses with unknown call/argument/return ABI. Future symbolicR32 or fixed-original-VA handling must be explicit and independently checked; no silent raw-pointer relocation.','Candidate sizeof12 and declaredAD length13 support conditional snapshot/carrier proposals, not original object extent or resident read-domain closure.','Do not substitute the initialized64B attribute snapshot for live registration RAM; require a separately stated unchanged-memory assumption or actual provider proof.'],limits=['No target ROM jump words/library or physical metadata was supplied.','No original callback invocation or full lifetime/alias/IRQ invariant is proved.','Header layout and parameter names are candidates, not target ABI verification.'],script_sha256=sha(Path(__file__).read_bytes()),r2=dict(path=str(R2),sha256=sha(R2.read_bytes())),target_executed=False,CPU_stepper=False,emulation=False,network=False,hardware=False,native_provider_generated=False,native_BIN=False,target_ready=False,ota_verified=False)
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();need(a.write!=a.check,'Choose-mode')
    if a.write:need(not(HERE/'seal.json').exists(),'Do-not-write-sealed-scope')
    r=proof();raw=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
    if a.write:(HERE/'contract.json').write_bytes(raw)
    else:need((HERE/'contract.json').read_bytes()==raw,'Readonly-byte-exact-registration-contract')
    print(json.dumps(dict(passed=True,readonly_byte_exact=a.check,contract_sha256=sha(raw),canonical_UND_preserved=3,attribute_snapshot_count=4,candidate_only=True)))
if __name__=='__main__':main()
