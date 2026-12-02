"""Original literal storage/identity review; no native or target execution."""
from pathlib import Path
import argparse, copy, hashlib, json, runpy, struct, subprocess, sys
sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parent;W=OUT.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
RECEIPT=ROOT/'build/version-literal-extension-e18f9d93ea074c468930b7192aeeb65d/verification.json'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
PRECEDENT=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/independent-literal/review.json'
OLD=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/literal-consumers/review.json'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA=lambda b:hashlib.sha256(b).hexdigest()
SX=lambda v,n:v-(1<<n) if v&(1<<(n-1)) else v
# target: HI, LOW, actual destination GPR, callPC, countPC, observed count
SPECS={0x1a608:(0x11eec,0x11ef0,10,0x11ef4,0x11ee8,8),
       0x1a614:(0x11fe0,0x11fe4,10,0x11fe8,0x11fdc,6),
       0x1a61c:(0x120b2,0x120b6,10,0x120ba,0x120ae,10),
       0x1a628:(0x1211c,0x12120,10,0x12124,0x12118,2),
       0x1a62c:(0x12130,0x12134,10,0x12138,0x1212c,9),
       0x1a638:(0x12036,0x1203a,24,0x1205e,None,None),
       0x1a668:(0x1237a,0x1237e,11,0x12382,None,None),
       0x1a674:(0x12372,0x12376,12,0x12382,None,None)}

def need(ok,reason):
    if not ok:raise AssertionError(reason)

def load(p):return json.loads(p.read_text(encoding='utf-8'))

def ref(p):
    return dict(path=p.relative_to(W).as_posix() if p.is_relative_to(W) else str(p),bytes=p.stat().st_size,sha256=SHA(p.read_bytes()))

def source_gate(raw,target):
    hi,lo,reg,call,countPC,count=SPECS[target]
    h,l=struct.unpack_from('<I',raw,hi-0x8000)[0],struct.unpack_from('<I',raw,lo-0x8000)[0]
    need(h&127==0x17 and (h>>7)&31==reg,'original HI destination')
    need(l&127==0x13 and (l>>12)&7==0 and ((l>>7)&31,(l>>15)&31)==(reg,reg),'original own ADDI registers')
    need((hi+(h&0xfffff000)+SX(l>>20,12))&0xffffffff==target,'original materialized VA')
    need(raw[call-0x8000:call-0x8000+2].hex()=='8297','original C.JALR a5')
    if countPC is not None:
        c=struct.unpack_from('<H',raw,countPC-0x8000)[0]
        need(c&3==1 and c>>13==2 and (c>>7)&31==12,'original C.LI a2')
        n=SX(((c>>12)&1)<<5|((c>>2)&31),6)
        need(n==count,'caller count observation agrees with original literal')
        mv=struct.unpack_from('<H',raw,hi-2-0x8000)[0]
        need(mv&3==2 and mv>>13==4 and not (mv>>12)&1 and (mv>>7)&31==11 and (mv>>2)&31==21,'original a1 is copied from s5, not constant HILO')
        lw=struct.unpack_from('<I',raw,hi-8-0x8000)[0]
        need(lw&127==3 and (lw>>12)&7==2 and (lw>>7)&31==15 and (lw>>15)&31==22 and SX(lw>>20,12)==60,'actual callee load s6+60')
        literal=raw[target-0x8000:target-0x8000+count+1]
        need(len(literal)==count+1 and all(32<=b<=126 for b in literal[:-1]) and literal[-1]==0,'exact printable N-byte prefix and observed terminating NUL')
    return hi,lo,reg,call,count

def proposal_gate(proposal,target,raw):
    need(target in SPECS and SPECS[target][5] is not None,'only five independently shaped literals admitted')
    source_gate(raw,target);n=SPECS[target][5]+1;data=raw[target-0x8000:target-0x8000+n]
    need((proposal['type'],proposal['binding'],proposal['other'])==(1,1,0),'GLOBAL OBJECT default visibility')
    need(proposal['value']==0 and proposal['size']==n and proposal['bytes']==n,'exact NUL-inclusive array at own offset0')
    need(proposal['originalVA']==target and proposal['sha256']==SHA(data),'original VA and all exact source bytes')
    need(proposal['section_type']==1 and proposal['flags']==2 and proposal['alignment']==1,'read-only allocated PROGBITS align1')
    need(proposal['section_relative'] and not proposal['ABS'],'real storage not numerical alias')
    need(not proposal['original_whole_C_object_proved'] and not proposal['resident_maximum_read_extent_proved'],
         'storage identity cannot assert original full object or opaque callee read maximum')

def derive():
    raw=FW.read_bytes();need(len(raw)==76800 and SHA(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','original ID2966 source')
    need(SHA(RECEIPT.read_bytes())=='c90df8154b0b7bb514693128ac1a1968de54382c7cff40b675feddd5422780bf','actual641 receipt pin')
    receipt=load(RECEIPT);alloc=receipt['allocations'];need(len(alloc)==641,'current641 allocations')
    need(Path(receipt['independent_literal_proof'])==PRECEDENT and SHA(PRECEDENT.read_bytes())==receipt['independent_literal_proof_sha256'],'actual version literal precedent binding')
    precedent=load(PRECEDENT)
    need(precedent['proposed_new_provider']['type']==1 and precedent['literal']['bytes']==22 and
         precedent['literal']['terminator_offset']==21 and not precedent['literal']['original_whole_C_object_proved'],'same source identity/full object distinction')
    need(SHA(OLD.read_bytes())=='df41679c12e84c6877c34cc166ccb80642bc96a75eea3922c48e8c45ef298d2b','old immutable instruction boundary reference')
    old=load(OLD);oldrows={r['target']:r for r in old['literal_ledger'] if r['target'] in SPECS}
    need(set(oldrows)==set(SPECS),'eight original materializations present')
    ELF=runpy.run_path(str(ROOT/'verify.py'))['ELF'];contexts={}
    def r2(start,end):
        key=f'{start:x}-{end:x}'
        if key in contexts:return contexts[key]
        p=subprocess.run([str(R2),'-n','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {end-start} @ {start}','-c','q',str(FW)],capture_output=True,encoding='utf-8',timeout=35,check=True)
        result=[]
        for row in json.loads(p.stdout):
            va=row.get('addr',row.get('offset'));b=raw[va-0x8000:va-0x8000+row['size']]
            need(b.hex()==row['bytes'] and 'opcode' in row,'fresh original r2 byte/width boundary')
            result.append(dict(PC=va,bytes=row['size'],raw_hex=b.hex(),disassembly=row['opcode']))
        need(result[0]['PC']==start and sum(x['bytes'] for x in result)==end-start and
             all(a['PC']+a['bytes']==b['PC'] for a,b in zip(result,result[1:])),'complete bounded disassembly')
        contexts[key]=result;return result
    for target,x in oldrows.items():
        c=x['context'];r2(c[0]['va'],c[-1]['va']+c[-1]['bytes'])
    derived=r2(0x1202e,0x120aa);r2(0x1236a,0x12392)
    r2(0x11d62,0x11d66)
    need(struct.unpack_from('<I',raw,0x11d62-0x8000)[0]==0x00040b37,'observed normal-path s6 table-base initialization')
    observations=[];proposals=[];physical=set()
    for target in SPECS:
        hi,lo,reg,call,n=source_gate(raw,target)
        if n is not None:
            prefix=raw[target-0x8000:target-0x8000+n+1]
            overlaps=[dict(section=k,**a) for k,a in alloc.items() if a['kind']!='RAM' and a['originalVA']<target+n+1 and target<a['originalVA']+a['bytes']]
            need(not overlaps,'exact new literal has no old allocation overlap')
            proposal=dict(name=f'__tsl9v4160_conditional_address_{target:x}',section=f'.rodata.tsl9v4160.observed_literal_{target:x}',
                type=1,binding=1,other=0,value=0,size=n+1,section_type=1,flags=2,alignment=1,
                originalVA=target,end_exclusive=target+n+1,bytes=n+1,sha256=SHA(prefix),source_file_offset=target-0x8000,
                section_relative=True,ABS=False,observed_terminator_offset=n,
                original_whole_C_object_proved=False,resident_maximum_read_extent_proved=False)
            proposal_gate(proposal,target,raw);proposals.append(proposal)
            need(not physical.intersection(range(target,target+n+1)),'new objects unique physical storage')
            physical.update(range(target,target+n+1))
            observations.append(dict(target=target,HI_PC=hi,LOW_PC=lo,literal_register=reg,literal_register_name='a0',
              other_pointer_register='a1 copied from s5',count_register='a2',caller_observed_count=n,
              NUL_terminated_ASCII_shape_proved=True,NUL_offset=n,array_bytes=n+1,source_sha256=SHA(prefix),
              call_PC=call,callee_load_PC=hi-8,normal_path_table_base_initialization_PC=0x11d62,callee_numeric_slot=0x4003c,
              slot_address_requires_live_s6_and_original_callee_preservation=True,
              caller_local_literal_load_or_copy=False,resident_maximum_read_extent_proved=False,
              data_storage_identity_proposal_admissible=True,existing_storage_overlap=overlaps))
        else:
            observations.append(dict(target=target,HI_PC=hi,LOW_PC=lo,literal_register=reg,call_PC=call,
              caller_local_literal_load_or_copy=False,data_storage_identity_proposal_admissible=False,
              reason='derived pointer without a locally bounded read' if target==0x1a638 else 'two opaque callee pointer parameters, no local read or bounded literal request',
              callee_numeric_slot=0x4003c if target==0x1a638 else 0x401b0))
    need(len(proposals)==5 and len(physical)==40,'five40B exact NUL-inclusive objects')
    modes={}
    for mode in ['c','cpp']:
        opath=Path(receipt['modes'][mode]['integrated_object']);e=ELF(opath);wpath=opath.parent/'ADDRESS-WITNESS-ONLY.elf';witness=ELF(wpath)
        need(SHA(opath.read_bytes())==receipt['modes'][mode]['integrated_sha256'],'actual641 object')
        need(SHA(wpath.read_bytes())==receipt['modes'][mode]['numeric_witness_sha256'],'actual641 witness')
        und=sorted(s['name'] for s in e.symbols if s['name'] and s['index']==0)
        need(len(und)==30 and len(e.relocations)==8107,'current30 UND/8107 semantic RELA')
        refs=[]
        for target in SPECS:
            name=f'__tsl9v4160_conditional_address_{target:x}';s=e.symbol[name]
            need((s['index'],s['type'],s['size'],s['value'],s['bind'])==(0,0,0,0,1),'current literal canonical is real NOTYPE UND')
            rs=[r for r in e.relocations if r['target']==name]
            need(len(rs)==1 and rs[0]['type']==23 and rs[0]['addend']==0,'only one actual HI target for each original literal')
            r=rs[0];pc=alloc[r['section']]['originalVA']+r['offset'];hi,lo,reg,call,cp,n=SPECS[target]
            need(pc==hi,'actual canonical HI at original PC')
            lows=[q for q in e.relocations if q['section']==r['section'] and q['offset']==r['offset']+4 and q['type']==24]
            need(len(lows)==1,'one actual own LOW')
            q=lows[0];anchor=e.symbols[q['symbol_index']]
            need(anchor['index']==e.byname[r['section']]['index'] and anchor['value']==r['offset'] and q['addend']==0,'actual own-HI LOW anchor')
            refs.append(dict(name=name,HI_PC=hi,LOW_PC=lo,section=r['section'],HI_symbol=name,LOW_anchor=anchor['name'],current_UND=True))
        # Recheck every local context against actual original code storage and witness.
        for context in contexts.values():
            for x in context:
                pc=x['PC'];data=bytes.fromhex(x['raw_hex'])
                owners=[(name,a) for name,a in alloc.items() if a['kind']=='code' and a['originalVA']<=pc and pc+len(data)<=a['originalVA']+a['bytes']]
                need(len(owners)==1,'one actual context owner');name,a=owners[0];off=pc-a['originalVA']
                need(e.byname[name]['data'][off:off+len(data)]==data and witness.byname[name]['data'][off:off+len(data)]==data and witness.byname[name]['address']==a['originalVA'],'original caller bytes in actual object/witness')
        modes[mode]=dict(object=ref(opath),witness=ref(wpath),true_UND=und,actual_literal_HI_ownLOW=refs)
    need(modes['c']['actual_literal_HI_ownLOW']==modes['cpp']['actual_literal_HI_ownLOW'],'C/C++ identity references identical')
    # Read-before-clear raw domain; no interpretation of an opaque API's a2 as width.
    sample=struct.unpack_from('<I',raw,0x12046-0x8000)[0]
    need(sample&127==3 and (sample>>12)&7==4 and (sample>>15)&31==21 and (sample>>7)&31==15 and sample>>20==0,'fresh unsigned byte from s5')
    need(raw[0x1209c-0x8000:0x120a0-0x8000].hex()=='23800a00','sample clear is after opaque call')
    u16=lambda pc:struct.unpack_from('<H',raw,pc-0x8000)[0]
    u32=lambda pc:struct.unpack_from('<I',raw,pc-0x8000)[0]
    for pc,rd,imm in [(0x12032,20,0),(0x1203e,25,6),(0x12044,23,4),(0x1204e,12,6)]:
        h=u16(pc)
        need(h&3==1 and h>>13==2 and (h>>7)&31==rd and SX(((h>>12)&1)<<5|((h>>2)&31),6)==imm,'pointer-domain original C.LI operands')
    x=u32(0x1204a);need(x&127==0x13 and (x>>12)&7==1 and (x>>7)&31==11 and (x>>15)&31==20 and x>>20==1,'2*i source SLLI')
    for pc,rd,rs in [(0x12050,11,15),(0x1205c,11,24)]:
        h=u16(pc);need(h&3==2 and h>>13==4 and (h>>12)&1 and (h>>7)&31==rd and (h>>2)&31==rs,'pointer-domain original C.ADD operands')
    x=u32(0x12052);need(x&127==0x33 and x>>25==1 and (x>>12)&7==0 and ((x>>7)&31,(x>>15)&31,(x>>20)&31)==(11,11,25),'original MUL by saved six')
    need(u32(0x1236a)&0xfffff000==0x40000,'two-pointer callee table base')
    x=u32(0x1236e);need(x&127==3 and (x>>12)&7==2 and (x>>15)&31==15 and (x>>7)&31==15 and SX(x>>20,12)==0x1b0,'two-pointer slot401B0 source load')
    offsets=sorted({6*(2*i+v) for i in range(4) for v in range(256)})
    need(len(offsets)==262 and offsets[0]==0 and offsets[-1]==1566,'full conservative normal-loop pointer-start domain')
    # Actual host proposal/raw-source counterfixtures, no target code executes.
    negatives=[]
    for proposal in proposals:
        target=proposal['originalVA']
        for field,value in [('type',0),('type',2),('size',proposal['size']-1),('size',proposal['size']+1),
                            ('value',1),('ABS',True),('flags',3),('other',2),('section_type',8),
                            ('sha256','0'*64),('resident_maximum_read_extent_proved',True)]:
            mutant=copy.deepcopy(proposal);mutant[field]=value
            try:proposal_gate(mutant,target,raw)
            except AssertionError as ex:negatives.append(dict(target=target,kind='proposal',field=field,rejected=True,reason=str(ex)))
            else:raise AssertionError('bad proposal accepted')
        hi,lo,reg,call,countPC,n=SPECS[target]
        for name,off,mask in [('HI destination',hi,0x80),('LOW destination',lo,0x80),('a2 count',countPC,4),
                              ('terminator',target+n,1),('embedded NUL',target,None)]:
            mutant=bytearray(raw);index=off-0x8000
            if mask is None:mutant[index]=0
            else:mutant[index]^=mask
            try:source_gate(mutant,target)
            except AssertionError as ex:negatives.append(dict(target=target,kind='raw_source_snapshot',case=name,rejected=True,reason=str(ex)))
            else:raise AssertionError('source shape mutation accepted')
    return dict(schema='ID2966-five-original-literal-identities-three-open-data-review-v1',passed=True,
      baseline_receipt=ref(RECEIPT),source=ref(FW),precedent=ref(PRECEDENT),boundary_reference=ref(OLD),ELF_parser=ref(ROOT/'verify.py'),tools=[ref(R2)],
      decision='Five exact NUL-inclusive real RO OBJECT storage/identity providers are justified; three pointer-use contracts remain open.',
      evidence_boundary_correction='Initial local-read-only threshold was narrower than the accepted version-literal storage/identity boundary. Literal identity is separate from resident read extent/ABI.',
      current_actual_modes=modes,observations=observations,original_caller_contexts=contexts,
      proposed_new_providers=proposals,proposed_RO_bytes=40,proposed_section_count=5,
      proposal_scope='original literal data storage and address identity; no original full C-object or callee maximum-read assertion',
      original_C_same_object_between_literals_proved=False,gaps_between_new_literal_objects_are_not_allocated=True,
      open_1a638=dict(base=0x1a638,HI_PC=0x12036,LOW_PC=0x1203a,base_register=24,
        formula='1A638 + 6*(2*i+fresh_U8)',i_values=[0,1,2,3],fresh_read_PC=0x12046,
        offset_count=len(offsets),offset_min=0,offset_max=1566,offset_step=6,
        first_iteration_pointer_start_max=0x1a638+6*255,all_iterations_pointer_start_max=0x1a638+1566,
        original_image_end_exclusive=0x1ac00,caller_a2_observation=6,call_PC=0x1205e,
        last_pointer_ADD_PC=0x1205c,post_call_sample_clear_PC=0x1209c,
        actual_callee_read_width_proved=False,actual_outside_image_memory_read_observed=False,
        pointer_envelope_is_contiguous_read_extent=False,new_carrier_proposed=False,
        assumptions=['normal local loop initialization/edges','opaque call preserves live saved registers needed by later iterations; original ABI remains open']),
      open_1a668_1a674=dict(call_PC=0x12382,callee_slot=0x401b0,a1_pointer=0x1a668,a2_pointer=0x1a674,
        a2_is_length=False,local_literal_dereference=False,read_extent_or_self_describing_object_proved=False,new_carrier_proposed=False),
      negative_fixtures=negatives,
      future_actual_stage_requirements=dict(old_allocations=641,new_allocations=5,total_allocations=646,
        old_true_UND=30,resolved_only=[x['name'] for x in proposals],expected_remaining_UND=25,
        unchanged_RELA=8107,new_RELA=0,new_RO_bytes=40,new_code_bytes=0,new_RAM_views=0,
        preserve_all_old_storage_metadata_and_semantic_relocations=True,
        verify_each_new_real_GLOBAL_OBJECT_offset0_default_visibility_exact_NUL_bytes=True,
        numeric_ABS_or_old_section_alias_is_not_provider=True,
        preserve_three_open_canonicals=['__tsl9v4160_conditional_address_1a638','__tsl9v4160_conditional_address_1a668','__tsl9v4160_conditional_address_1a674']),
      no_original_resident_source_or_candidate_prototype_used_to_set_object_size=True,
      original_resident_ABI_proved=False,resident_maximum_read_extent_proved=False,
      native_generated=False,ROOT_modified=False,D_modified=False,target_executed=False,emulation=False,network=False,hardware=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();j=derive()
    path=OUT/'review.json';b=(json.dumps(j,indent=2)+'\n').encode('utf-8')
    if a.check:
        need(path.read_bytes()==b,'readonly rederived report')
        if (OUT/'seal.json').exists():
            for name,row in load(OUT/'seal.json')['files'].items():
                q=OUT/name;need(q.parent==OUT and q.stat().st_size==row['bytes'] and SHA(q.read_bytes())==row['sha256'],'sealed member')
    else:path.write_bytes(b)
    print(json.dumps(dict(passed=True,check=a.check,current_actual_UND=30,proposed_data_identity_objects=5,
          proposed_RO_bytes=40,open_data=3,negative_fixtures_rejected=len(j['negative_fixtures']),native_generated=False)))

if __name__=='__main__':main()
