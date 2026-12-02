"""Original static literal consumers and actual existing-RO identities; never target execution."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;ROOT=W/'experiments/tsl9-v4160-startup'
BUILD=ROOT/'build/data-anchor-extension-a137702d5f1041ec919699a600e75a60'
TRIAGE=W/'apk-analysis/tsl9-v4160-opaque-contracts-2026-10-21/body-triage/triage.json'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    image=FW.read_bytes();assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    b=lambda p,n:image[p-0x8000:p-0x8000+n];word=lambda p:int.from_bytes(b(p,4),'little')
    assert SHA(TRIAGE.read_bytes())=='3a9aed2516b41f40274f668bb5d1ac4a983a61ab269847ed40bd41c3f85fe7ad'
    tr=load(TRIAGE);g=next(x for x in tr['graphs']if x['entry']==0x119C8);rows=g['instructions'];by={x['va']:x for x in rows}
    assert g['bytes']==2878 and len(rows)==912 and g['hole_bytes']==0
    decoder=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';assert SHA(decoder.read_bytes())=='0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b'
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(decoder.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(decoder),'exec'),ns)
    for row in rows:
        pc=row['va'];assert b(pc,row['bytes']).hex()==row['raw_hex'];n,k,edges,call=ns['flow'](pc)
        assert n==row['bytes']and k==row['flow']and edges==row['successors']
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; pDj 2878 @ 0x119C8; q',str(FW)]
    rr=json.loads(subprocess.run(cmd,capture_output=True,check=True).stdout.decode());assert len(rr)==912
    for actual,expected in zip(rr,rows):assert(actual['addr'],actual['size'],actual['bytes'],actual['disasm'])==(expected['va'],expected['bytes'],expected['raw_hex'],expected['disassembly'])
    pairs=[]
    for row in rows:
        pc=row['va']
        if row['bytes']!=4 or word(pc)&127!=0x17:continue
        hi,lo=word(pc),word(pc+4);op=lo&127;rd=hi>>7&31;assert op in(3,0x13,0x23)and lo>>15&31==rd
        imm=SX((lo>>25)<<5|(lo>>7&31),12)if op==0x23 else SX(lo>>20,12);target=(pc+(hi&0xfffff000)+imm)&0xffffffff
        declared=next(x for x in tr['normal_PCREL_pairs']if x['highPC']==pc)
        assert declared['lowPC']==pc+4 and declared['target']==target and declared['high_raw_hex']==b(pc,4).hex()and declared['low_raw_hex']==b(pc+4,4).hex()
        pairs.append(dict(HI_PC=pc,LOW_PC=pc+4,target=target,register=rd,low_opcode=op,raw_hex=b(pc,8).hex()))
    flash=[x for x in pairs if x['target']<0x20000000];assert len(flash)==18
    literals=[x for x in flash if x['target']!=0x9508];assert len(literals)==17 and len({x['target']for x in literals})==17
    rp=BUILD/'verification.json';assert SHA(rp.read_bytes())=='b7c1f42a25b5cc7b1824ae58a8764d7357865f4e31d285527f3c7b5e55712515';receipt=load(rp);alloc=receipt['allocations'];assert len(alloc)==600
    sp=ROOT/'evidence/conditional-dispatcher-integration.json';spec=load(sp);assert SHA(sp.read_bytes())==receipt['source_files']['evidence\\conditional-dispatcher-integration.json']
    parser=W/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py';assert SHA(parser.read_bytes())=='db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f'
    en={'Path':Path,'struct':struct,'SHA':SHA};tree=ast.parse(parser.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('elf','normalized')],type_ignores=[]),str(parser),'exec'),en)
    modes={};storage_metadata=None
    for mode,m in receipt['modes'].items():
        e=en['elf'](m['integrated_object']);assert e['sha256']==m['integrated_sha256']=='84f4fc69f68be42e6e1301ddcda407fbd2be37b30d275eb49296ab69e3dff836'and len(e['relocations'])==6679
        und={x['name']:x for x in e['symbols']if x['index']==0 and x['name']};assert len(und)==23 and set(und)==set(spec['expected_undefined_symbols'])
        metadata=[]
        for name,a in alloc.items():
            if a['kind']!='RO' or not(a['originalVA']<0x1A680 and a['originalVA']+a['bytes']>0x1A4F4):continue
            sec=e['byname'][name];assert sec['type']==1 and sec['flags']==2 and sec['size']==a['bytes']and sec['data']==b(a['originalVA'],a['bytes'])
            syms=[x for x in e['symbols']if x['name']and x['index']==sec['index']and x['type']in(0,1)]
            assert any(x['type']==1 and x['size']==a['bytes']and x['value']==0 for x in syms)
            metadata.append(dict(section=name,originalVA=a['originalVA'],end_exclusive=a['originalVA']+a['bytes'],bytes=a['bytes'],type=sec['type'],flags=sec['flags'],alignment=sec['align'],index=sec['index'],sha256=SHA(sec['data']),symbols=syms))
        if storage_metadata is None:storage_metadata=metadata
        else:assert metadata==storage_metadata
        norm=lambda r:en['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        ingress=[]
        for r in e['relocations']:
            v=norm(r);pc=alloc[r['section']]['originalVA']+r['offset']
            if 0x119C8<=v<0x12506 and r['type']in(1,16,17,23,35,44,45):ingress.append(dict(source_PC=pc,target_VA=v,relocation=r,entry_or_interior='entry'if v==0x119C8 else'interior'))
        assert all(x['target_VA']==0x119C8 for x in ingress)
        modes[mode]=dict(path=m['integrated_object'],sha256=e['sha256'],RELA_count=6679,UND_count=23,all_original_canonical_UND_preserved=True,current_known_external_relocated_ingress=ingress,known_relative_table_ADD_targets_checked=sum(r['type']==35 for r in e['relocations']),existing_9508_storage=[dict(section=n,**a)for n,a in alloc.items()if a['originalVA']<=0x9508<a['originalVA']+a['bytes']])
    # Decode actual LI a2 immediately preceding the simple pointer blocks, rather than interpreting it as a length.
    def li_a2(pc):
        row=by[pc];v=int.from_bytes(b(pc,row['bytes']),'little')
        if row['bytes']==2:
            assert v&3==1 and v>>13==2 and v>>7&31==12
            return SX((v>>12&1)<<5|(v>>2&31),6)
        assert v&0x707f==0x13 and v>>15&31==0 and v>>7&31==12
        return SX(v>>20,12)
    ledger=[]
    for item in literals:
        pc=item['HI_PC'];target=item['target'];covered=[dict(**s,point_offset=target-s['originalVA'],remaining_captured_bytes_from_point=s['end_exclusive']-target)for s in storage_metadata if s['originalVA']<=target<s['end_exclusive']]
        assert len(covered)<=1
        context=[x for x in rows if pc-8<=x['va']<pc+24]
        if target==0x1A638:
            kind='local_derived_pointer_argument_to_unknown_indirect_callee';call=0x1205E;a2=6;pointer_register=11
        elif target in(0x1A668,0x1A674):
            kind='direct_pointer_argument_to_unknown_indirect_callee';call=0x12382;a2='pointer to1A674, not length';pointer_register=item['register']
        else:
            kind='direct_pointer_argument_to_unknown_indirect_callee';call=pc+8;a2=li_a2(pc-4);pointer_register=10
            assert item['register']==10 and by[pc-2]['raw_hex']=='d685'
        assert b(call,2).hex()=='8297'
        ledger.append(dict(**item,classification=kind,call_PC=call,pointer_register_at_call=pointer_register,observed_a2_register_value=a2,observed_a2_is_not_proved_read_length=True,existing_storage_point_coverage=covered,address_identity_can_reuse_storage_without_extending_read_contract=bool(covered),actual_local_literal_dereference_PC=None,local_read_width_proved=False,callee_read_extent_closed=False,new_carrier_proposed=False,context=context))
    assert sum(bool(x['existing_storage_point_coverage'])for x in ledger)==9
    # Raw loop/dataflow constraints only: the unknown callee may change registers/memory.
    critical={0x1202E:'938ac114',0x12032:'014a',0x12036:'178c0000',0x1203A:'130c2c60',0x1203E:'994c',0x12040:'370d0400',0x12044:'914b',0x12046:'83c70a00',0x1204A:'93151a00',0x1204E:'1946',0x12050:'be95',0x12052:'b3859503',0x12056:'8327cd03',0x1205A:'4e85',0x1205C:'e295',0x1205E:'8297',0x12060:'15cd',0x1209C:'23800a00',0x120A0:'050a',0x120A2:'850a',0x120A4:'e3117afb'}
    for pc,raw in critical.items():assert b(pc,len(raw)//2).hex()==raw
    v=word(0x12046);assert v&0x707f==0x4003 and v>>7&31==15 and v>>15&31==21 and SX(v>>20,12)==0
    v=word(0x12052);assert v&0xfe00707f==0x02000033 and v>>7&31==11 and v>>15&31==11 and v>>20&31==25
    offsets=sorted({6*(2*i+u)for i in range(4)for u in range(256)});assert offsets==list(range(0,1567,6))
    index_proof=dict(base=0x1A638,materialization_PC=0x12036,sampled_U8_read_PC=0x12046,RAM_sample_base='gp+332+i',RAM_sample_address_assuming_known_gp=0x2000414C,read_width_of_RAM_sample=1,local_iteration_i=[0,1,2,3],derived_pointer_formula='1A638 + 6*(2*i + sampled_U8)',derived_pointer_offset_values=offsets,min_pointer_VA=0x1A638,max_pointer_VA=0x1A638+1566,first_iteration_before_any_call_after_initialization=dict(i=0,offsets=list(range(0,1531,6)),min_pointer_VA=0x1A638,max_pointer_VA=0x1AC32,scope='straight local initialization path; no small first-sample invariant proved'),caller_a2_value=6,callee_read_width_proved=False,read_of_sample_precedes_later_zero_store_PC=0x1209C,post_call_store_does_not_bound_first_sample=True,domain_conditional_on=['Execution follows the shown initialization and loop edges.','Unknown indirect call preserves the saved base/index/constants needed for subsequent iterations; no ABI proof supplied.','No arbitrary interior/dynamic entry or concurrent alias mutation is assumed closed.'],raw_instructions=[by[p]for p in critical],image_end_exclusive=0x1AC00,generated_pointer_range_can_exceed_saved_image=True,actual_memory_access_outside_image_observed=False,carrier_proposed=False)
    code_pair=next(x for x in flash if x['target']==0x9508);assert ns['flow'](0x1234C)[3]['target']==0x9124
    code_context=[x for x in rows if 0x1233C<=x['va']<0x12350]
    codepointer=dict(**code_pair,direct_call_PC=0x1234C,callee=0x9124,context=code_context,classification='passed a0 as registry input to existing9124; conditional registry consumer evidence is retained, not a new ABI proof',no_new_body_or_function_signature_generated=True)
    prior=W/'apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/consumer-proof/seeds.json';assert SHA(prior.read_bytes())=='5a762db08b49c6664502b4a899539de945dac3d9e6712ce2f361fed8db96c46a';seedproof=load(prior)
    for p,h in[(0x9040,'d443'),(0x9042,'81ce'),(0x9058,'8296'),(0x9166,'c8c3'),(0x921C,'c8c3')]:
        assert b(p,2).hex()==h
        name,a=next((n,a)for n,a in alloc.items()if a['kind']=='code'and a['originalVA']<=p<p+2<=a['originalVA']+a['bytes'])
        assert e['byname'][name]['data']==b(a['originalVA'],a['bytes'])
    appcmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; pDj 22 @ 0x1101E; pDj 24 @ 0x13D0C; q',str(FW)]
    text=subprocess.run(appcmd,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;appendix_rows=[]
    for start,end in[(0x1101E,0x11034),(0x13D0C,0x13D24)]:
        while pos<len(text)and text[pos].isspace():pos+=1
        ar,pos=jd.raw_decode(text,pos);pc=start
        for row in ar:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2
            assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and'invalid'not in row['disasm'];pc+=n
        assert pc==end;appendix_rows.extend(ar)
    additional=[]
    for pc,target,cp in[(0x11026,0x960E,0x11030),(0x13D18,0x13EB4,0x13D20)]:
        h,l=word(pc),word(pc+4);assert h&127==0x17 and h>>7&31==10 and l&0x707f==0x13 and l>>7&31==l>>15&31==10 and(pc+(h&0xfffff000)+SX(l>>20,12))&0xffffffff==target
        n,k,edges,call=ns['flow'](cp);assert(call and call['target']==0x9124)or(k=='direct_jump'and edges==[0x9124])
        storage=[dict(section=n,**a)for n,a in alloc.items()if a['originalVA']<=target<a['originalVA']+a['bytes']]
        additional.append(dict(HI_PC=pc,LOW_PC=pc+4,target=target,raw_pair_hex=b(pc,8).hex(),registry_transfer_PC=cp,registry_transfer_raw_hex=b(cp,n).hex(),registry_target=0x9124,input_a0=target,input_a1=0,input_a2=100 if target==0x960E else'100 or10 from135E6 result branch',input_a3=0 if target==0x960E else's0',existing_storage=storage,conditional_callable=True,conditions=['9124 takes a successful creation/store path, not merely an attempted registration.','Stored field is selected by901A and unchanged before9040 LW,9042 nonzero guard,9058 C.JALR a3.','Resident invocation, arbitrary aliases, global lifetime and original C ABI are not proved.'],new_body_needed_for_conditional_capture=not bool(storage),not_a_literal_data_extent_proof=True))
    assert additional[0]['existing_storage']and not additional[1]['existing_storage']
    appendix=dict(additional_registry_inputs=additional,raw_r2_instructions=appendix_rows,r2_command=appcmd,prior_conditional_registry_consumer_proof=dict(path=str(prior),sha256=SHA(prior.read_bytes()),registration_to_call=seedproof['registration_to_call']),current600_consumer_bytes_rechecked=True)
    out=dict(schema='ID2966-119C8-literal-consumers-current600-v1',passed=True,blocking_findings=[],source=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(rp),sha256=SHA(rp.read_bytes())),specification=dict(path=str(sp),sha256=SHA(sp.read_bytes())),conditional_CFG=dict(path=str(TRIAGE),sha256=SHA(TRIAGE.read_bytes()),entry=0x119C8,bytes=2878,instructions=912,entry_condition_not_original_ABI=True),ELF_reader=dict(path=str(parser),sha256=SHA(parser.read_bytes())),raw_flow_decoder=dict(path=str(decoder),sha256=SHA(decoder.read_bytes())),r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),modes=modes,normal_pair_count=len(pairs),non_RAM_pair_count=18,RO_address_count=17,codepointer_count=1,covered_RO_address_count=9,uncovered_RO_address_count=8,existing_RO_metadata=storage_metadata,literal_ledger=ledger,derived_pointer_1a638=index_proof,codepointer_9508=codepointer,all_pairs=pairs,raw_r2_instructions=rr,checker_sha256=SHA(Path(__file__).read_bytes()),conclusion=dict(new_finite_read_carriers=0,all_23_current_canonical_UND_preserved=True,new_address_views_do_not_prove_callee_read_extent=True,no_NUL_or_neighbor_object_extent_assumed=True),limits=['A literal address within existing RO permits a numeric section-relative address identity, not an extension of the old consumer contract or a whole C object claim.','None of the shown RO pointer arguments has a directly observed local byte/word read before being passed to an unknown callee.','Local register constants and bounded pointer arithmetic do not prove an opaque API reads that width or accepts that pointer.','Conditional body entry, unknown ABI/register preservation, dynamic ingress, retained aliases, IRQ/global lifetime and resident code remain open.','No other BIN bytes or SDK API assumptions were used.'],native_generated=False,ROOT_modified=False,target_execution=False,emulation=False,network=False,hardware=False,BIN_generated=False,target_ready=False)
    out['additional_registry_input_appendix']=appendix
    (OUT/'review.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    views=[]
    for x in ledger:
        if not x['existing_storage_point_coverage']:continue
        s=x['existing_storage_point_coverage'][0];obj=next(y for y in s['symbols']if y['type']==1 and y['binding']==1 and y['size']==s['bytes']and y['value']==0)
        views.append(dict(address=x['target'],HI_PC=x['HI_PC'],section=s['section'],OBJECT_symbol=obj['name'],OBJECT_type=1,OBJECT_bytes=s['bytes'],section_type=1,section_flags=2,section_source_sha256=s['sha256'],offset=x['target']-s['originalVA'],remaining_captured_bytes_from_point=s['remaining_captured_bytes_from_point'],numeric_NOTYPE_size0_address_view_only=True,callee_read_extent_closed=False))
    sm=dict(schema='ID2966-119C8-existing-RO-point-identity-map-v1',passed=True,review_sha256=SHA((OUT/'review.json').read_bytes()),actual_baseline_UND_count=23,actual_baseline_all_23_canonical_UND_preserved=True,existing_storage_point_views=views,new_module_unprovided_literal_addresses=[x['target']for x in ledger if not x['existing_storage_point_coverage']],these_eight_are_new_module_obligations_not_already_actual_baseline_UND=True,new_finite_carriers=0,no_new_read_extent_claim=True)
    (OUT/'storage-map.json').write_text(json.dumps(sm,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,normal_pairs=len(pairs),non_RAM_pairs=18,RO_addresses=17,covered_base_addresses=9,uncovered_base_addresses=8,new_carriers=0)))
if __name__=='__main__':main()
