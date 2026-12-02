"""Finalize bounded roles and independently raw-check new code's guard impacts."""
from pathlib import Path
from collections import Counter
import ast,hashlib,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;NATIVE=OUT.parent/'native'
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    seeds=load(OUT/'seeds.json');raw=load(OUT/'raw-ledger.json');literal=load(OUT/'literal-proof.json');image=Path(raw['firmware']['path']).read_bytes();assert SHA(image)==raw['firmware']['sha256']
    assert SHA((OUT/'seeds.json').read_bytes())=='5a762db08b49c6664502b4a899539de945dac3d9e6712ce2f361fed8db96c46a'and SHA((OUT/'literal-proof.json').read_bytes())=='3efabf4c99dccf3efbc27f849d7aeb35161dd8f91e8fe92902f740588e3b2322'
    tp=NATIVE/'body-triage.json';rr=NATIVE/'relationships.json';assert SHA(tp.read_bytes())=='116eeee299820cf2515fd604329ecb0923b118d1405273dd52a9eef9207a885f'and SHA(rr.read_bytes())=='c8d279a01e56b2e00868c7303dcac467a0f05f674bfd559abc3007fe0095697c';triage=load(tp);relation=load(rr)
    dec=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';assert SHA(dec.read_bytes())=='0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b';ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};t=ast.parse(dec.read_text());exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(dec),'exec'),ns);flow=ns['flow'];b=lambda p,n:image[p-0x8000:p-0x8000+n]
    assert len(triage['instructions'])==865 and len(triage['physical_fragments'])==44 and sum(r['bytes']for r in triage['physical_fragments'])==2658
    instructions={};controls=[];indirect=[];linear=[]
    for row in triage['instructions']:
        pc=row['va'];n,k,edges,call=flow(pc);assert row['bytes']==n and row['raw_hex']==b(pc,n).hex()and row['flow']==k and row['successors']==edges
        instructions[pc]=dict(PC=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=k,successors=edges,call=call)
        target=call.get('target')if call else edges[0]if k in('conditional_branch','direct_jump')else None
        if target is not None:controls.append(dict(sourcePC=pc,target=target,type_number=(17 if n==4 else 45)if k in('direct_call','direct_jump')else(16 if n==4 else 44)))
        if k in('indirect_call','indirect_tail'):indirect.append(dict(PC=pc,flow=k))
        if k=='linear':linear.append(dict(sourcePC=pc,target=pc+n))
    assert not indirect and len(controls)==188
    assert Counter((r['sourcePC'],r['target'],r['type_number'])for r in controls)==Counter((r['originalPC'],r['target'],r['type_number'])for r in relation['controls'])
    pairs=[]
    for p in relation['PCREL_pairs']:
        a,z=p['highPC'],p['lowPC'];hi,lo=int.from_bytes(b(a,4),'little'),int.from_bytes(b(z,4),'little');assert hi&127==0x17 and lo>>15&31==hi>>7&31
        imm=SX((lo>>25)<<5|(lo>>7&31),12)if p['low_type']=='S'else SX(lo>>20,12)
        address=(a+(hi&0xfffff000)+imm)&0xffffffff;assert address==p['target']and b(a,4).hex()==p['high_raw_hex']and b(z,4).hex()==p['low_raw_hex'];pairs.append(dict(HI_PC=a,LOW_PC=z,target=address,format=p['low_type'],raw_high=p['high_raw_hex'],raw_low=p['low_raw_hex']))
    assert len(pairs)==91
    impacts={}
    for name,start,end in[('retained_1AB58_consumer',0xF9EC,0xFA24),('new_1A4F4_consumer',0x10630,0x1069E)]:
        external=lambda r:not start<=r['sourcePC']<end
        entry=[r for r in controls if r['target']==start and external(r)];interior=[r for r in controls if start<r['target']<end and external(r)];falls=[r for r in linear if start<=r['target']<end and external(r)]
        materials=[r for r in pairs if start<r['target']<end];assert not interior and not falls and not materials
        impacts[name]=dict(entry=start,end_exclusive=end,new_normal_entry_controls=entry,new_interior_control_edges=interior,new_external_linear_fallthrough=falls,new_interior_materializations=materials)
    nearanchor=[r for r in pairs if 0x1AB50<=r['target']<0x1AB60];assert not nearanchor
    # Pair materializes1A4F4 once in the new owner; it was not an old59 UND.
    newliteral=[r for r in pairs if r['target']==0x1A4F4];assert len(newliteral)==1 and newliteral[0]['HI_PC']==0x10652
    prior=W/'apk-analysis/tsl9-v4160-callback-bodies-2026-10-20/materialized-review/review.json';assert SHA(prior.read_bytes())=='e3a52835ccec2cc2f64dec016a4b42104a7000844684bafbebf71c0e4663131d';previous={r['address']:r for r in load(prior)['ledger']}
    callable_by={r['address']:r for r in seeds['confirmed_callable_seeds']};data={0x19ED8:(0xCB32,1),0x1A018:(0xCB32,1),0x1A078:(0xCF5A,1),0x1AAE8:(0x17844,4),0x1AB48:(0xA158,2)};conditional={0x1A430,0x1A454,0x1A478};classified=[]
    for e in raw['ledger']:
        address=e['address'];p=previous[address]
        oldpairs={r['highPC']:r['raw_pair_hex']for r in p['references']};assert all(oldpairs[r['highPC']]==r['raw_pair_hex']for r in e['references'])
        if address in callable_by:category='confirmed_conditional_callable';detail='Specific register-preserved path to a proved trampoline call or registration-store→selected-slot indirectcall.'
        elif address in data:category='confirmed_data_read_open_extent';detail='OriginalLBU/LW/LHU uses address in indexedread arithmetic; completeobjectextent/lifetime/indexclosure remainsunproved.'
        elif address in conditional:category='conditional_data_pointer_open_lifetime';detail='StorespointertoBF88; EE30 laterfreshlyloadsRAMpointer/counter/limit beforeLHU. Perpointer observedsetlimits17/17/53 are notglobalinvariants.'
        else:category='unknown_parameter_or_stored_field';detail='AddressisargumenttoopaqueROM/indirectcallee or storedrecordfield; noactualvalue→instructioncall-targetconsumer proved in thisscope.'
        row=dict(address=address,canonical_symbol=e['symbol'],classification=category,detail=detail,actual_NOTYPE_UND=e['actual_UND'],actual_references=e['references'],prior_bounded_category=p['category'],prior_bounded_observation=p['observation'],prior_source=dict(path=str(prior),sha256=SHA(prior.read_bytes())),full_object_extent_or_ABI_proved=False)
        if address in callable_by:row['callable_paths']=callable_by[address]['consumer_paths']
        if address in data:row['observed_data_read']=dict(PC=data[address][0],width=data[address][1],extent_closed=False)
        classified.append(row)
    counts=Counter(r['classification']for r in classified);assert counts=={'confirmed_conditional_callable':35,'confirmed_data_read_open_extent':5,'conditional_data_pointer_open_lifetime':3,'unknown_parameter_or_stored_field':16}
    # Supplemental bounded fields: 18F56 onlywritesdestinationfirstsixbytes; configuration pointers laterpassopaqueROMslot400A4.
    windows=[(0x18F56,0x18F88),(0x19AB8,0x19AF2),(0xEE30,0xEE8A)];r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');cmd=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in windows)+'; q',raw['firmware']['path']];text=subprocess.run(cmd,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;contexts=[]
    for a,z in windows:
        while pos<len(text)and text[pos].isspace():pos+=1
        rows,pos=jd.raw_decode(text,pos);pc=a
        for row in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and'invalid'not in row['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    out=dict(schema='ID2966-materialized59-classification-and-new-code-impact-v1',passed=True,blocking_findings=[],source=raw['firmware'],baseline_receipt=raw['baseline_receipt'],actual_ELF=raw['actual_C_object'],classification_counts=dict(counts),ledger=classified,confirmed_seed_proof=dict(path=str(OUT/'seeds.json'),sha256=SHA((OUT/'seeds.json').read_bytes())),new_finite_literal_proof=dict(path=str(OUT/'literal-proof.json'),sha256=SHA((OUT/'literal-proof.json').read_bytes())),new_candidate_code=dict(triage_path=str(tp),triage_sha256=SHA(tp.read_bytes()),relationships_path=str(rr),relationships_sha256=SHA(rr.read_bytes()),requested_callable_roots=35,necessary_direct_followup_roots=triage['appended_followup_roots'],code_bytes=2658,physical_fragments=44,instructions_count=865,raw_checked_instructions=[instructions[p]for p in sorted(instructions)],raw_decoded_direct_controls=controls,raw_checked_PCREL_pairs=pairs,new_indirect_sites=indirect),guard_impact=impacts,new_materializations_near1AB50_to1AB60=nearanchor,new_materialization1A4F4=newliteral,new_relative32_tables=0,supplemental_raw_r2_contexts=contexts,r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=cmd),decoder=dict(path=str(dec),sha256=SHA(dec.read_bytes())),checker_sha256=SHA(Path(__file__).read_bytes()),limits=['Knowncaptured referenceandcodegraph scope only; arbitrarydynamicincoming andglobalalias/writer closure remainunknown.','NewRAM/stack-basedloadscouldaliasunknownmemory; absenceofcanonical1AB58references is notglobalno-byte0-readproof.','The35callable values retaincanonicalNOTYPE0identity withseparateFUNCcaptures; noCABI orwholeoriginalfunctionextent inferred.','1AAE8 firstindexlifecycle/missing744B remainopen; noshrinkingfrompost-readwriteback.','1A4F4 total274 domain isnew229+old45 physicalunion; onebyte fragments arepossibleobservedreads,notpadding.','Oldtyped1AB58onepastanchor/OBJECT7/gapbyte0storagecontracts mustremainunchanged byfinalintegration.','Thisfoldergenerates no provider,changesnogeneric/ROOT/D,andexecutestarget/firmware nowhere.'],provider_generated=False,target_execution=False,emulation=False,network=False,hardware=False,native_bin=False,target_ready=False,ota_verified=False)
    (OUT/'review.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,classification_counts=dict(counts),new_code2658_guard_bypass=0,unknown_indirect=0)))
if __name__=='__main__':main()
