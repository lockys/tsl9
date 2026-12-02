"""Finite BF84/BF86/BF88 state/alias review, not a global writer closure."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;ROOT=W/'experiments/tsl9-v4160-startup'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    proofpath=OUT/'local-read-proof.json';assert SHA(proofpath.read_bytes())=='02cfe1168354229678c1ed0b46eb0b7687719eb07429a307bc70153591d5fc7d';proof=load(proofpath);image=Path(proof['source']['path']).read_bytes();assert SHA(image)==proof['source']['sha256'];receipt=load(proof['baseline_receipt']['path']);spec=load(proof['specification']['path']);alloc=receipt['allocations'];b=lambda p,n:image[p-0x8000:p-0x8000+n];word=lambda p:int.from_bytes(b(p,4),'little')
    parser=Path(proof['ELF_reader']['path']);assert SHA(parser.read_bytes())==proof['ELF_reader']['sha256'];ns={'Path':Path,'struct':struct,'SHA':SHA};t=ast.parse(parser.read_text());exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name in('elf','normalized')],type_ignores=[]),str(parser),'exec'),ns)
    critical={0xEE40:'83d78714',0xEE48:'03572714',0xEE54:'63e5e702',0xEE7E:'5840',0xEE80:'8607',0xEE84:'ba97',0xEE86:'03d60700',0xEFB8:'232af7fc',0xEFBC:'c547',0xEFC6:'2312f7fc',0xF004:'2324f7f8',0xF008:'93075003',0xF0B0:'b7070400',0xF0B4:'03a38704',0xF0B8:'3146',0xF0BA:'8145',0xF0BC:'17d5ff1f',0xF0C0:'130585ec',0xF0C4:'0283'}
    for p,h in critical.items():assert b(p,len(h)//2).hex()==h
    for pc,rd in[(0xEE40,15),(0xEE48,14)]:z=word(pc);assert z&0x707f==0x5003 and z>>7&31==rd
    z=word(0xEE54);assert z&127==0x63 and z>>12&7==6 and z>>15&31==15 and z>>20&31==14
    z=word(0xEE86);assert z&0x707f==0x5003 and z>>7&31==12 and z>>15&31==15
    def pair(pc,store=False):
        hi,lo=word(pc),word(pc+4);imm=SX((lo>>25)<<5|(lo>>7&31),12)if store else SX(lo>>20,12)
        assert hi&127==0x17 and lo>>15&31==hi>>7&31
        return(pc+(hi&0xfffff000)+imm)&0xffffffff
    assert pair(0xEE3C)==pair(0xEE4C)==pair(0xF0BC)==0x2000BF84 and pair(0xEE44)==0x2000BF86 and pair(0xEFB4,True)==pair(0xF000,True)==0x2000BF88
    # ROM slot lookup and register arguments are observed; its memory effects are not inferred from a vendor API name.
    assert word(0xF0B0)&0xfffff000==0x40000 and word(0xF0B4)&0x707f==0x2003 and word(0xF0B4)>>7&31==6 and word(0xF0B4)>>15&31==15 and SX(word(0xF0B4)>>20,12)==72
    assert int.from_bytes(b(0xF0C4,2),'little')==0x8302
    modes={}
    for mode,m in receipt['modes'].items():
        e=ns['elf'](m['integrated_object']);assert e['sha256']==m['integrated_sha256'];norm=lambda r:ns['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        state_refs=[]
        for r in e['relocations']:
            target=norm(r)
            if r['type']!=23 or not 0x2000BF84<=target<0x2000BF8C:continue
            pc=alloc[r['section']]['originalVA']+r['offset'];lo=word(pc+4);opcode=lo&127;assert opcode in(3,0x13,0x23)
            low=next(x for x in e['relocations']if x['section']==r['section']and x['offset']==r['offset']+4 and x['type']==(25 if opcode==0x23 else 24))
            assert pair(pc,opcode==0x23)==target
            state_refs.append(dict(HI_PC=pc,LOW_PC=pc+4,numeric_target=target,HI=r,LOW=low,raw_pair_hex=b(pc,8).hex(),low_opcode=opcode,low_funct3=lo>>12&7,role='direct_store_operand'if opcode==0x23 else'direct_load_operand'if opcode==3 else'address_alias_materialization'))
        exact_pointer_stores=[r for r in state_refs if r['numeric_target']==0x2000BF88 and r['low_opcode']==0x23]
        assert {r['LOW_PC']for r in exact_pointer_stores}=={0xEFB8,0xF004}and all(r['low_funct3']==2 for r in exact_pointer_stores)
        aliases=[r for r in state_refs if r['low_opcode']==0x13];assert any(r['HI_PC']==0xF0BC for r in aliases)and any(r['HI_PC']==0xEE4C for r in aliases)
        canonical=[]
        for addr,pc in[(0x1A430,0xEFAC),(0x1A454,0xEFEE),(0x1A478,0xEFF8)]:
            name=f'__tsl9v4160_address_{addr:x}';s=e['symbol'][name];assert(s['index'],s['type'],s['size'],s['value'])==(0,0,0,0)
            refs=[r for r in e['relocations']if r['target']==name];assert len(refs)==1 and refs[0]['type']==23 and alloc[refs[0]['section']]['originalVA']+refs[0]['offset']==pc and pair(pc)==addr;canonical.append(dict(address=addr,actual_UND_symbol=s,reference=refs[0],HI_PC=pc))
        modes[mode]=dict(actual_object=m['integrated_object'],object_sha256=e['sha256'],current598_exact_HI_state_window_refs=state_refs,represented_direct_pointer_stores=exact_pointer_stores,represented_state_address_aliases=aliases,canonical_sources=canonical)
    prior=W/'apk-analysis/tsl9-v4160-callback-bodies-2026-10-20/materialized-review/review.json';assert SHA(prior.read_bytes())=='e3a52835ccec2cc2f64dec016a4b42104a7000844684bafbebf71c0e4663131d';setters=load(prior)['pointer_setters'];assert [(x['address'],x['limit'])for x in setters]==[(0x1A430,17),(0x1A454,17),(0x1A478,53)]
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');wins=[(0xEE30,0xEE9A),(0xEFAC,0xF00E),(0xF0B0,0xF0C6),(0xF016,0xF058)];cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in wins)+'; q',proof['source']['path']];text=subprocess.run(cmd,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;contexts=[]
    for a,z in wins:
        while pos<len(text)and text[pos].isspace():pos+=1
        rows,pos=jd.raw_decode(text,pos);pc=a
        for row in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and'invalid'not in row['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    out=dict(schema='ID2966-BF88-finite-state-and-opaque-alias-review-v1',passed=True,blocking_findings=[],source=proof['source'],baseline_receipt=proof['baseline_receipt'],modes=modes,scope='Only represented current598 HI/ownLOW operands whose numeric target isBF84..BF8B, plus explicitlocalbase+4 and namedsetter/consumer/opaquealias paths. Not all rawimage or indirectwriters.',local_state=dict(counter_address=0x2000BF84,counter_width=2,limit_address=0x2000BF86,limit_width=2,pointer_address=0x2000BF88,pointer_width=4,counter_load_PC=0xEE40,limit_load_PC=0xEE48,unsigned_guard_PC=0xEE54,pointer_alias_base_PC=0xEE4C,pointer_load_PC=0xEE7E,pointer_load_offset_from_state_base=4,read_PC=0xEE86,read_width=2,read_condition='sampled_u16_counter < sampled_u16_limit',max_sampled_limit=65535,max_reading_counter=65534,maximum_read_bytes_if_source_pointer_fixed=131070,global_pointer_values_closed=False),known_setters=setters,conditional_per_source_extents=[dict(base=x['address'],observed_limit=x['limit'],conditional_bytes=x['limit']*2,only_if_selected_pointer_and_limit_unchanged_and_coherent=True,global_bound_proved=False)for x in setters],opaque_state_alias=dict(entry=0xF0B0,ROM_slot_load_PC=0xF0B4,numeric_ROM_slot=0x40048,jump_PC=0xF0C4,target_register=6,argument_a0=0x2000BF84,argument_a1=0,argument_a2=12,a0_HI_PC=0xF0BC,register_constants_are_not_write_extent_proof=True,resident_ROM_body_and_ABI_unknown=True,may_overlap_counter_limit_pointer_fields_under_unknown_effects=True,no_specific_memory_effect_asserted=True),raw_r2_contexts=contexts,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),prior_per_pointer_setter_proof=dict(path=str(prior),sha256=SHA(prior.read_bytes())),reader_core_proof=dict(path=str(proofpath),sha256=SHA(proofpath.read_bytes())),checker_sha256=SHA(Path(__file__).read_bytes()),closure=dict(entire_lifetime_writer_or_alias_closure=False,only_two_pointer_writers_proved=False,per_pointer_17_17_53_invariant=False,read_carrier_proposed=False,keep_all_three_canonical_UND=True,actual_bad_runtime_access_observed=False),limits=['Exact-HI statewindow scan is not an absenceproof for aliases, widercopies, callerinputs, IRQ/ROM writes or uncapturedcode.','Inputregisters and memoryargument values do not establish the opaqueROM ABI, evenwhen resemblinga familiarfill operation.','Knownsetterbranch values17/17/53 do not prove globalstatepair ordering or lifetimebounds.','No newprovider/sourcebytes/objectextent orhardware behavior is supplied.'],provider_generated=False,generic_modified=False,target_execution=False,emulation=False,network=False,hardware=False,native_bin=False,target_ready=False,ota_verified=False)
    (OUT/'bf88-review.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,known_pointer_store_PCs=['EFB8','F004'],opaque_state_alias_PC='F0C4',global_closure=False,keep_three_UND=True)))
if __name__=='__main__':main()
