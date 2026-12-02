"""Source-bound residual code admission; no producer/compiler/target execution."""
import argparse,collections,hashlib,json,runpy,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RECEIPT=ROOT/'build/reachable-code-extension-f9e3d9060b7d455e9fe0a1301b219abe/verification.json'
DECODER=W/'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/gap-code/check-gap.py'
READER=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
CONSUMER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/literal-consumers/review.json'
RANGES=[(0x10C34,0x10C36),(0x10C36,0x10C7A),(0x10D2E,0x10D30),(0x10D30,0x10D60)]
CONTEXTS=['10c34','10d2e','18630','81ca','8446','8496','851e','19ca6']
sha=lambda b:hashlib.sha256(b).hexdigest();load=lambda p:json.loads(p.read_bytes())
enc=lambda j:(json.dumps(j,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
rel=lambda p:Path(p).resolve().relative_to(W).as_posix()

def derive():
    raw=FW.read_bytes();assert len(raw)==76800 and sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert sha(RECEIPT.read_bytes())=='00231f94565e68b5a8d85df6a5c5fbc1a0e2d18a104a39d18415b604e3a67cc6'
    assert sha(DECODER.read_bytes())=='124f2676dbec9084a4ab8ad00ec583842e4e7d16b8418ed8b5d37f3a08fd92a0'
    assert sha(READER.read_bytes())=='735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
    d=runpy.run_path(str(DECODER),run_name='sealed_raw_decoder_only')
    m=runpy.run_path(str(READER),run_name='sealed_ELF_metadata_only')
    r=load(RECEIPT);alloc=r['allocations'];assert r['passed']and len(alloc)==656
    covered=set();objects={};first=None
    for n,a in alloc.items():
        if a['kind']=='RAM':continue
        span=set(range(a['originalVA'],a['originalVA']+a['bytes']));assert not span&covered;covered|=span
    assert len(covered)==r['source_coverage_bytes']==76300
    gaps=[]
    for pc in range(0x8000,0x1AC00):
        if pc not in covered:
            if gaps and gaps[-1][1]==pc:gaps[-1][1]+=1
            else:gaps.append([pc,pc+1])
    assert len(gaps)==30 and sum(b-a for a,b in gaps)==500
    for mode in ('c','cpp'):
        row=r['modes'][mode];p=Path(row['integrated_object']);wp=p.parent/'ADDRESS-WITNESS-ONLY.elf'
        assert sha(p.read_bytes())==row['integrated_sha256']and sha(wp.read_bytes())==row['numeric_witness_sha256']
        o=m['elf'](p);wit=m['elf'](wp);assert o['kind']==1 and len(o['relas'])==8267 and len(m['und'](o))==23
        if first is None:first=o
        for name,a in alloc.items():
            ws=wit['byname'][name];assert ws['address']==a['originalVA']and ws['size']==a['bytes']
            if a['kind']!='RAM':assert ws['data']==raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
        objects[mode]=dict(path=rel(p),sha256=sha(p.read_bytes()),witness=rel(wp),witness_sha256=sha(wp.read_bytes()))
    assert objects['c']['sha256']==objects['cpp']['sha256']and objects['c']['witness_sha256']==objects['cpp']['witness_sha256']
    contexts={};ops={}
    for name in CONTEXTS:
        rows=load(HERE/('context-'+name+'.json'));contexts[name]=rows
        for x in rows:
            pc=x['addr'];n=x['size'];shown=bytes.fromhex(x['bytes'])
            # r2 may show a longer lookahead for illegal boundary halfwords.
            # Bind every shown byte; only admitted instructions require exact size.
            assert shown==raw[pc-0x8000:pc-0x8000+len(shown)]
            if any(a<=pc<b for a,b in RANGES):
                assert len(shown)==n
                if pc in ops:assert ops[pc]==x
                ops[pc]=x
    selected=sorted(t for a,b in RANGES for t in d['words'](raw,a,b));assert len(selected)==len(ops)
    assert sum(n for pc,n,v in selected)==120 and all(pc not in covered for pc,n,v in selected)
    instructions=[];controls=[];pairs=[];indirect=[]
    for pc,n,v in selected:
        x=ops[pc];assert x['size']==n;flow='linear';edges=[pc+n];t=d['direct'](pc,n,v)
        if t:
            typ,target,call=t;assert x['jump']==target and not call and target in ops
            flow='conditional_branch'if typ in(16,44)else'direct_jump'
            edges=[target,pc+n]if typ in(16,44)else[target]
            controls.append(dict(pc=pc,bytes=n,raw_hex=x['bytes'],relocation_type=typ,target=target,internal=True))
        elif x['type']=='ret':flow='return';edges=[]
        elif x['type']=='ucall':flow='unknown_indirect_call';indirect.append(dict(pc=pc,raw_hex=x['bytes'],nominal_slot=0x40038));edges=[pc+n]
        elif x['type']=='rjmp':flow='unknown_indirect_tail';indirect.append(dict(pc=pc,raw_hex=x['bytes'],nominal_slot=0x40170));edges=[]
        if n==4 and v&127==0x17:
            lo=int.from_bytes(raw[pc-0x8000+4:pc-0x8000+8],'little');assert lo&127 in(3,0x13)and(lo>>15)&31==(v>>7)&31
            target=(pc+(v&0xfffff000)+d['sx'](lo>>20,12))&0xffffffff
            owners=[(name,a)for name,a in alloc.items()if a['originalVA']<=target<a['originalVA']+a['bytes']]
            assert len(owners)==1 and owners[0][1]['kind']=='RAM';name,a=owners[0]
            pairs.append(dict(HI_PC=pc,LOW_PC=pc+4,HI_type=23,LOW_type=24,LOW_kind='I',raw_hex=raw[pc-0x8000:pc-0x8000+8].hex(),target=target,existing_section=name,section_offset=target-a['originalVA']))
        instructions.append(dict(addr=pc,size=n,bytes=x['bytes'],opcode=x['opcode'],flow=flow,successors=edges))
    assert len(controls)==5 and len(pairs)==4
    ins={x['addr']:x for x in instructions};roots=[];union=set()
    for a,b in RANGES:
        seen=set();q=[a]
        while q:
            pc=q.pop()
            if pc in seen:continue
            assert a<=pc<b and pc in ins;seen.add(pc);q.extend(ins[pc]['successors'])
        assert sum(ins[x]['size']for x in seen)==b-a
        roots.append(dict(entry=a,end_exclusive=b,bytes=b-a,instruction_count=len(seen),sha256=sha(raw[a-0x8000:b-0x8000]),reachable_instruction_PCs=sorted(seen),recommended_private_symbol_type='GLOBAL NOTYPE size0',original_C_ABI_proved=False));union|=seen
    assert union==set(ins)
    # Every independent entry has an exact original pointer word, not a next-symbol guess.
    pointer_words=[]
    for base,target in [(0x1A668,0x10D30),(0x1A66C,0x10D2E),(0x1A674,0x10C36),(0x1A67C,0x10C34)]:
        assert struct.unpack_from('<I',raw,base-0x8000)[0]==target
        sites=[i+0x8000 for i in range(len(raw)-3)if raw[i:i+4]==struct.pack('<I',target)]
        assert sites==[base]
        pointer_words.append(dict(source_VA=base,source_file_offset=base-0x8000,raw_hex=raw[base-0x8000:base-0x8000+4].hex(),target=target,target_raw_hex=ins[target]['bytes'],all_exact_LE32_occurrences=sites))
    consumer=load(CONSUMER);caller=[]
    for target,hi,low,reg in [(0x1A674,0x12372,0x12376,12),(0x1A668,0x1237A,0x1237E,11)]:
        item=next(x for x in consumer['literal_ledger']if x['target']==target)
        assert(item['HI_PC'],item['LOW_PC'],item['call_PC'],item['register'])==(hi,low,0x12382,reg)
        for x in item['context']:
            assert bytes.fromhex(x['raw_hex'])==raw[x['va']-0x8000:x['va']-0x8000+x['bytes']]
        caller.append(dict(base=target,HI_PC=hi,LOW_PC=low,register=reg,call_PC=0x12382,raw_pair_hex=raw[hi-0x8000:hi-0x8000+8].hex(),nominal_indirect_slot=0x401B0,callee_read_or_invocation_proved=False,record_C_type_or_full_extent_proved=False))
    code_windows=[(0x81CA,0x81DE),(0x10C34,0x10C7A),(0x10D2E,0x10D60),(0x18630,0x18638),(0x8446,0x8448),(0x8496,0x8498),(0x851E,0x8520),(0x19CA6,0x19CA8)]
    current_controls=[];current_pairs=[];count=0
    for name,a in alloc.items():
        if a['kind']!='code':continue
        end=a['originalVA']+a['bytes']
        for pc,n,v in d['words'](raw,a['originalVA'],end):
            count+=1;t=d['direct'](pc,n,v)
            if t and any(b<=t[1]<e for b,e in code_windows):current_controls.append(dict(pc=pc,target=t[1],section=name,relocation_type=t[0]))
            if n==4 and v&127==0x17 and pc+8<=end:
                lo=struct.unpack_from('<I',raw,pc-0x8000+4)[0];opcode=lo&127
                if opcode in(3,0x13,0x23,0x67)and(lo>>15)&31==(v>>7)&31:
                    imm=((lo>>25)<<5)|((lo>>7)&31)if opcode==0x23 else lo>>20
                    target=(pc+(v&0xfffff000)+d['sx'](imm,12))&0xffffffff
                    if any(b<=target<e for b,e in code_windows):current_pairs.append(dict(HI_PC=pc,LOW_PC=pc+4,target=target,section=name))
    assert count==24543 and not current_controls and not current_pairs
    duplicate='.text.tsl9v4160.conditional_runtime_11356';a=alloc[duplicate]
    assert(a['originalVA'],a['bytes'])==(0x11356,396)and all(pc in covered for pc in range(0x11356,0x11442))
    no_entry=[]
    for start,end,kind in [(0x81CA,0x81DE,'20B complete local instruction sequence; no captured incoming or exact source pointer found'),(0x18630,0x18638,'four separate2B self-jumps; no captured incoming or exact source pointer found; hardware vector selection unknown')]:
        refs=[dict(source_VA=i+0x8000,target=struct.unpack_from('<I',raw,i)[0])for i in range(len(raw)-3)if start<=struct.unpack_from('<I',raw,i)[0]<end]
        assert not refs
        no_entry.append(dict(start=start,end_exclusive=end,bytes=end-start,classification=kind,source_sha256=sha(raw[start-0x8000:end-0x8000]),exact_source_pointer_occurrences=refs,admitted=False,padding_proved=False))
    small=[]
    for start in(0x8446,0x8496,0x851E,0x19CA6):
        assert raw[start-0x8000:start-0x8000+2]==b'\0\0'
        small.append(dict(start=start,end_exclusive=start+2,bytes=2,raw_hex='0000',admitted=False,classification='zero halfword at allocation boundary; not a proved instruction entry or NOP',physical_ISA_or_inertness_proved=False))
    gaprows=[]
    for start,end in gaps:
        kind='not a proved new code entry; data/extent/padding remains unclassified here'
        if(start,end)in((0x10C34,0x10C7A),(0x10D2E,0x10D60)):kind='conditional code entries from exact source record pointers and complete bounded CFG'
        elif start==0x8004:kind='existing source startup header skip: NOP/EBREAK sequence; not admitted as a new callable entry'
        elif start in(0x81CA,0x18630):kind='decodable code pattern but no independent known entry; not admitted'
        elif start in(0x8446,0x8496,0x851E,0x19CA6):kind='zero halfword; no entry or semantic padding proof'
        gaprows.append(dict(start=start,end_exclusive=end,bytes=end-start,source_sha256=sha(raw[start-0x8000:end-0x8000]),classification=kind))
    files=[FW,RECEIPT,DECODER,READER,CONSUMER]+[HERE/('context-'+n+'.json')for n in CONTEXTS]
    return dict(schema='ID2966-residual-code-conditional-admission-v1',passed=True,blocking_findings=[],inputs={rel(p):sha(p.read_bytes())for p in files},baseline=dict(receipt=rel(RECEIPT),receipt_sha256=sha(RECEIPT.read_bytes()),actual_units=objects,allocations=656,RELA=8267,named_UND=23,source_coverage_bytes=76300,gaps=30,gap_bytes=500),duplicate_range_correction=dict(requested_start=0x11356,requested_end_exclusive=0x11442,requested_bytes=236,actual_existing_section=duplicate,section_originalVA=0x11356,section_bytes=396,existing_bytes_match_original=True,new_bytes_allowed=0),roots=roots,instructions=instructions,direct_controls=controls,normal_PCREL_pairs=pairs,indirect_sites=indirect,source_pointer_words=pointer_words,opaque_resident_argument_sites=caller,current_known_ingress=dict(captured_code_instructions_scanned=count,direct_controls_to_candidate_windows=current_controls,adjacent_own_AUIPC_LOW_to_candidate_windows=current_pairs,arbitrary_indirect_or_uncaptured_source_closed=False),not_admitted_code_candidates=no_entry,zero_halfword_boundaries=small,all_current_gaps=gaprows,counts=dict(new_code_bytes=120,new_RO_bytes=0,new_physical_code_units=4,new_instructions=len(ins),new_direct_control_RELA=5,new_normal_PCREL_pairs=4,new_PCREL_RELA=8,new_RELA=13,returns=3,unknown_indirect_calls=1,unknown_indirect_tails=1,new_unknown_direct_callees=0,new_RAM_bytes=0,new_canonical_definitions=0,new_record_storage_bytes=0,predicted_total_source_coverage_bytes=76420,predicted_remaining_gap_bytes=380),limits=['Exact source pointer words provide independent conditional entry evidence; resident slot401B0 dereference/invocation and ABI remain unproved.','Keep all original23 canonical UND, including1A668/1A674; adding own NOTYPE instruction-storage labels must not auto-bind canonical addresses.','No record read extent, physical RAM/ROM/IRQ identity, lifetime, alias ordering or callback ABI is proved.','Known ingress search covers captured direct control and adjacent own-register AUIPC/LOW, not arbitrary indirect aliases or every possible encoded pointer.','Not admitted is not padding:81CA20B and18630eight bytes remain source obligations without a known independent entry.','No original/rebuilt target execution, emulation, firmware image export or native/D modification occurred.'],native_modified=False,D_modified=False,target_executed=False,emulation=False,network=False,hardware=False,BIN_generated=False)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');ap.add_argument('--check',action='store_true');a=ap.parse_args();assert a.write!=a.check
    r=derive();b=enc(r);p=HERE/'proposal.json'
    if a.write:
        assert not(HERE/'final-audit.json').exists(),'sealed evidence is immutable';p.write_bytes(b)
    else:assert p.read_bytes()==b,'readonly byte-exact replay'
    print(json.dumps(dict(passed=True,readonly=not a.write,proposal=str(p),sha256=sha(b),counts=r['counts'])))
if __name__=='__main__':main()
