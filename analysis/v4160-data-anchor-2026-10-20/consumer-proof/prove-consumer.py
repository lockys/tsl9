"""Offline raw/ELF bounded consumer proof, not an RV32 executor or emulator."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;ROOT=W/'experiments/tsl9-v4160-startup'
BUILD=ROOT/'build/table-extension-c0d5de329b174882b7261bdce816e4ab'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    OUT.mkdir(parents=True,exist_ok=True);image=FW.read_bytes();assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    rp=BUILD/'verification.json';assert SHA(rp.read_bytes())=='d4317cde86dbfcb0d5d0822119c7a9d5d9767af9789e0559fe26e89396fb22e8';receipt=load(rp);spec=load(ROOT/'evidence/callback-bodies-integration.json')
    assert SHA((ROOT/'evidence/callback-bodies-integration.json').read_bytes())==receipt['source_files']['evidence\\callback-bodies-integration.json']
    parser=W/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py';assert SHA(parser.read_bytes())=='db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f'
    ns={'Path':Path,'struct':struct,'SHA':SHA};tree=ast.parse(parser.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('elf','normalized')],type_ignores=[]),str(parser),'exec'),ns)
    dec=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';assert SHA(dec.read_bytes())=='0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b'
    fn={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(dec.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(dec),'exec'),fn);flow=fn['flow']
    b=lambda p,n:image[p-0x8000:p-0x8000+n];word=lambda p:int.from_bytes(b(p,4),'little');alloc=receipt['allocations'];assert len(alloc)==549
    expected={0xF9EC:'93874105',0xF9F0:'9c43',0xF9F2:'03c70700',0xF9F6:'1d8b',0xF9F8:'0dc7',0xF9FA:'97b60000',0xF9FE:'9386e615',0xFA02:'3697',0xFA04:'83470700'}
    def raw_predicate(im):
        bb=lambda p,n:im[p-0x8000:p-0x8000+n]
        for pc,hx in expected.items():assert bb(pc,len(hx)//2).hex()==hx
        z=int.from_bytes(bb(0xF9F2,4),'little');assert z&0x707f==0x4003 and z>>7&31==14 and z>>15&31==15 and SX(z>>20,12)==0
        z=int.from_bytes(bb(0xF9F6,2),'little');assert z&3==1 and z>>13==4 and z>>10&3==2 and 8+(z>>7&7)==14 and SX((z>>12&1)<<5|(z>>2&31),6)==7
        hi,lo=struct.unpack('<II',bb(0xF9FA,8));assert hi&127==0x17 and hi>>7&31==13 and lo&0x707f==0x13 and lo>>7&31==lo>>15&31==13
        assert(0xF9FA+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff==0x1AB58
        add=int.from_bytes(bb(0xFA02,2),'little');assert add==0x9736 # C.ADD a4,a3, no scaling.
        z=int.from_bytes(bb(0xFA04,4),'little');assert z&0x707f==0x4003 and z>>7&31==15 and z>>15&31==14 and SX(z>>20,12)==0
        return True
    raw_predicate(image);assert flow(0xF9F8)[:3]==(2,'conditional_branch',[0xFA22,0xF9FA])
    nodes={};pending=[0xF9EC]
    while pending:
        pc=pending.pop()
        if pc in nodes:continue
        assert 0xF9EC<=pc<0xFA24;n,k,edges,call=flow(pc)
        nodes[pc]=dict(PC=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=k,successors=edges,call=call)
        if k=='direct_jump':assert edges==[0x13D48]
        else:pending.extend(edges)
    pred={p:set()for p in nodes}
    for pc,r in nodes.items():
        for q in r['successors']:
            if q in pred:pred[q].add(pc)
    dom={p:({0xF9EC}if p==0xF9EC else set(nodes))for p in nodes};changed=True
    while changed:
        changed=False
        for p in nodes:
            if p==0xF9EC:continue
            assert pred[p];d={p}|set.intersection(*(dom[q]for q in pred[p]))
            if d!=dom[p]:dom[p]=d;changed=True
    assert {0xF9F2,0xF9F6,0xF9F8,0xF9FA,0xF9FE,0xFA02}<=dom[0xFA04]
    # Finite bitvector consequence, after proving raw mask/register/branch, not executing original instructions.
    domain=sorted({x&7 for x in range(256)if x&7});assert domain==list(range(1,8))
    negatives=[]
    for source_byte,proposed_offset in[(0,0),(8,8),(255,8)]:
        rejected=False
        try:assert 0<=source_byte<=255 and source_byte&7 and proposed_offset==(source_byte&7)
        except AssertionError:rejected=True
        assert rejected;negatives.append(dict(case='forbidden_effective_offset_under_raw_mask_and_guard',source_byte=source_byte,proposed_offset=proposed_offset,rejected=True))
    for name,pc,hx in [('mask_widened_to15',0xF9F6,'3d8b'),('zero_guard_inverted',0xF9F8,'0de7'),('read_widened_to_LHU',0xFA04,'83570700'),('read_offset_changed',0xFA04,'83471700')]:
        im=bytearray(image);im[pc-0x8000:pc-0x8000+len(hx)//2]=bytes.fromhex(hx);rejected=False
        try:raw_predicate(im)
        except AssertionError:rejected=True
        assert rejected;negatives.append(dict(case=name,PC=pc,replacement_hex=hx,rejected=True))
    # A widened/bypassed domain is not accepted just because a list of desired offsets says1..7.
    ingress_unsafe=lambda target:target in{p for p in nodes if 0xF9F8<=p<=0xFA04}
    assert ingress_unsafe(0xF9FA)and ingress_unsafe(0xFA04)
    negatives.extend([dict(case='known_external_guard_bypass',target=t,rejected=ingress_unsafe(t))for t in(0xF9F8,0xF9FA,0xFA04)])
    modes={};all_references=None;relative_entries=None;oldcarrier=None
    for mode,m in receipt['modes'].items():
        e=ns['elf'](m['integrated_object']);assert e['sha256']==m['integrated_sha256']and len(e['relocations'])==6302
        for name,row in alloc.items():
            if row['kind']=='code':assert e['byname'][name]['data']==b(row['originalVA'],row['bytes'])
        norm=lambda r:ns['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        assert len(m['undefined_symbols'])==61 and '__tsl9v4160_address_1ab58'in m['undefined_symbols']
        symbol=e['symbol']['__tsl9v4160_address_1ab58'];assert(symbol['index'],symbol['type'],symbol['size'],symbol['value'])==(0,0,0,0)
        refs=[r for r in e['relocations']if r['target']=='__tsl9v4160_address_1ab58'];assert len(refs)==1
        hi=refs[0];assert hi['type']==23 and hi['addend']==0 and alloc[hi['section']]['originalVA']+hi['offset']==0xF9FA
        low=next(r for r in e['relocations']if r['section']==hi['section']and r['offset']==hi['offset']+4 and r['type']==24)
        anchor=e['symbols'][low['symbol_index']];assert low['addend']==0 and anchor['value']==hi['offset']and anchor['index']==e['byname'][hi['section']]['index']
        canonical=[dict(HI=hi,LOW=low,anchor=anchor,HI_PC=0xF9FA,LOW_PC=0xF9FE,register=13,raw_pair_hex=b(0xF9FA,8).hex(),consumer_ADD_PC=0xFA02,read_PC=0xFA04,consumer_passes_base_to_unknown_callee=False)]
        numeric=[dict(**r,sourcePC=alloc[r['section']]['originalVA']+r['offset'],numeric_target=norm(r))for r in e['relocations']if norm(r)==0x1AB58];assert len(numeric)==1 and numeric[0]['type']==23
        control=[];noncontrol=[]
        for r in e['relocations']:
            v=norm(r)
            if 0xF9EC<=v<0xFA24:
                record=dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],numeric_target=v,**r)
                (control if r['type']in(16,17,44,45)else noncontrol).append(record)
        external=[r for r in control if not 0xF9EC<=r['sourcePC']<0xFA24];assert len(external)==1 and external[0]['sourcePC']==0xD022 and external[0]['numeric_target']==0xF9EC
        assert not any(ingress_unsafe(r['numeric_target'])for r in external)
        assert all(r['type']==24 and r['numeric_target']==0xF9FA for r in noncontrol)
        sc='.rodata.tsl9v4160.readonly_view_1ab50';s=e['byname'][sc];o=e['symbol']['__tsl9v4160_readonly_view_1ab50'];view=e['symbol']['__tsl9v4160_address_1ab50']
        assert(s['type'],s['flags'],s['size'])==(1,2,8)and SHA(s['data'])=='c2a92efc4e6f1e319b443361f44ca5c728dc937d8ebda2bb8cd141a7a9f6a770'and s['data']==b(0x1AB50,8)
        assert(o['index'],o['type'],o['binding'],o['size'],o['value'])==(s['index'],1,1,8,0)
        assert(view['index'],view['type'],view['size'],view['value'])==(s['index'],0,0,0)
        for a in(0x13D48,0x135E6,0x13C4E):
            sy=e['symbol'][f'__tsl9v4160_call_{a:x}'];assert sy['type']==2 and 0<sy['index']<len(e['sections']);section=e['sections'][sy['index']]['name'];assert alloc[section]['originalVA']+sy['value']==a
        entries=[]
        for module in spec['modules']:
            plan=load(ROOT/module['plan']);assert SHA((ROOT/module['plan']).read_bytes())==module['plan_sha256']
            for x in plan.get('relative32_expressions',[]):
                rs=[r for r in e['relocations']if r['section']==x['section']and r['offset']==x['offset']and r['type']in(35,39)];assert len(rs)==2
                plus=next(r for r in rs if r['type']==35);minus=next(r for r in rs if r['type']==39)
                assert norm(plus)==(x['target_originalVA']+x['target_addend'])&0xffffffff and norm(minus)==(x['base_originalVA']+x['base_addend'])&0xffffffff
                assert(norm(plus)-norm(minus))&0xffffffff==x['original_u32']
                target=norm(plus)&0xfffffffe;assert not ingress_unsafe(target)
                entries.append(dict(section=x['section'],offset=x['offset'],raw_u32=x['original_u32'],raw_pre_JR_address=norm(plus),cleared_target=target,base=norm(minus),guard_bypass=False))
        assert len(entries)==534 and sum(r['type']==35 for r in e['relocations'])==sum(r['type']==39 for r in e['relocations'])==534
        modes[mode]=dict(object_path=m['integrated_object'],object_sha256=e['sha256'],actual_undefined_symbol=symbol,canonical_references=canonical,all_numeric_base_references=numeric,all_control_refs_into_local_consumer=control,noncontrol_refs_into_local_consumer=noncontrol,external_control_ingress=external,relative_entry_count=len(entries),old_carrier=dict(section=sc,section_index=s['index'],type=s['type'],flags=s['flags'],size=s['size'],align=s['align'],raw_hex=s['data'].hex(),sha256=SHA(s['data']),OBJECT=o,existing_NOTYPE_view=view))
        if all_references is None:all_references=canonical;relative_entries=entries;oldcarrier=modes[mode]['old_carrier']
        else:assert entries==relative_entries
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256']
    direct=[];fallthrough=[]
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            n,k,edges,call=flow(pc);targets=(edges if k=='direct_jump'else edges[:1]if k=='conditional_branch'else[])+([call['target']]if call and'target'in call else[])
            for target in targets:
                if 0xF9EC<=target<0xFA24 and not 0xF9EC<=pc<0xFA24:direct.append(dict(sourcePC=pc,target=target,raw_hex=b(pc,n).hex(),flow=k))
            if k=='linear'and pc+n in nodes and not 0xF9EC<=pc<0xFA24:fallthrough.append(dict(sourcePC=pc,target=pc+n))
            pc+=n
        assert pc==end
    assert len(direct)==1 and direct[0]['sourcePC']==0xD022 and direct[0]['target']==0xF9EC and not fallthrough
    selfproof=W/'apk-analysis/tsl9-v4160-direct-expansion-2026-10-20/dispatch-review/proof.json';assert SHA(selfproof.read_bytes())=='652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9';selfedges=load(selfproof)['computed_CFG_edges'];assert len(selfedges)==32 #31 dispatch edges plus linked local RET continuation.
    assert not any(ingress_unsafe(e['target'])for e in selfedges)
    # Finite live-pointer sinks beyond the local read. No source ABI clobber assumption is used.
    for pc,hx in[(0x13D48,'4111'),(0x13D4A,'06c6'),(0x135E6,'4167'),(0x135E8,'9796ff1f'),(0xD026,'2244'),(0xD028,'b240'),(0xD02A,'4101'),(0x13C4E,'4167'),(0x13C50,'9796ff1f')]:assert b(pc,len(hx)//2).hex()==hx
    assert flow(0xFA1E)[2]==[0x13D48]and flow(0x13D4C)[3]['target']==0x135E6 and flow(0xD022)[3]['target']==0xF9EC and flow(0xD02C)[2]==[0x13C4E]
    pointer_sinks=dict(tail_from_consumer=dict(sourcePC=0xFA1E,target=0x13D48,base_register=13,effective_pointer_register=14,first_direct_call_PC=0x13D4C,first_direct_call_target=0x135E6,callee_kills_effective_pointer_PC=0x135E6,callee_kills_base_PC=0x135E8,kills_before_memory_dereference_or_other_call=True),return_from_consumer=dict(return_PC=0xFA22,only_known_direct_caller_PC=0xD022,continuation_PC=0xD026,tail_PC=0xD02C,tail_target=0x13C4E,kills_effective_pointer_PC=0x13C4E,kills_base_PC=0x13C50,kills_before_memory_dereference_or_other_call=True),known_unbounded_callee_receives_live_base_without_prior_kill=False,arbitrary_dynamic_callers_or_register_aliases_excluded=False)
    overlap=lambda a,z:[dict(section=n,**x)for n,x in alloc.items()if a<x['originalVA']+x['bytes']and x['originalVA']<z]
    assert not overlap(0x1AB59,0x1AB60)and not overlap(0x1AB58,0x1AB59)
    fragment=dict(originalVA=0x1AB59,end_exclusive=0x1AB60,bytes=7,raw_hex=b(0x1AB59,7).hex(),sha256=SHA(b(0x1AB59,7)),ELF_type_required=1,flags_required=2,OBJECT_size_required=7,full_original_object_extent_proved=False)
    contract=dict(role='existing_data_anchor',address_symbol='__tsl9v4160_address_1ab58',originalVA=0x1AB58,section=oldcarrier['section'],section_originalVA=0x1AB50,section_offset=8,expected_symbol_type=0,expected_binding=1,expected_size=0,expected_visibility=0,section_relative=True,SHN_ABS_allowed=False,own_storage_bytes=0,exact_one_past_captured_carrier=True,original_C_same_object_proved=False,byte0_storage_proved=False,gap=dict(start=0x1AB58,end_exclusive=0x1AB59,bytes=1,allocate=False),required_observed_fragment=fragment,known_read_offsets=[1,2,3,4,5,6,7],read_width=1,forbidden_offsets=[0,8],not_existing_code_view=True,implemented_here=False)
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');windows=[(0xF9EC,0xFA24),(0x13D48,0x13D50),(0x135E6,0x135EC),(0xD022,0xD030),(0x13C4E,0x13C54)];cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in windows)+'; q',str(FW)]
    text=subprocess.run(cmd,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;contexts=[]
    for a,z in windows:
        while pos<len(text)and text[pos].isspace():pos+=1
        rows,pos=jd.raw_decode(text,pos);pc=a
        for row in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and'invalid'not in row['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    probe=W/'apk-analysis/tsl9-v4160-data-anchor-probe-2026-10-20';assert SHA((probe/'report.json').read_bytes())=='9fed57a52af241d7c9bab3af39de91b4f7d6062670984958511845f0e402d38b'and SHA((probe/'seal.json').read_bytes())=='36888f067a7b78510b65a6bc38e70a6f6dee0368b32f31205f797eaea22cb20a'
    out=dict(schema='ID2966-existing-data-anchor-1AB58-bounded-consumer-contract-v1',passed=True,blocking_findings=[],source=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(rp),sha256=SHA(rp.read_bytes())),specification=dict(path=str(ROOT/'evidence/callback-bodies-integration.json'),sha256=SHA((ROOT/'evidence/callback-bodies-integration.json').read_bytes())),modes=modes,actual_canonical_references=all_references,all_actual_numeric_base_references=modes['c']['all_numeric_base_references'],local_consumer=dict(entry=0xF9EC,end_exclusive=0xFA24,source_pointer_RAM_numeric_address=0x20004054,source_pointer_mutation_domain_unknown=True,source_byte_load_PC=0xF9F2,mask_PC=0xF9F6,mask=7,zero_guard_PC=0xF9F8,zero_exit=0xFA22,base_materialization_PC=0xF9FA,ADD_PC=0xFA02,read_PC=0xFA04,read_width=1,index_domain=domain,scale=1,effective_addresses=[0x1AB58+i for i in domain],normalizers_and_guard_dominate_read=True,read_dominators=sorted(dom[0xFA04]),CFG=[nodes[p]for p in sorted(nodes)]),current_known_ingress=dict(captured_allocations=549,raw_direct_instruction_scan_external_edges=direct,external_linear_fallthrough=fallthrough,actual_RELA_count_per_mode=6302,relative32_count=534,relative_entries=relative_entries,self_PC_computed_source_sites=[0x8556,0x85B6],self_PC_computed_edges=selfedges,self_PC_proof=dict(path=str(selfproof),sha256=SHA(selfproof.read_bytes())),known_guard_bypass=[]),old_carrier=oldcarrier,data_anchor_contract=contract,observed_fragment=fragment,pointer_liveness_sinks=pointer_sinks,negative_raw_or_known_ingress_fixtures=negatives,raw_r2_contexts=contexts,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),ELF_reader=dict(path=str(parser),sha256=SHA(parser.read_bytes()),AST_extracted_functions=['elf','normalized']),decoder=dict(path=str(dec),sha256=SHA(dec.read_bytes()),AST_extracted_functions=['cj','flow']),synthetic_probe=dict(report_path=str(probe/'report.json'),report_sha256=SHA((probe/'report.json').read_bytes()),seal_sha256=SHA((probe/'seal.json').read_bytes()),scope='ELF representation only; LOAD/file padding may cover the unallocated-section gap.'),limits=['Only current captured known incoming/control and represented materializations are scanned; arbitrary dynamic callers and raw-image aliases are not excluded.','Source pointer atGP+84 may mutate; LBU thenAND7 pluszero guard bounds the observed read without assuming its content lifetime.','Known live base/effective pointer sinks are killed by original instructions before their next use; no C ABI clobber assumption substitutes for these raw proofs.','Interrupt context/register corruption, runtime code mutation and opaque memory side effects are not proved absent.','One-past is a numeric captured-carrier anchor, not original C same-object provenance or byte0 allocation.','Gap may be covered byLOAD/file padding; no physical-unmapped claim, executable firmware or BIN.'],generic_modified=False,provider_generated=False,original_base_still_UND=True,target_execution=False,emulation=False,network=False,hardware=False,native_bin=False,target_ready=False,ota_verified=False,checker_sha256=SHA(Path(__file__).read_bytes()))
    (OUT/'contract.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,canonical_HI_refs=1,own_LOW_refs=1,read_offsets=domain,read_width=1,known_guard_bypass=0,relative_entries=534,self_PC_edges=len(selfedges),live_unknown_callee_escape=False)))
if __name__=='__main__':main()
