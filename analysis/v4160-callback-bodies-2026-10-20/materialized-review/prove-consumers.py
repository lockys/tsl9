"""Offline static raw/ELF consumer proof; no target execution or CPU stepper."""
from pathlib import Path
from collections import Counter
import ast,hashlib,importlib.util,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;ROOT=W/'experiments/tsl9-v4160-startup'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    rp=OUT/'raw-ledger.json';raw=load(rp);image=Path(raw['firmware']['path']).read_bytes();assert SHA(image)==raw['firmware']['sha256']
    previous=W/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/materialized-review/review.json';assert SHA(previous.read_bytes())=='c7f6480263a6d76315e4f6d06b91fb1a7f2dcf2b01809da1fad95ac397d97b77';prior=load(previous);old={e['address']:e for e in prior['ledger']}
    parser=W/'apk-analysis/tsl9-v4160-residual-code-2026-10-20/integration-review/review-artifacts.py';assert SHA(parser.read_bytes())=='db61e9179c72c49b934c45365a3a1e7cd5589ce7a4528aaa68e0b417aff1939f'
    ns={'Path':Path,'struct':struct,'SHA':SHA};tree=ast.parse(parser.read_text(encoding='utf-8'));exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('elf','normalized')],type_ignores=[]),str(parser),'exec'),ns)
    receipt=load(raw['baseline_receipt']['path']);spec=load(ROOT/'evidence/residual-code-integration.json');e=ns['elf'](raw['actual_C_object']['path']);alloc=receipt['allocations'];assert len(alloc)==547 and len(e['relocations'])==6258
    dp=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';assert SHA(dp.read_bytes())=='0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b'
    fn={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(dp.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(dp),'exec'),fn)
    b=lambda p,n:image[p-0x8000:p-0x8000+n];word=lambda p:int.from_bytes(b(p,4),'little')
    def pair(pc):
        hi,lo=struct.unpack('<II',b(pc,8));rd=hi>>7&31;assert hi&127==0x17 and lo&0x707f==0x13 and lo>>7&31==lo>>15&31==rd
        return rd,(pc+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff
    wrappers=[]
    for start,high,jump,target in[(0xF688,0xF68C,0xF6AC,0xF4D0),(0xF6BA,0xF6BE,0xF6DE,0xF4D0),(0xF6EC,0xF6F0,0xF710,0xF578),(0xF71E,0xF722,0xF742,0xF578)]:
        assert b(start,4).hex()=='ae862a86' and pair(high)==(15,target)
        # Every intervening instruction is a four-byte AUIPC/load/ADDI writing only a4/a1/a0.
        for pc in range(high+8,jump,4):
            z=word(pc);assert z&127 in(0x17,0x03,0x13) and z>>7&31 in(14,11,10)
        n,k,edges,call=fn['flow'](jump);assert n==4 and k=='direct_jump'and edges==[0xF47E]and call is None and word(jump)>>7&31==0
        assert any(r['target']==f'__tsl9v4160_address_{target:x}'and alloc[r['section']]['originalVA']+r['offset']==high and r['type']==23 for r in e['relocations'])
        wrappers.append(dict(entry=start,materialization_HI_PC=high,LOW_PC=high+4,address=target,register=15,tail_PC=jump,tail_target=0xF47E,raw_hex=b(start,jump+4-start).hex(),a5_preserved_to_tail=True,a2_from_entry_a0=True,a3_from_entry_a1=True))
    def callback_predicate(data):
        bb=lambda p,n:data[p-0x8000:p-0x8000+n]
        assert bb(0xF47E,32).hex()=='011122cc26ca06ce2380c5003284b6840dc209e7230005000145829781c42285'
        # Exact raw operands: C.BEQZ a2 to F4B0, C.BNEZ a4 to F49A; C.JALR a5 writes RA, continuation F49A.
        assert int.from_bytes(bb(0xF498,2),'little')==0x9782
        assert (int.from_bytes(bb(0xF498,2),'little')>>7)&31==15
        for pc,target in[(0xF68C,0xF4D0),(0xF6BE,0xF4D0),(0xF6F0,0xF578),(0xF722,0xF578)]:
            hi,lo=struct.unpack('<II',bb(pc,8));assert hi&127==0x17 and hi>>7&31==15 and lo&0x707f==0x13 and lo>>7&31==lo>>15&31==15 and(pc+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff==target
        return True
    callback_predicate(image)
    assert fn['flow'](0xF48E)[2][0]==0xF4B0 and fn['flow'](0xF490)[2][0]==0xF49A and fn['flow'](0xF498)[1]=='indirect_call'
    # The other path preserves the input a5 across an opaque direct call, then passes it as a0 to90B0.
    for pc,hx in[(0xF4BA,'3ec6'),(0xF4C4,'b247'),(0xF4C8,'3e85')]:assert b(pc,2).hex()==hx
    assert fn['flow'](0xF4BE)[3]['target']==0xF1C2 and fn['flow'](0xF4CA)[3]['target']==0x90B0
    ingress=[];mid_entry=[]
    for r in e['relocations']:
        v=ns['normalized'](e,r,alloc,spec['expected_undefined_symbols'])&0xffffffff
        if v==0xF47E:ingress.append(dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],type=r['type'],symbol=r['target'],target=v))
        if 0xF47E<v<0xF4D0:mid_entry.append(dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'],type=r['type'],symbol=r['target'],target=v))
    assert {r['sourcePC']for r in ingress}=={0xF6AC,0xF6DE,0xF710,0xF742} and all(r['type']==17 for r in ingress)
    assert not any(r['target']==0xF498 for r in mid_entry)
    negatives=[]
    for name,pc,replacement in [('C_JALR_changed_register',0xF498,bytes.fromhex('0297')),('guard_changed',0xF48E,bytes.fromhex('0de2')),('materialization_changed_register',0xF68C,bytes.fromhex('17070000'))]:
        m=bytearray(image);m[pc-0x8000:pc-0x8000+len(replacement)]=replacement;rejected=False
        try:callback_predicate(m)
        except AssertionError:rejected=True
        assert rejected;negatives.append(dict(case=name,PC=pc,replacement_hex=replacement.hex(),static_checker_rejected=True))
    # Setter proof is branch-specific; no inference that fresh runtime loads retain these values forever.
    s_imm=lambda z:SX((z>>25)<<5|(z>>7&31),12)
    storeaddr=lambda p,q:(p+(word(p)&0xfffff000)+s_imm(word(q)))&0xffffffff
    assert storeaddr(0xEFB4,0xEFB8)==storeaddr(0xF000,0xF004)==0x2000BF88 and storeaddr(0xEFC2,0xEFC6)==0x2000BF86
    assert b(0xEFBC,2).hex()=='c547' and word(0xF008)==0x03500793
    assert fn['flow'](0xEFF6)[2]==[0xEFB4] and fn['flow'](0xF00C)[2]==[0xEFBE]
    assert pair(0xEFAC)==(15,0x1A430)and pair(0xEFEE)==(15,0x1A454)and pair(0xEFF8)==(15,0x1A478)
    setters=[dict(address=0x1A430,HI_PC=0xEFAC,pointer_store_PC=0xEFB8,limit_constant_PC=0xEFBC,limit=17,limit_store_PC=0xEFC6,path=[0xEFAC,0xEFB4,0xEFB8,0xEFBC,0xEFBE,0xEFC2,0xEFC6]),dict(address=0x1A454,HI_PC=0xEFEE,tail_PC=0xEFF6,pointer_store_PC=0xEFB8,limit_constant_PC=0xEFBC,limit=17,limit_store_PC=0xEFC6,path=[0xEFEE,0xEFF6,0xEFB4,0xEFB8,0xEFBC,0xEFBE,0xEFC2,0xEFC6]),dict(address=0x1A478,HI_PC=0xEFF8,pointer_store_PC=0xF004,limit_constant_PC=0xF008,limit=53,tail_PC=0xF00C,limit_store_PC=0xEFC6,path=[0xEFF8,0xF000,0xF004,0xF008,0xF00C,0xEFBE,0xEFC2,0xEFC6])]
    ledger=[]
    for row in raw['ledger']:
        a=row['address'];evidence={k:row[k]for k in('symbol','address','role','actual_UND','in_current_allocated_storage','image_remaining_bytes','references')}
        if a in old:
            prev=old[a];pairs={r['highPC']:r['raw_pair_hex']for r in prev['references']}
            for r in row['references']:
                if r['highPC']in pairs:assert pairs[r['highPC']]==r['raw_pair_hex']
            evidence.update(category=prev['category'],observation=prev['observation'],historical_interpretation_source=dict(path=str(previous),sha256=SHA(previous.read_bytes())),new_actual_reference_sites=[r['highPC']for r in row['references']if r['highPC']not in pairs])
        elif a in(0xF4D0,0xF578):evidence.update(category='proved_conditional_codepointer_consumer',observation='Actual a5 AUIPC/ownLOW→direct tail F47E→F498 C.JALR a5 on a2!=0,a4==0; other a2==0 path passes same value to90B0 as a0. No global callback ABI or arbitrary incoming a5 domain is proved.',new_actual_reference_sites=[r['highPC']for r in row['references']])
        else:
            assert a in(0x1A430,0x1A454,0x1A478);evidence.update(category='stored_pointer_unclosed_runtime_index_limit',observation='Stored toRAM BF88; branch-specific observed limit17/17/53 storedBF86. Consumer reloads pointer/limit/counter; no lifetime/alias/IRQ invariant, no finite carrier extent inferred.',new_actual_reference_sites=[r['highPC']for r in row['references']])
        evidence['full_object_extent_or_ABI_proved']=False;ledger.append(evidence)
    assert len(ledger)==62 and all(not r['in_current_allocated_storage']for r in ledger)
    body_calls=[];body_indirect=[];body_pairs=[]
    assert pair(0xF4F2)==(10,0xF4D0)and pair(0xF5B2)==(10,0xF578)
    for a,z in[(0xF4D0,0xF578),(0xF578,0xF630)]:
        pc=a
        while pc<z:
            n,k,edges,call=fn['flow'](pc)
            if call and 'target'in call:
                target=call['target'];providers=[]
                for s in e['symbols']:
                    if not(0<s['index']<len(e['sections']))or s['binding']!=1:continue
                    section=e['sections'][s['index']]['name']
                    if section in alloc and alloc[section]['originalVA']+s['value']==target:providers.append(dict(name=s['name'],type=s['type'],size=s['size'],section=section,value=s['value']))
                assert providers and target in(0x82A8,0x9124,0xF1C2);body_calls.append(dict(sourcePC=pc,target=target,current_actual_providers=providers,ABI_or_runtime_effect_proved=False))
            if k in('indirect_call','indirect_tail'):body_indirect.append(pc)
            if n==4 and word(pc)&127==0x17:
                high=word(pc);low=word(pc+4);opcode=low&127;assert opcode in(0x13,0x03,0x23)and low>>15&31==high>>7&31
                imm=s_imm(low)if opcode==0x23 else SX(low>>20,12);target=(pc+(high&0xfffff000)+imm)&0xffffffff
                if pc not in(0xF4F2,0xF5B2):assert 0x20004000<=target<0x2000C958
                body_pairs.append(dict(HI_PC=pc,LOW_PC=pc+4,materialized_address=target,low_opcode=opcode,role='self_codeaddress_passed9124'if pc in(0xF4F2,0xF5B2)else'actual_existing_RAM_carrier_operand'))
            pc+=n
        assert pc==z
    assert len(body_calls)==6 and not body_indirect and len(body_pairs)==16
    assert fn['flow'](0xF502)[3]['target']==fn['flow'](0xF5BA)[3]['target']==0x9124
    wins=[(0xF47E,0xF4D0),(0xF688,0xF6B0),(0xF6BA,0xF6E2),(0xF6EC,0xF714),(0xF71E,0xF746),(0xEFAC,0xF00E),(0xF4D0,0xF578),(0xF578,0xF630)]
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in wins)+'; q',str(Path(raw['firmware']['path']))]
    text=subprocess.run(cmd,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;contexts=[]
    for a,z in wins:
        while pos<len(text)and text[pos].isspace():pos+=1
        rows,pos=jd.raw_decode(text,pos);pc=a
        for rr in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert rr['addr']==pc and rr['size']==n and rr['bytes']==b(pc,n).hex()and'invalid'not in rr['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    out=dict(schema='ID2966-callback-bodies-materialized62-static-review-v1',passed=True,blocking_findings=[],source=raw['firmware'],baseline_receipt=raw['baseline_receipt'],actual_ELF=raw['actual_C_object'],raw_ledger=dict(path=str(rp),sha256=SHA(rp.read_bytes())),counts=dict(materialized_only_UND=62,HI_own_LOW_references=98,ROM_direct_UND=1),ledger=ledger,callback_proof=dict(wrapper_chains=wrappers,normal_entry=0xF47E,conditional_call_PC=0xF498,target_register=15,call_condition='entry_a2!=0 and entry_a4==0',RA_continuation=0xF49A,known_actual_ELF_entry_refs=ingress,current_mid_body_relocation_targets=mid_entry,arbitrary_dynamic_incoming_domain_proved=False,opaque_callee_memory_side_effects_and_ABI_unknown=True,other_path='a2==0: inputa5 savedstack beforeF1C2/reloaded afterward; whena4==0, a0=a5 passedto90B0, no F498 call'),negative_static_fixtures=negatives,pointer_setters=setters,erratum=dict(previous_review_sha256=SHA(previous.read_bytes()),previous_statement='new_pointer_tables.setter_observed_limit=17 summarized all three setters too broadly',correction='1A430 and1A454 set17;1A478 sets53 throughF008→F00C→EFBE→EFC6',old_seals_source_bytes_and_receipts_unmodified=True,global_lifetime_alias_IRQ_ordering_proved=False),r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),raw_checked_contexts=contexts,dependencies=[dict(path=str(p),sha256=SHA(p.read_bytes()))for p in(parser,dp,previous)],script_sha256=SHA(Path(__file__).read_bytes()),bounded_scope='Only actual current captured ELF references, bounded r2 contexts and explicit local raw predicates; no whole-image alias or dynamic-target completeness claim',native_generated=False,target_execution=False,emulation=False,network=False,hardware=False)
    out['new_body_local_observations']=dict(raw_intervals=[[0xF4D0,0xF578],[0xF578,0xF630]],bytes=352,source_kind='original raw intervals matching producer proposal; not yet integrated baseline',direct_calls=body_calls,AUIPC_own_LOW_pairs=body_pairs,self_address_consumers=[dict(HI_PC=0xF4F2,address=0xF4D0,argument_register=10,call_PC=0xF502,callee=0x9124),dict(HI_PC=0xF5B2,address=0xF578,argument_register=10,call_PC=0xF5BA,callee=0x9124)],new_indirect_or_finite_table_candidates=[],new_flash_literal_carrier_proposed=False,limits='RAM and stack byte/word loads/stores are observed;82A8/9124/F1C2 runtime effects and ABI are not inferred. No new flash table is directly read in these intervals.')
    out['retained_prior_obligations']=dict(base1AB58='Only reads+1..7, gapbyte0 notproved; originalbase remainsUND in currentgeneric.',base1AAE8='Missing744B and initial-index lifecycle/alias remainunknown.',copy296='Prior conditionalsource-read proof unchanged; physicaldestination/SP/no-wrap obligations remain.',known_dispatch_domains='14 relative-table consumers plus2 self-PC computed sites are retained in baseline; no newly proved domain here.')
    (OUT/'review.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,ledger_addresses=62,actual_pairs=98,callback_chains=4,known_F47E_entry_refs=len(ingress),setter_limits=[17,17,53])))

if __name__=='__main__':main()
