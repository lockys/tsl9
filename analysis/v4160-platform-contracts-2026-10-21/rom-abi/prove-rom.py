"""Bounded original ROM-boundary evidence; static decoding, never a CPU runner."""
import argparse, collections, hashlib, importlib.util, json, struct, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PROJECT=W/'experiments/tsl9-v4160-startup'
RECEIPT=PROJECT/'build/data-anchor-extension-6120e1adb9f944db95d8a72ddfd9e955/gatt-ingress-verification.json'
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
SDK=W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h'
MANIFEST=SDK.parent/'official-source-manifest.json'
REG=W/'apk-analysis/tsl9-v4160-residual-image-2026-10-21/registration-contract'
INTEGRATION=REG.parent/'integration-review'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
sha=lambda b:hashlib.sha256(b).hexdigest()

def need(c,s):
    if not c:raise ValueError(s)

def module(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def proof():
    b=FW.read_bytes();need(len(b)==76800 and sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Fixed-original-ID2966')
    need(sha(RECEIPT.read_bytes())=='be0d6250d6934e05d141c1c9ba69cf7c3fc9d7668cc85d83413dfdb9b3595b29','Actual-current640-receipt')
    need(sha(READER.read_bytes())=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Pinned-independent-ELF-reader')
    h=module('rom_boundary_independent_ELF',READER);r=json.loads(RECEIPT.read_bytes());e=h.ELF32(r['modes']['c']['integrated_object']);w=h.ELF32(RECEIPT.parent/'c/ADDRESS-WITNESS-ONLY.elf')
    need(sha(e.raw)==r['modes']['c']['integrated_sha256']=='65eb6581e6855ad15771fd3d0348c9d192de19253dbde46f94a7c3a962db03d7' and sha(w.raw)==r['modes']['c']['numeric_witness_sha256']=='06d6ebd4f3fd889d24248624ff6e7d7ab2927817dcc6e7c0730b8d768d196ed8','Actual-current640-artifacts')
    for mode in ('c','cpp'):
        need(Path(r['modes'][mode]['integrated_object']).read_bytes()==e.raw and (RECEIPT.parent/mode/'ADDRESS-WITNESS-ONLY.elf').read_bytes()==w.raw,'Both-language-actual-object-and-witness-equality')
    need(len(r['allocations'])==640 and len(e.relocations)==8107 and len(e.und())==31,'Exact-current-scope')
    need(sha((INTEGRATION/'review.json').read_bytes())=='d325e2e6ce59aa0adb0cf1206fd9e9e542ee99feaccf26443a914d6f66c40b0c' and sha((INTEGRATION/'final-audit.json').read_bytes())=='4a69c8e1253a9c978898daa6557cca4c6be79968dcb003b94f7bf45c33da734d','Sealed-independent-current640-review')
    need(sha((REG/'contract.json').read_bytes())=='58643b60e35a8f8d2af156c2d23e6c2484947fbac1b76312c943f213fcf8c5f9' and sha((REG/'seal.json').read_bytes())=='a0cfbf58128bfc1f062643a49754d0942e5d9dc1868f6b22e5fa75a0a9763eed','Sealed-registration-proof-reference')
    reg=json.loads((REG/'contract.json').read_bytes())
    for name,member in json.loads((REG/'seal.json').read_bytes())['members'].items():
        data=(REG/name).read_bytes();need(len(data)==member['bytes'] and sha(data)==member['sha256'],'Every-registration-sealed-member')
    raw=lambda pc,n:b[pc-0x8000:pc-0x8000+n]
    rows={};inventory=[];indirect=[];offsets={0x3c,0x48,0x4c,0x130,0x174,0x1a4}
    for name,a in r['allocations'].items():
        if a['kind']!='code':continue
        data=e.bysection[name]['data'];off=0;previous=[]
        while off<len(data):
            width=4 if int.from_bytes(data[off:off+2],'little')&3==3 else 2;pc=a['originalVA']+off;z=data[off:off+width];v=int.from_bytes(z,'little')
            need(len(z)==width and z==raw(pc,width) and pc not in rows,'Unique-current-original-code-instruction-partition');rows[pc]=z
            j=h.indirect(pc,width,v)
            if j:indirect.append(j)
            load=None
            if width==4 and v&0x707f==0x2003:load=((v>>7)&31,(v>>15)&31,h.signed(v>>20,12),'LW')
            if width==2 and v&0xe003==0x4000:
                load=(8+((v>>2)&7),8+((v>>7)&7),((v>>6)&1)*4+((v>>10)&7)*8+((v>>5)&1)*64,'C.LW')
            if load and load[2] in offsets:
                rd,base,imm,kind=load;near=[q for q in previous if q[1]==4 and q[2]&127==0x37 and(q[2]>>7)&31==base and q[2]&0xfffff000==0x40000]
                adjacent=bool(previous and previous[-1] in near)
                inventory.append(dict(PC=pc,raw_hex=z.hex(),section=name,encoding=kind,destination_register=rd,base_register=base,immediate=imm,read_width=4,nominal_slot_if_base_40000=0x40000+imm,adjacent_matching_LUI_PC=previous[-1][0]if adjacent else None,nearby_matching_LUI_PCs=[q[0]for q in near],nearby_search_max_instructions=14,nominal_address_unconditional=False,why_conditional='Base value/dominance/call preservation and arbitrary entry are not inferred by this syntactic inventory.'))
            previous.append((pc,width,v));previous=previous[-14:];off+=width
    need(collections.Counter(j['kind']for j in indirect)==collections.Counter({'indirect-call':288,'non-return-indirect-jump':76,'return-via-ra':544}),'Actual-current-indirect-counts')
    def word(pc,changed=None):
        if changed and pc in changed:return changed[pc]
        return int.from_bytes(rows[pc],'little')
    def critical(changed=None):
        get=lambda pc:word(pc,changed)
        def lui(pc,rd,value):
            v=get(pc);need(v&127==0x37 and(v>>7)&31==rd and v&0xfffff000==value,'Critical-LUI-register-value')
        def lw(pc,rd,base,imm):
            v=get(pc);need(v&0x707f==0x2003 and(v>>7)&31==rd and(v>>15)&31==base and h.signed(v>>20,12)==imm,'Critical-LW-width-register-slot')
        def ci(pc,rs,link):
            v=get(pc);need(v==((0x9002 if link else 0x8002)|(rs<<7)),'Critical-C-JALR-or-JR-link-register')
        def pair(pc):
            hi,lo=get(pc),get(pc+4);need(hi&127==0x17 and lo&0x707f==0x13 and(hi>>7)&31==(lo>>15)&31,'Critical-raw-AUIPC-ADDI-pair');return(pc+h.signed(hi&0xfffff000,32)+h.signed(lo>>20,12))&0xffffffff
        v=get(0x18730);need(h.direct(0x18730,4,v)==(17,0x40000)and(v>>7)&31==0,'Reset-JAL-x0-handoff-with-no-new-link')
        v=get(0x1872c);need(v&0x7f==0x73 and(v>>12)&7==1 and(v>>7)&31==0 and(v>>15)&31==5 and v>>20==0x341 and pair(0x18724)==0x9008,'Reset-CSR341-written9008-does-not-prove-ROM-return')
        lui(0x818c,18,0x20000000);lw(0x8198,15,18,0);ci(0x819c,15,True)
        lui(0xa37c,15,0x40000);lw(0xa380,6,15,0x48);ci(0xa38c,6,False)
        v=get(0xa388);need(get(0xa384)==0x4615 and get(0xa386)==0x4581 and v&0x707f==0x13 and(v>>7)&31==10 and(v>>15)&31==3 and h.signed(v>>20,12)==172,'Memset-like-tail-exact-a2-5-a1-0-a0-GP172')
        lui(0x82a8,15,0x40000);lw(0x82ac,6,15,0x4c);ci(0x82ca,6,False);need(h.direct(0x82d0,2,get(0x82d0))==(45,0x82ca),'Both-copy-modes-share-the-original-JR-boundary')
        need(pair(0x82b6)==0x2000c1b8 and get(0x82c0)==0x4631 and h.direct(0x82c4,2,get(0x82c4))==(44,0x82cc),'Copy-like-twelve-byte-mode-branch')
        v=get(0x82b2);need(get(0x82b0)==0x47b1 and v&127==0x33 and(v>>7)&31==11 and(v>>12)&7==0 and(v>>15)&31==11 and(v>>20)&31==15 and v>>25==1,'Original-low32-index-times12-MUL')
        need({pc:get(pc)for pc in(0x82be,0x82c2,0x82c6,0x82c8,0x82cc,0x82ce)}=={0x82be:0x8732,0x82c2:0x97ae,0x82c6:0x85be,0x82c8:0x853a,0x82cc:0x85ba,0x82ce:0x853e},'Original-copy-pointer-routing-and-preserved-entrya2')
        lui(0x11d62,22,0x40000);lw(0x11d66,15,22,0x3c);ci(0x11d76,15,True)
        need(pair(0x11d6e)==0x1a600 and get(0x11d6a)==0x4619 and get(0x11d6c)==0x85d6,'Compare-like-exact-six-byte-arguments')
        v=get(0x11d78);need(h.direct(0x11d78,4,v)==(16,0x11ee4)and(v>>12)&7==0 and(v>>15)&31==10 and(v>>20)&31==0,'Caller-tests-only-zero-versus-nonzero')
    critical()
    negatives=[]
    for label,pc,mutated in [('handoff_invents_link',0x18730,word(0x18730)|(1<<7)),('wrong_slot40048_to4004c',0xa380,word(0xa380)+(4<<20)),('tail_changed_to_linking_call',0xa38c,word(0xa38c)|0x1000),('callee_register_changed',0x11d76,word(0x11d76)^(1<<7))]:
        try:critical({pc:mutated})
        except ValueError as error:reason=str(error)
        else:raise ValueError('Accepted-static-critical-mutant:'+label)
        negatives.append(dict(case=label,PC=pc,original_raw_hex=rows[pc].hex(),mutated_raw_hex=mutated.to_bytes(len(rows[pc]),'little').hex(),rejected_by_same_raw_operand_predicate=reason,whole_firmware_hash_gate_used=False,target_executed=False))
    contexts=[]
    for name,start,end in [('reset-handoff',0x186aa,0x18734),('low-RAM-dispatch-loop',0x8180,0x81aa),('copy-like-mode-wrapper',0x82a8,0x82d2),('zero-fill-like-tail',0xa37c,0xa38e),('compare-like-call',0x11d62,0x11d7c),('registry-cross-call-base',0x907a,0x90b0)]:
        q=subprocess.run([str(R2),'-q','-a','riscv','-b','32','-m','0x8000','-e','scr.color=0','-c',f'pDj {end-start} @ {start}; q',str(FW)],capture_output=True,timeout=25,check=False);need(q.returncode==0,'Static-r2-view');pc=start;out=[]
        for z in json.loads(q.stdout):
            need(z['addr']==pc and z['bytes']==rows[pc].hex()and z['size']==len(rows[pc])and z['type']!='ill','Original-r2-view-actual-current-ELF');out.append(dict(PC=pc,raw_hex=z['bytes'],bytes=z['size'],disassembly=z['opcode']));pc+=z['size']
        need(pc==end,'View-exact-instruction-boundaries');contexts.append(dict(name=name,originalVA=start,end_exclusive=end,bytes=end-start,sha256=sha(raw(start,end-start)),instructions=out,original_C_function_extent_claimed=False))
    source=SDK.read_bytes();need(sha(source)=='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e','Candidate-header-identity');lines=source.decode('utf-8',errors='replace').splitlines();origin=next(x for x in json.loads(MANIFEST.read_bytes())if x.get('filename')==SDK.name);need(origin['sha256']==sha(source)and'not TSL9 board proof'in origin['role'],'Candidate-origin-does-not-prove-target')
    candidates=[]
    for slot,index,name,prototype in [(0x4003c,2,'tmos_memcmp','BOOL(const void*,const void*,uint32_t); candidate TRUE same/FALSE different'),(0x40048,5,'tmos_memset','void(void*,uint8_t,uint32_t)'),(0x4004c,6,'tmos_memcpy','void(void*,const void*,uint32_t)'),(0x40130,63,'GATTServApp_RegisterService','bStatus_t(gattAttribute_t*,uint16_t,uint8_t,gattServiceCBs_t*)'),(0x40174,80,'GAPRole_SetParameter','bStatus_t(uint16_t,uint16_t,void*)'),(0x401a4,92,'GAPRole_PeripheralStartDevice','bStatus_t(uint8_t,gapBondCBs_t*,gapRolesCBs_t*)')]:
        at=next(i for i,line in enumerate(lines)if line.lstrip().startswith('#define')and name in line.split());text=' '.join(lines[at:at+2])if name=='GATTServApp_RegisterService'else lines[at];need('BLE_LIB_JT('+str(index)+')'in text and 0x40034+4*index==slot,'Candidate-slot-index-formula');candidates.append(dict(nominal_slot=slot,index=index,name=name,candidate_prototype=prototype,header_line=at+1,header_text=text,actual_target_ABI_proved=False))
    need(any('BLE_LibInit' in x and 'BLE_LIB_JT(28)' in x for x in lines),'BLE-LibInit-is-candidate400A4-not40000')
    rom=e.symbol('__tsl9v4160_rom_entry');numerical=w.symbol('__tsl9v4160_rom_entry');need((rom['index'],rom['value'],rom['type'],rom['size'])==(0,0,0,0)and(numerical['index'],numerical['value'],numerical['type'],numerical['size'])==(0xfff1,0x40000,0,0),'True-UND-versus-address-only-witness')
    resident_overlaps=[dict(section=n,**a)for n,a in r['allocations'].items()if max(a['originalVA'],0x40000)<min(a['originalVA']+a['bytes'],0x70000)];need(not resident_overlaps,'No-target-resident-storage-in-current640')
    interfaces=[dict(sourcePC=0x18730,kind='direct_nonlinking_handoff',target=0x40000,pre_effect='CSR341=9008 only after clock returns; no proof resident uses it',new_link_register=False,caller_return_contract='not supplied'),dict(sourcePC=0x819c,kind='indirect_linking_call',target_expression_if_s2_retained='read32(20000000) & ~1',base_condition='First visit from8180 has explicit LUI; repeated visits require s2 preserved across unknown calls.',known_argument_registers={},argument_values='live context, no new argument setup in immediate load/call pair',return_continuation=0x819e,clobbers_or_RAM_installation_proved=False),dict(sourcePC=0xa38c,kind='indirect_nonlinking_tail',slot=0x40048,known_argument_registers={'a0':'GP+172 modulo2^32','a1':0,'a2':5},result='delegated; no local return-value normalization',memory_effect_proved=False),dict(sourcePC=0x82ca,shared_local_jump_PC=0x82d0,kind='indirect_nonlinking_tail',slot=0x4004c,known_argument_registers={'a2':12,'a0/a1':'entrya0 != 0: dst=entrya2/src=low32(2000C1B8+low32(12*entrya1)); else reverse'},index_bound_proved=False,memory_effect_proved=False),dict(sourcePC=0x11d76,kind='indirect_linking_call',slot=0x4003c,known_argument_registers={'a0':0x1a600,'a1':'live s5','a2':6},return_continuation=0x11d78,result_consumer='branch iff raw returned a0==0; nonzero case falls through',BOOL_width_or_memory_effect_proved=False)]
    return dict(schema='ID2966-current640-bounded-ROM-ABI-v1',passed=True,source=dict(path=str(FW),sha256=sha(b),bytes=len(b),model_base=0x8000),baseline=dict(receipt=str(RECEIPT),sha256=sha(RECEIPT.read_bytes()),allocation_sections=640,semantic_RELA=8107,UND=31,actual_object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),independent_review_sha256=sha((INTEGRATION/'review.json').read_bytes())),source_map=contexts,critical_interfaces=interfaces,selected_load_inventory=inventory,selected_load_inventory_counts={hex(k):sum(x['immediate']==k for x in inventory)for k in sorted(offsets)},inventory_scope='Every current640 instruction; only LW/C.LW with selected immediate offsets. Immediate matching is NOT a complete ROM-reference inventory or a proof the base actually equals40000.',registration_reference=dict(path=str(REG/'contract.json'),sha256=sha((REG/'contract.json').read_bytes()),seal_sha256=sha((REG/'seal.json').read_bytes()),calls=[x for x in reg['calls']if x['record']is not None],three_canonical_still_UND=all(x['canonical']in e.und()for x in reg['records']),ABI_still_unknown=True),candidate_sdk=dict(header=str(SDK),sha256=sha(source),origin_manifest=str(MANIFEST),origin_manifest_sha256=sha(MANIFEST.read_bytes()),origin=origin,function_table_base=0x40034,UUID_table_base=0x40008,BLE_LibInit_nominal_slot=0x400a4,reset_entry_is_not_BLE_LibInit=True,slots=candidates,target_resident_identity_proved=False),provider_gap=dict(actual_rom_symbol={k:rom[k]for k in('name','index','value','type','size','binding','other')},numeric_witness_rom_symbol={k:numerical[k]for k in('name','index','value','type','size','binding','other')},actual_resident_allocations=resident_overlaps,original_pointer_words_available=False,low_RAM_installation_provider_proved=False,saved_candidate_or_official_origin_is_target_provider=False),minimal_C_CPP_description=dict(recommendation='Use a numeric boundary event containing sourcePC, transfer kind/link behavior, slot address if established, raw target word if a provider supplies it, and known/unknown a0..a7. A host synthetic backend may model effects explicitly; do not cast candidate prototypes to target function pointers.',preserve='live overlapping memory and partial effects; known args are raw register words, no width narrowing unless caller instruction does it',unknown='all undocumented register/CSR/memory effects, callee preservation, errors, synchronous callbacks, IRQ ordering and return behavior'),negative_raw_operands=negatives,limits=['Nominal slot equation does not supply original pointer words, code, memory effects or ABI.','A matching prior LUI is only syntax/context; arbitrary direct entry, branch dominance and preservation across calls remain separate obligations.','Existing registration proof is referenced unchanged; no record carrier or original canonical provider was added.','An APP BIN may encode the observed call instructions but execution still needs the matching resident entry, slot words, low RAM setup and ABI.','Candidate BOOL-style comparison is not an observed libc signed memcmp contract.'],script_sha256=sha(Path(__file__).read_bytes()),reader_sha256=sha(READER.read_bytes()),r2_sha256=sha(R2.read_bytes()),target_executed=False,emulation=False,CPU_stepper=False,network=False,hardware=False,model_implemented=False,provider_generated=False,native_BIN=False,target_ready=False,ota_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');args=p.parse_args();need(args.write!=args.check,'Choose-mode')
    if args.write:need(not(HERE/'seal.json').exists(),'No-writes-after-seal')
    report=proof();data=(json.dumps(report,sort_keys=True,indent=2)+'\n').encode()
    if args.write:(HERE/'ledger.json').write_bytes(data)
    else:
        need((HERE/'ledger.json').read_bytes()==data,'Readonly-byte-exact-ledger')
        if(HERE/'seal.json').exists():
            s=json.loads((HERE/'seal.json').read_bytes());need(s['passed']and s['sealed']and s['ledger_sha256']==sha(data),'Ledger-seal-binding')
            for n,v in s['members'].items():
                z=(HERE/n).read_bytes();need(len(z)==v['bytes']and sha(z)==v['sha256'],'Readonly-sealed-member')
    print(json.dumps(dict(passed=True,readonly_byte_exact=args.check,ledger_sha256=sha(data),selected_loads=len(report['selected_load_inventory']),negative_raw_checks=len(report['negative_raw_operands']),actual_provider_generated=False)))
if __name__=='__main__':main()
