"""Bounded original-instruction/ELF metadata analysis; never executes RV32."""
import argparse, collections, hashlib, json, runpy, struct
from pathlib import Path

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT=ROOT/'build/finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json'
READER=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
OLD_REPORT=W/'apk-analysis/tsl9-ota-image-contract-2026-10-21/native-image-review/report.json'
CONSUMER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/literal-consumers/review.json'
START,END,TABLE=0x114E2,0x119C8,0x1A548
RANGES=[(0x10CE0,0x10D2E),(0x11266,0x11356),(START,0x11544),(0x11544,END)]
sha=lambda b:hashlib.sha256(b).hexdigest()
load=lambda p:json.loads(p.read_bytes())
enc=lambda j:(json.dumps(j,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
sx=lambda v,n:v-(1<<n) if v&(1<<(n-1)) else v
rel=lambda p:Path(p).resolve().relative_to(W).as_posix()

def direct(pc,n,w):
    if n==4 and w&127==0x6f:
        imm=((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12
        return 17,pc+sx(imm,21),((w>>7)&31)!=0
    if n==4 and w&127==0x63:
        imm=((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11
        return 16,pc+sx(imm,13),False
    if n==2 and w&3==1 and w>>13 in (1,5):
        imm=((w>>12)&1)<<11|((w>>11)&1)<<4|((w>>9)&3)<<8|((w>>8)&1)<<10|((w>>7)&1)<<6|((w>>6)&1)<<7|((w>>3)&7)<<1|((w>>2)&1)<<5
        return 45,pc+sx(imm,12),w>>13==1
    if n==2 and w&3==1 and w>>13 in (6,7):
        imm=((w>>12)&1)<<8|((w>>10)&3)<<3|((w>>5)&3)<<6|((w>>3)&3)<<1|((w>>2)&1)<<5
        return 44,pc+sx(imm,9),False
    return None

def words(raw,a,b):
    pc=a
    while pc<b:
        h=struct.unpack_from('<H',raw,pc-0x8000)[0]
        n=4 if h&3==3 else 2
        assert pc+n<=b and (n==2 or h&31!=31),'bounded RV32I/C instruction width'
        yield pc,n,int.from_bytes(raw[pc-0x8000:pc-0x8000+n],'little')
        pc+=n

def derive():
    raw=FW.read_bytes();assert len(raw)==76800 and sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert sha(RECEIPT.read_bytes())=='19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45'
    assert sha(READER.read_bytes())=='735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
    assert sha(OLD_REPORT.read_bytes())=='aa2355be765efc8a63b2b9a36c417d7846838507fd01220fcf1b3a55b9e0e94f'
    r=load(RECEIPT);assert r['passed'] and len(r['allocations'])==651
    alloc=r['allocations'];parsed=runpy.run_path(str(READER),run_name='sealed_ELF_parser_only')
    units={}
    for mode in ('c','cpp'):
        p=Path(r['modes'][mode]['integrated_object']);assert sha(p.read_bytes())==r['modes'][mode]['integrated_sha256']
        e=parsed['elf'](p);assert e['kind']==1 and len(e['relas'])==8107 and len(parsed['und'](e))==23
        units[mode]=dict(path=rel(p),sha256=sha(p.read_bytes()))
    obj=parsed['elf'](Path(r['modes']['c']['integrated_object']))
    witness=parsed['elf'](Path(r['modes']['c']['integrated_object']).parent/'ADDRESS-WITNESS-ONLY.elf')
    assert sha(witness['raw'])==r['modes']['c']['numeric_witness_sha256']
    def coverage(address):
        return [(name,a) for name,a in alloc.items() if a['originalVA']<=address<a['originalVA']+a['bytes']]
    def providers(address,code=False):
        out=[]
        for s in obj['symbols']:
            if not s['name'] or not(0<s['section']<len(obj['sections'])):continue
            sec=obj['sections'][s['section']]
            if sec['name'] not in alloc:continue
            a=alloc[sec['name']]
            if code and a['kind']!='code':continue
            va=a['originalVA']+s['value']
            if va==address and s['bind']==1:
                out.append(dict(name=s['name'],elf_type=s['type'],size=s['size'],bind=s['bind'],other=s['other'],section=sec['name'],section_offset=s['value']))
        return out
    rows=load(HERE/'gap-linear-r2.json')+load(HERE/'callee-10ce0-r2.json')+load(HERE/'callee-11266-r2.json');ops={}
    for x in rows:
        pc=x['addr']
        if not any(a<=pc<b for a,b in RANGES):continue
        n=x['size'];b=bytes.fromhex(x['bytes'])
        assert b==raw[pc-0x8000:pc-0x8000+n] and len(b)==n
        ops[pc]=x
    actual=sorted(t for a,b in RANGES for t in words(raw,a,b));assert len(actual)==len(ops)
    assert all(pc in ops and ops[pc]['size']==n for pc,n,v in actual)
    assert all(not coverage(pc) for a,b in RANGES for pc in range(a,b))
    tablebytes=raw[TABLE-0x8000:TABLE-0x8000+68]
    cases=[dict(index=i,word_hex=tablebytes[4*i:4*i+4].hex(),signed_delta=struct.unpack_from('<i',tablebytes,4*i)[0],target=(TABLE+struct.unpack_from('<i',tablebytes,4*i)[0])&0xffffffff)for i in range(17)]
    assert all(c['target'] in ops for c in cases)
    owner=coverage(TABLE);assert len(owner)==1
    name,a=owner[0];assert a['originalVA']==0x1A547 and a['bytes']==191 and a['kind']=='RO'
    sec=obj['byname'][name];wsec=witness['byname'][name]
    assert sec['data']==wsec['data']==raw[0x1A547-0x8000:0x1A606-0x8000]
    assert not any(x['section']==name for x in obj['relas'])
    controls=[];pairs=[];instructions=[];indirect=[]
    for pc,n,v in actual:
        op=ops[pc];t=direct(pc,n,v);successors=[];flow='linear'
        if t:
            typ,target,call=t;assert target==op['jump']
            flow='direct_call' if call else 'conditional_branch' if typ in (16,44) else 'direct_jump'
            existing_storage=[dict(section=cn,originalVA=ca['originalVA'],bytes=ca['bytes'],kind=ca['kind'],target_offset=target-ca['originalVA'])for cn,ca in coverage(target)] if target not in ops else []
            controls.append(dict(pc=pc,raw_hex=op['bytes'],bytes=n,relocation_type=typ,target=target,call=call,internal=target in ops,existing_providers=providers(target,True)if target not in ops else [],existing_storage=existing_storage))
            if call:successors=[pc+n]
            elif typ in (16,44):successors=[target,pc+n]
            else:successors=[target] if target in ops else []
        elif op['type']=='ret':flow='return'
        elif pc==0x1156E:flow='guarded_relative_table_jump';successors=sorted({c['target']for c in cases})
        elif op['type']=='rjmp':flow='unknown_indirect_tail';indirect.append(dict(pc=pc,raw_hex=op['bytes'],flow=flow,nominal_slot=0x40058));successors=[]
        elif op['type']=='ucall':flow='unknown_indirect_call';indirect.append(dict(pc=pc,raw_hex=op['bytes'],flow=flow));successors=[pc+n]
        else:successors=[pc+n]
        if n==4 and v&127==0x17:
            lowpc=pc+4;low=int.from_bytes(raw[lowpc-0x8000:lowpc-0x8000+4],'little');opc=low&127
            assert opc in (3,0x13,0x23,0x67) and (low>>15)&31==(v>>7)&31
            imm=((low>>25)<<5)|((low>>7)&31) if opc==0x23 else low>>20
            target=(pc+(v&0xfffff000)+sx(imm,12))&0xffffffff
            covers=coverage(target);assert len(covers)==1
            cn,ca=covers[0]
            pairs.append(dict(HI_PC=pc,LOW_PC=lowpc,HI_type=23,LOW_type=25 if opc==0x23 else 24,LOW_kind='S'if opc==0x23 else'I',target=target,raw_hex=raw[pc-0x8000:pc-0x8000+8].hex(),existing_section=cn,section_offset=target-ca['originalVA'],storage_kind=ca['kind'],existing_point_providers=providers(target,ca['kind']=='code')))
        instructions.append(dict(addr=pc,size=n,bytes=op['bytes'],opcode=op['opcode'],type=op['type'],flow=flow,successors=successors))
    assert all(c['internal'] or c['existing_providers'] or c['target']==0x110F8 and c['existing_storage'] for c in controls)
    # All bytes, including cold paths after the first RET, are selected by actual CFG.
    def visit(entry):
        seen=set();q=[entry]
        ins={x['addr']:x for x in instructions}
        while q:
            pc=q.pop()
            if pc in seen:continue
            assert pc in ins;seen.add(pc)
            q.extend(ins[pc]['successors'])
        return sorted(seen)
    roots=[dict(entry=a,end_exclusive=b,bytes=b-a,sha256=sha(raw[a-0x8000:b-0x8000]),instruction_count=sum(a<=pc<b for pc in ops),reachable_instruction_PCs=visit(a),canonical_ABI_proved=False)for a,b in RANGES]
    visited=set().union(*(set(x['reachable_instruction_PCs'])for x in roots))
    assert visited==set(ops) and sum(ops[x]['size']for x in visited)==1572
    # Direct raw instructions and adjacent own-register AUIPC/LOW references from all current executable sections.
    current_controls=[];current_pairs=[];count=0;all_current_controls=[]
    for cn,ca in alloc.items():
        if ca['kind']!='code':continue
        end=ca['originalVA']+ca['bytes']
        for pc,n,v in words(raw,ca['originalVA'],end):
            count+=1;t=direct(pc,n,v)
            if t:
                item=dict(pc=pc,type=t[0],target=t[1],section=cn,raw_hex=raw[pc-0x8000:pc-0x8000+n].hex());all_current_controls.append(item)
                if START<=t[1]<END:current_controls.append(item)
            if n==4 and v&127==0x17 and pc+8<=end:
                lo=struct.unpack_from('<I',raw,pc-0x8000+4)[0];opcode=lo&127
                if opcode in(3,0x13,0x23,0x67)and(lo>>15)&31==(v>>7)&31:
                    imm=((lo>>25)<<5)|((lo>>7)&31)if opcode==0x23 else lo>>20
                    target=(pc+(v&0xfffff000)+sx(imm,12))&0xffffffff
                    if START<=target<END:current_pairs.append(dict(HI_PC=pc,LOW_PC=pc+4,target=target,section=cn))
    assert count==24025 and not current_controls and not current_pairs
    old_gatt=obj['byname']['.text.tsl9v4160.gatt_ingress_110f8']
    old_label=next(s for s in obj['symbols'] if s['name']=='__tsl9v4160_gatt_code_11252')
    assert(old_label['section'],old_label['value'],old_label['type'],old_label['size'],old_label['bind'],old_label['other'])==(old_gatt['index'],346,0,0,1,0)
    assert old_label['value']-346==0 and next(words(raw,0x110F8,0x11266))[0]==0x110F8
    local110=next(s for s in obj['symbols'] if s['name']=='.Lgatt_ingress_000110f8')
    assert(local110['section'],local110['value'],local110['bind'],local110['type'],local110['size'])==(old_gatt['index'],0,0,0,0)
    exact_pointer_sites={str(t):[off+0x8000 for off in range(len(raw)-3)if raw[off:off+4]==struct.pack('<I',t)]for t in (START,0x11544)}
    assert exact_pointer_sites[str(0x11544)]==[0x1A678] and exact_pointer_sites[str(START)]==[]
    consumer=load(CONSUMER)
    ref=next(x for x in consumer['literal_ledger']if x['target']==0x1A674)
    assert(ref['HI_PC'],ref['LOW_PC'],ref['call_PC'])==(0x12372,0x12376,0x12382)
    for x in ref['context']:
        assert bytes.fromhex(x['raw_hex'])==raw[x['va']-0x8000:x['va']-0x8000+x['bytes']]
    guard_addresses=[0x11544,0x11548,0x1154A,0x1154E,0x11552,0x11556,0x11558,0x1155A,0x1156A,0x1156E]
    guard={pc:ops[pc]['bytes']for pc in guard_addresses}
    assert guard=={0x11544:'83472500',0x11548:'4147',0x1154A:'636ef746',0x1154E:'17970000',0x11552:'1307a7ff',0x11556:'8a07',0x11558:'ba97',0x1155A:'9c43',0x1156A:'ba97',0x1156E:'8287'}
    bypass=[x for x in all_current_controls+controls if 0x11544<x['target']<=0x1156E and not 0x11544<=x['pc']<=0x1156E]
    assert not bypass
    pins={rel(p):sha(p.read_bytes())for p in(FW,RECEIPT,READER,OLD_REPORT,CONSUMER,HERE/'gap-linear-r2.json',HERE/'callee-10ce0-r2.json',HERE/'callee-11266-r2.json')}
    counts=dict(code_bytes=1572,original_gap_code_bytes=1254,necessary_callee_code_bytes=318,physical_code_units=4,instructions=len(ops),direct_control_relocations=len(controls),PCREL_pairs=len(pairs),PCREL_relocations=2*len(pairs),proposed_new_semantic_RELA=len(controls)+2*len(pairs),indirect_calls=sum(x['flow']=='unknown_indirect_call'for x in indirect),unknown_indirect_tails=sum(x['flow']=='unknown_indirect_tail'for x in indirect),guarded_table_jumps=1,returns=sum(x['flow']=='return'for x in instructions),unvisited_bytes=0)
    return dict(schema='TSL9-ID2966-source-bound-gap-code-proposal-v1',passed=True,blocking_findings=[],inputs=pins,baseline_units=units,baseline_allocations=651,baseline_RELA=8107,baseline_named_UND=23,gap=dict(start=START,end_exclusive=END,bytes=1254,source_sha256=sha(raw[START-0x8000:END-0x8000]),existing_code_overlap_bytes=0),roots=roots,instructions=instructions,direct_controls=controls,normal_PCREL_pairs=pairs,counts=counts,existing_code_reference_110f8=dict(section='.text.tsl9v4160.gatt_ingress_110f8',originalVA=0x110F8,bytes=366,target_section_offset=0,existing_global=providers(0x11252,True),existing_global_offset=346,selected_existing_global_addend=-346,selected_reference='__tsl9v4160_gatt_code_11252 - 346',target_is_verified_instruction_start=True,target_raw_hex=raw[0x110F8-0x8000:0x110FA-0x8000].hex(),existing_local_entry_label=local110,new_alias_or_view_required=False,new_storage_bytes=0,original_C_ABI_proved=False),excluded_adjacent_source=dict(start=0x10D2E,end_exclusive=0x10D60,bytes=50,entry_root_CFG_reaches_these_bytes=False,padding_proved=False,first_ret_PC=0x10D2E,separate_prologue_PC=0x10D30),existing_fixed_table=dict(jump_PC=0x1156E,table_base=TABLE,index_source_PC=0x11544,index_source='LBU payload[2]',unsigned_guard_PC=0x1154A,allowed_indices=list(range(17)),word_count=17,bytes=68,sha256=sha(tablebytes),cases=cases,unique_targets=len({x['target']for x in cases}),guard_instruction_raw=guard,current_known_guard_bypass=bypass,owner_section=name,owner_originalVA=0x1A547,owner_bytes=191,owner_sha256=sha(sec['data']),owner_global_symbols=[s for s in obj['symbols']if s['bind']==1 and s['section']==sec['index']],table_offset_in_owner=1,prefix_bytes=1,suffix_bytes=122,current_owner_RELA=0,proposed_new_table_RELA=0,encoding='fixed original signed LE32 delta; destination = (base + delta) mod 2^32',placement_must_remain_original_VA=True,symbolic_table_closure=False),current_ingress=dict(captured_code_instructions_scanned=count,captured_direct_controls_to_gap=current_controls,captured_adjacent_own_AUIPC_LOW_to_gap=current_pairs,exact_LE32_pointer_occurrences=exact_pointer_sites,pointer_site_1a678=dict(raw_hex=raw[0x1A678-0x8000:0x1A67C-0x8000].hex(),value=0x11544,base_argument=0x1A674,actual_caller_HI_PC=0x12372,actual_caller_LOW_PC=0x12376,actual_indirect_call_PC=0x12382,nominal_callee_slot=0x401B0,pointer_in_a2=True,actual_callee_dereference_or_invocation_proved=False)),limits=['Machine CFG reachability is conditional on entry and normal-return paths; no execution occurred.','No existing captured direct caller reaches the gap. 11544 pointer is in a region passed to an opaque resident slot; its invocation/ABI remains unproved.','Only current captured direct and adjacent own-register AUIPC/LOW references were searched for ingress; unknown indirect aliases and uncaptured original code are not globally closed.','All indirect calls and one ROM-slot tail remain unknown; retaining their original instructions does not validate resident slot identities.','Keep existing191B RO storage/metadata and original numerics exactly; this proposal does not add symbolic table relocations.','Own helper labels may describe conditional instruction storage; do not define opaque canonical symbols or invent C signatures.'],native_modified=False,D_modified=False,target_executed=False,emulation=False,network=False,hardware=False,BIN_generated=False)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');ap.add_argument('--check',action='store_true');a=ap.parse_args()
    assert a.write!=a.check,'select --write or --check'
    value=derive();data=enc(value);path=HERE/'proposal.json'
    if a.write:
        assert not(HERE/'final-audit.json').exists(),'sealed scope is immutable'
        path.write_bytes(data)
    else:assert path.read_bytes()==data,'byte-exact readonly replay'
    print(json.dumps(dict(passed=True,readonly=not a.write,proposal=str(path),sha256=sha(data),counts=value['counts'])))
if __name__=='__main__':main()
