"""Bounded static register/consumer proof. Never executes original instructions."""
from pathlib import Path
import ast,hashlib,json,struct,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
SHA=lambda b:hashlib.sha256(b).hexdigest();SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    raw=load(OUT/'raw-ledger.json');image=Path(raw['firmware']['path']).read_bytes();assert SHA(image)==raw['firmware']['sha256'];receipt=load(raw['baseline_receipt']['path']);assert len(receipt['allocations'])==550
    decoder=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';assert SHA(decoder.read_bytes())=='0c4a0bb7e12c3be5001c7624b02e9fb1c1cd3cc78f011455485fff268b26151b'
    ns={'B':image,'BASE':0x8000,'struct':struct,'S':SX};tree=ast.parse(decoder.read_text());exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('cj','flow')],type_ignores=[]),str(decoder),'exec'),ns);flow=ns['flow'];b=lambda p,n:image[p-0x8000:p-0x8000+n];word=lambda p:int.from_bytes(b(p,4),'little')
    # Decode destinations only for the small integer/store/branch instruction vocabulary on these static paths.
    def writes(pc,n):
        v=int.from_bytes(b(pc,n),'little')
        if n==4:
            op=v&127
            if op in(3,0x13,0x17,0x37,0x33,0x6f,0x67):return{v>>7&31}
            assert op in(0x23,0x63);return set()
        q=v&3;f=v>>13
        if q==0:
            if f in(0,2):return{8+(v>>2&7)}
            assert f==6;return set()
        if q==1:
            if f in(0,2,3):return{v>>7&31}
            if f==1:return{1}
            if f==4:return{8+(v>>7&7)}
            assert f in(5,6,7);return set()
        assert q==2
        if f in(0,2):return{v>>7&31}
        if f==6:return set()
        assert f==4
        if v>>2&31:return{v>>7&31}
        return{1}if v>>12&1 else set()
    sinks={(10,0x1083C):'direct_trampoline_a0_to_a5_call10846',(13,0x107C6):'direct_trampoline_a3_call107D6',(10,0x9124):'registration_slot4_to_scheduler_call9058',(10,0xD8E2):'conditional_D8E2_registration_to_scheduler_call9058',(11,0xD90E):'conditional_D90E_a1_to_a0_registration_to_scheduler_call9058',(14,0xAB08):'conditional_AB08_a4_to_a0_registration_to_scheduler_call9058'}
    def path(reference):
        pc=reference['lowPC']+4;reg=reference['register'];seen=set();rows=[]
        for budget in range(48):
            if pc in seen:return None
            seen.add(pc)
            if not any(a['kind']=='code'and a['originalVA']<=pc<a['originalVA']+a['bytes']for a in receipt['allocations'].values()):return None
            n,k,edges,call=flow(pc);rows.append(dict(PC=pc,bytes=n,raw_hex=b(pc,n).hex(),flow=k,written_registers=sorted(writes(pc,n))))
            target=call.get('target')if call else edges[0]if k=='direct_jump'else None
            if target is not None and(reg,target)in sinks:return dict(source_HI_PC=reference['highPC'],source_LOW_PC=reference['lowPC'],source_register=reg,raw_pair_hex=reference['raw_pair_hex'],sink_PC=pc,sink_entry=target,role=sinks[(reg,target)],path=rows,source_value_preserved=True)
            if call or k in('return','indirect_call','indirect_tail','conditional_branch'):return None
            if reg in writes(pc,n):return None
            if k=='direct_jump':pc=edges[0]
            else:assert k=='linear';pc+=n
        return None
    critical={0x1083E:'aa87',0x10840:'2e85',0x10842:'22c4',0x10844:'06c6',0x10846:'8297',0x107CC:'3a85',0x107CE:'26ca',0x107D0:'06ce',0x107D2:'2ec6',0x107D4:'b284',0x107D6:'8296',0x9166:'c8c3',0x921C:'c8c3',0x9040:'d443',0x9042:'81ce',0x9044:'03c70700',0x9048:'8847',0x904A:'1377f70f',0x904E:'09e7',0x9050:'23a20700',0x9054:'23a40700',0x9058:'8296',0xD93C:'2e85',0xAB54:'3a85'}
    def check_critical(im):
        for pc,h in critical.items():assert im[pc-0x8000:pc-0x8000+len(h)//2].hex()==h
        return True
    check_critical(image)
    for pc,reg in[(0x10846,15),(0x107D6,13),(0x9058,13)]:assert int.from_bytes(b(pc,2),'little')==0x9082|(reg<<7)
    numeric_pair=lambda pc:(pc+(word(pc)&0xfffff000)+SX(word(pc+4)>>20,12))&0xffffffff
    assert numeric_pair(0x9132)==numeric_pair(0x9188)==numeric_pair(0x9034)==0x2000BE08
    assert flow(0xD8FE)[3]['target']==flow(0xD948)[3]['target']==flow(0xAB56)[3]['target']==0x9124
    assert flow(0xAB24)[2][0]==0xAB4C and flow(0xD8EE)[2][0]==0xD90A and flow(0xD91A)[2][0]==0xD93A
    # On creation paths, inputa0 is unchanged until SW slot+4; existing-key paths may update parameters instead.
    assert b(0x9190,2).hex()=='368a'and b(0x9192,2).hex()=='b289'and b(0x9194,2).hex()=='2e84'
    registration=dict(slot_base=0x2000BE08,stride=12,index_domain=[0,14],a0_slot_offset=4,a3_parameter_slot_offset=8,creation_store_PCs=[0x9166,0x921C],normal_base_AUIPC_PCs=[0x9132,0x9188],guarded_creation_paths=['entrya2==0: search15entriesforfree slot,9166 storesinputa0','entrya2!=0: searchmatchingkey,thenfree-slot search,921C storesinputa0 iffree'],selected_slot_consumer=dict(entry=0x901A,source_kind='original raw region; canonical901A remains UND in current baseline',base_AUIPC_PC=0x9034,pointer_load_PC=0x9040,pointer_register=13,nonzero_guard_PC=0x9042,indirect_call_PC=0x9058,RA_continuation=0x905A),slot_lifetime_alias_or_ROM_ordering_proved=False,conditional_value_flow_only=True)
    ledger=[];seeds=[]
    for e in raw['ledger']:
        paths=[x for r in e['references']if(x:=path(r))is not None]
        row=dict(address=e['address'],canonical_symbol=e['symbol'],actual_UND=e['actual_UND'],references=[dict(HI_PC=r['highPC'],LOW_PC=r['lowPC'],register=r['register'],raw_pair_hex=r['raw_pair_hex'],section=r['section'])for r in e['references']],confirmed_callable_paths=paths,classification='confirmed_conditional_callable_value'if paths else'not_confirmed_callable_in_this_bounded_proof',ABI_proved=False,original_complete_object_extent_proved=False)
        ledger.append(row)
        if paths:seeds.append(dict(address=e['address'],canonical_symbol=e['symbol'],canonical_identity='retainNOTYPE0 sectionview;separatecapturedFUNChelper',consumer_paths=paths))
    requested={0x1056E,0x1059C,0x105C4,0x105D0,0x105EC,0x10630,0x106E0,0x107C0};assert requested<={x['address']for x in seeds}
    negatives=[]
    for pc,h in[(0x10846,'0297'),(0x107D6,'8297'),(0x9058,'8297'),(0x9166,'ccc3')]:
        im=bytearray(image);im[pc-0x8000:pc-0x8000+len(h)//2]=bytes.fromhex(h);reject=False
        try:check_critical(im)
        except AssertionError:reject=True
        assert reject;negatives.append(dict(PC=pc,replacement_hex=h,rejected=True))
    windows=[(0x1083C,0x10848),(0x107C6,0x107D8),(0x9124,0x924C),(0x901A,0x907A),(0xD8E2,0xD956),(0xAB08,0xAB5E)]
    r2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');command=[str(r2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in windows)+'; q',raw['firmware']['path']];text=subprocess.run(command,capture_output=True,check=True).stdout.decode();jd=json.JSONDecoder();pos=0;contexts=[]
    for a,z in windows:
        while pos<len(text)and text[pos].isspace():pos+=1
        rows,pos=jd.raw_decode(text,pos);pc=a
        for r in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert r['addr']==pc and r['size']==n and r['bytes']==b(pc,n).hex()and'invalid'not in r['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    out=dict(schema='ID2966-materialized59-conditional-callable-seed-proof-v1',passed=True,blocking_findings=[],source=raw['firmware'],baseline_receipt=raw['baseline_receipt'],actual_ELF=raw['actual_C_object'],raw_ledger=dict(path=str(OUT/'raw-ledger.json'),sha256=SHA((OUT/'raw-ledger.json').read_bytes())),materialized_UND_count=59,HI_own_LOW_count=93,confirmed_callable_count=len(seeds),confirmed_callable_seeds=seeds,ledger=ledger,trampolines=[dict(entry=0x1083C,input_register=10,move_PC=0x1083E,call_PC=0x10846,target_register=15),dict(entry=0x107C6,input_register=13,call_PC=0x107D6,target_register=13)],registration_to_call=registration,conditional_forwarders=[dict(entry=0xD8E2,source_register=10,guard_PC=0xD8EE,call_PC=0xD8FE,callee=0x9124),dict(entry=0xD90E,source_register=11,guard_PC=0xD91A,move_PC=0xD93C,call_PC=0xD948,callee=0x9124),dict(entry=0xAB08,source_register=14,outer_compare_PC=0xAB0E,guard_PC=0xAB24,move_PC=0xAB54,call_PC=0xAB56,callee=0x9124)],critical_raw_fields=[dict(PC=p,raw_hex=h)for p,h in sorted(critical.items())],raw_r2_contexts=contexts,negative_static_fixtures=negatives,decoder=dict(path=str(decoder),sha256=SHA(decoder.read_bytes()),AST_functions=['cj','flow']),r2=dict(path=str(r2),sha256=SHA(r2.read_bytes()),command=command),checker_sha256=SHA(Path(__file__).read_bytes()),limits=['A value has a specific conditional callable consumer; no execution, original ABI or wholefunctionextent is proved.','Registration is conditional onbranch/slotavailability and sourcevalue/slotnotbeingmutated beforeselection; no globalwriter/alias/ROMclosure.','901A selected-slot consumer is original rawcode, not a provider supplied by this proof.','Other uses of the sameaddress may remain data/key/unknownparameters; originalNOTYPEidentity must remain.','No new bodies/providers or livehardware actions are generated here.'],target_execution=False,emulation=False,network=False,hardware=False,provider_generated=False)
    (OUT/'seeds.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,confirmed=len(seeds),addresses=[hex(x['address'])for x in seeds])))
if __name__=='__main__':main()
