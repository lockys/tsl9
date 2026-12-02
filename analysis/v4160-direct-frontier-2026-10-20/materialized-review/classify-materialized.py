"""Latest62 actual references, bounded consumer roles and separately labelled candidate references."""
from pathlib import Path
import hashlib,json,struct,subprocess
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda v,n:v-(1<<n)if v&(1<<(n-1))else v
def main():
    rawpath=OUT/'raw-ledger.json';raw=json.loads(rawpath.read_text());FW=Path(raw['firmware']['path']);image=FW.read_bytes();assert SHA(image)==raw['firmware']['sha256']
    b=lambda pc,n:image[pc-0x8000:pc-0x8000+n]
    priorpath=W/'apk-analysis/tsl9-v4160-direct-followup-2026-10-20/materialized-review/review.json';assert SHA(priorpath.read_bytes())=='cc4a8ce40b1e63c9fb857dac8f9926a860d75d598f3588bc3ca91620c940a03b'
    prior=json.loads(priorpath.read_text());old={e['address']:e for e in prior['ledger']};summary={a:dict(category=e['category'],observation=e['observation'],prior_review=dict(path=str(priorpath),sha256=SHA(priorpath.read_bytes())))for a,e in old.items()}
    def put(addresses,category,observation):
        for a in addresses:summary[a]=dict(category=category,observation=observation)
    put([0xD50A,0xEE30],'address_key_argument_to_9124_or_90B0','Raw address formation places a0 into9124 and/or90B0, directly or bytail. 90B0 key comparison does not prove target ABI/objectextent. EE30 is also formedatEFE0 innew84; keep that candidate reference separate from actualbaseline ELF.')
    put([0xEDF2,0x1552A],'baseline_mixed_direct_and_materialized','Actualbaseline same UND NOTYPE0 has both HI/ownLOW and direct JAL/JUMP references. EDF2 has2direct sites EED2/F0AC;1552A has180FA. Keep original NOTYPE0 identity separate from later real helper FUNC; no ABI inference from the numeric address.')
    put([0x19CA8,0x19D08,0x19D68],'conditional_finite_source_read_to_19BF0','Three actualcaller N values96/94/106 and allhelperbyte/word/unroll/tail paths certifyexactsource intervals under explicitly bounded destination/SP/no-wrap conditions; copy-source-proof.json. Destination validity, physical RAM and ABI are not certified. No unknowngap bytes allocated.')
    put([0x1AB58],'seven_observed_read_bytes_base_still_UND','offset-read-proof.json proves onlyindex1..7, source1AB59..1AB60 (7bytes). Base1AB58 is outside allactual453 storage and is one-past old1AB50 carrier only arithmetically; no byte0/fullobject proof. Currentexisting-code-only viewmodel cannot legitimize negative-offset canonicaldata provider. Keep originalbase UND; no ABS,8B expansion or code-retyping.')
    ledger=[]
    for e in raw['ledger']:
        assert e['address']in summary,hex(e['address'])
        row=dict(address=e['address'],symbol=e['symbol'],baseline_role=e['role'],**summary[e['address']],references=[dict(highPC=r['highPC'],lowPC=r['lowPC'],register=r['register'],section=r['section'],raw_pair_hex=r['raw_pair_hex'],context_end_exclusive=r['context_end_exclusive'])for r in e['references']],mixed_direct_control=e['mixed_control_references'],raw_context_source='raw-ledger.json matching address and reference',in_current_allocated_storage=e['in_current_allocated_storage'],image_remaining_bytes=e['image_remaining_bytes'],full_object_extent_or_ABI_proved=False)
        if e['address']in old:
            o=old[e['address']];oldrefs=o['reference_sites'];oldpairs={r['highPC']:r['raw_pair_hex']for r in oldrefs}
            for r in e['references']:
                if r['highPC']in oldpairs:assert r['raw_pair_hex']==oldpairs[r['highPC']]
            row['additional_actual_HI_sites_vs_previous_scope']=[r['highPC']for r in e['references']if r['highPC']not in oldpairs]
        ledger.append(row)
    assert len(ledger)==62 and sum(x['baseline_role']=='mixed_direct_and_materialized'for x in ledger)==2
    extra=[]
    triagepath=W/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20/triage/triage.json';triage=json.loads(triagepath.read_text());assert SHA(triagepath.read_bytes())=='5c3c9136562e62f98b2f8f4d257a4b5a87e71e635a085ff43bf445ae0fbc594b'
    followpath=triagepath.parent/'followup-1805a-triage.json';follow=json.loads(followpath.read_text())
    sourcegraphs=[dict(path=str(triagepath),sha256=SHA(triagepath.read_bytes()),graph=g)for g in triage['graphs']]+[dict(path=str(followpath),sha256=SHA(followpath.read_bytes()),graph=follow['graph'])]
    for pc,target,register,role in((0xEFAC,0x1A430,15,'stored pointer toRAMslot2000BF88'),(0xEFEE,0x1A454,15,'stored pointer viaEFB4 continuation'),(0xEFF8,0x1A478,15,'stored pointer atF004'),(0xEFE0,0xEE30,10,'address key passed9124'),(0xF68C,0xF4D0,15,'code pointer argument toF47E'),(0xF6BE,0xF4D0,15,'code pointer argument toF47E'),(0xF6F0,0xF578,15,'code pointer argument toF47E'),(0xF722,0xF578,15,'code pointer argument toF47E'),(0x18164,0x1805A,10,'mixed code pointer/key; separately direct18156'),(0x18186,0x1805A,10,'mixed code pointer/key; separately direct18156'),(0x18076,0x1AB04,12,'finite relative-table base innecessaryfollowup')):
        hi,lo=struct.unpack('<II',b(pc,8));assert hi&127==0x17 and hi>>7&31==register and lo&0x707f==0x13 and lo>>7&31==lo>>15&31==register
        assert(pc+(hi&0xfffff000)+SX(lo>>20,12))&0xffffffff==target
        evidence=[]
        for sg in sourcegraphs:
            rows=[r for r in sg['graph']['instructions']if r['va']in(pc,pc+4)]
            if len(rows)==2:
                assert all(r['raw_hex']==b(r['va'],r['bytes']).hex()and r['disassembly']for r in rows)
                evidence.append(dict(path=sg['path'],sha256=sg['sha256'],owner_entry=sg['graph']['entry'],raw_r2_instructions=rows))
        assert evidence
        extra.append(dict(highPC=pc,lowPC=pc+4,address=target,register=register,raw_pair_hex=b(pc,8).hex(),role=role,source_kind='candidate84/followup raw evidence, notbaseline actualELF relocation',source_CFG_r2_evidence=evidence))
    def numeric_pair(hiPC,lowPC,opcode):
        a,z=struct.unpack('<II',b(hiPC,4)+b(lowPC,4));reg=a>>7&31;assert a&127==0x17 and z&127==opcode and z>>15&31==reg
        imm=SX((z>>25)<<5|(z>>7&31),12)if opcode==0x23 else SX(z>>20,12)
        return(hiPC+(a&0xfffff000)+imm)&0xffffffff
    assert numeric_pair(0xEFB4,0xEFB8,0x23)==numeric_pair(0xF000,0xF004,0x23)==0x2000BF88
    assert numeric_pair(0xEFC2,0xEFC6,0x23)==0x2000BF86 and b(0xEFBC,2).hex()=='c547'
    assert numeric_pair(0xEE3C,0xEE40,3)==0x2000BF84 and numeric_pair(0xEE44,0xEE48,3)==0x2000BF86
    assert numeric_pair(0xEE4C,0xEE50,0x13)==0x2000BF84
    x=int.from_bytes(b(0xEE54,4),'little');assert x&127==0x63 and x>>12&7==6 and x>>15&31==15 and x>>20&31==14
    assert b(0xEE7E,12).hex()=='584086078146ba9703d60700'
    pointer_table=dict(addresses=[0x1A430,0x1A454,0x1A478],setter_pointer_RAM_slot=0x2000BF88,setter_limit_RAM_slot=0x2000BF86,setter_observed_limit=17,counter_RAM_slot=0x2000BF84,consumer_entry=0xEE30,index_load_PC=0xEE40,limit_load_PC=0xEE48,unsigned_guard_PC=0xEE54,source_pointer_load_PC=0xEE7E,read_PC=0xEE86,read_width=2,index_scale=2,actual_loaded_limit_domain=[0,65535],guarded_counter_domain_without_lifetime_invariant=[0,65534],worst_case_pointer_source_coverage_bytes=131070,if_limit_remains17_then_maximum_read_bytes=34,conditional_pointer_value_chain_only=True,whole_lifetime_pointer_limit_writer_alias_closure=False,finite_carrier_proposed=False,why='Knownsetter stores17 andselectedpointer, butlater consumer freshly loadsRAMpointer/limit/counter; no provedglobal mutationclosure. Adjacency36B doesnot prove36B objects or constant17 lifetime.')
    # NewROMslot is a different obligation from ELF reset ROMentry.
    assert b(0x8E72,4).hex()=='37070400' and b(0x8E76,4).hex()=='03238705' and b(0x8E86,2).hex()=='0283'
    romslot=dict(site=0x8E86,LUI_PC=0x8E72,load_PC=0x8E76,numeric_slot=0x40058,read_width=4,target_register=6,flow='unknown indirecttail',slot_content_target_ABI_and_physical_IO_unknown=True)
    # F47E uses the original inputa5 directly atF498 onselectedpath, no interveningcall.
    assert b(0xF48E,12).hex()=='0dc209e72300050001458297'
    sourceproof=OUT/'copy-source-proof.json';offsetproof=OUT/'offset-read-proof.json';dispatchproof=OUT/'dispatch-proof.json'
    for p in(sourceproof,offsetproof,dispatchproof):assert json.loads(p.read_text())['passed']
    wins=[(0xD672,0xD68A),(0xF080,0xF0B0),(0xEEB2,0xEEE0),(0xEFAC,0xEFCA),(0xEFEE,0xF008),(0xEE3C,0xEE58),(0xEE7E,0xEE8A),(0xF47E,0xF49A),(0x8E72,0x8E88)]
    # Truncate proposed context end only at a true raw instruction boundary, never describe it as a function extent.
    fixed=[]
    for a,z in wins:
        pc=a
        while pc<z:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2
            if pc+n>z:break
            pc+=n
        fixed.append((a,pc))
    R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe');cmd=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ {a}'for a,z in fixed)+'; q',str(FW)]
    run=subprocess.run(cmd,capture_output=True,check=True);text=run.stdout.decode();jd=json.JSONDecoder();p=0;parts=[]
    while p<len(text):
        while p<len(text)and text[p].isspace():p+=1
        if p==len(text):break
        rows,p=jd.raw_decode(text,p);parts.append(rows)
    assert len(parts)==len(fixed);contexts=[]
    for (a,z),rows in zip(fixed,parts):
        pc=a
        for row in rows:
            n=4 if int.from_bytes(b(pc,2),'little')&3==3 else 2;assert row['addr']==pc and row['size']==n and row['bytes']==b(pc,n).hex()and 'invalid'not in row['disasm'];pc+=n
        assert pc==z;contexts.append(dict(start=a,end_exclusive=z,instructions=rows))
    out=dict(schema='ID2966-materialized60-mixed2-consumer-review-v1',passed=True,source=raw['firmware'],baseline_receipt=raw['baseline_receipt'],actual_C_object=raw['actual_C_object'],raw_ledger=dict(path=str(rawpath),sha256=SHA(rawpath.read_bytes())),materialized_only_count=60,mixed_count=2,actual_HI_own_LOW_count=96,ledger=ledger,ROM_entry=dict(symbol=raw['ROM_symbol'],references=raw['ROM_references'],provider_body_or_ABI_proved=False),candidate84_raw_materializations=extra,new_pointer_tables=pointer_table,new_unknown_ROM_slot=romslot,source_extent_proof=dict(path=str(sourceproof),sha256=SHA(sourceproof.read_bytes())),offset_read_proof=dict(path=str(offsetproof),sha256=SHA(offsetproof.read_bytes())),new_dispatch_proof=dict(path=str(dispatchproof),sha256=SHA(dispatchproof.read_bytes())),supplemental_raw_contexts=contexts,r2=dict(path=str(R2),sha256=SHA(R2.read_bytes()),command=cmd),script_sha256=SHA(Path(__file__).read_bytes()),bounded_roles_not_global_alias_or_ABI_proof=True,target_execution=False,emulation=False,network=False,native_generated=False)
    (OUT/'review.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,materialized_only=60,mixed=2,actual_references=96,candidate_extra_pairs=len(extra),base1AB58_stays_UND=True)))
if __name__=='__main__':main()
