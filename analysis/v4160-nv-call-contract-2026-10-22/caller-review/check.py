"""Bounded original NV callback caller def-use, never CPU/ISA execution."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
FW='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
PINS={'v4160-callback-frontiers-2026-10-22/binding-review':'16d33830cd05b0fb49b4ecf576b1657cf4c6a5bedabd4ccc63dc73ef3ef1f551','v4160-nv-write-2026-10-22/source-review':'c29430e22451a71a2acbcf0afea199f4b6053d09309597eb4082a52fbafa677a','v4160-nv-write-2026-10-22/native-review':'5c181678de6496edf38ba409dadb4bc93fdd520bd870c36073db2c08397683f4'}
ORIGINAL={'App_config':(0x199e2,0x19b16),'write_cb':(0x197be,0x197f0),'timer':(0x19764,0x1979a),'unlock':(0x18e98,0x18eb6),'lock':(0x18eb6,0x18ec4),'erase':(0x18ec4,0x18ef2),'program':(0x18ef2,0x18f56)}
BANK={**{n:'A'+str(n-10) for n in range(10,18)},5:'T0',6:'T1',7:'T2',28:'T3',29:'T4',30:'T5',31:'T6'}
DIFFERENCES={11,12,13,14,15}

def need(v,m):
    if not v:raise ValueError(m)
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def case(root,n):return next(p for p in (root/'analysis'/n,root/'apk-analysis'/('tsl9-'+n)) if p.is_dir())
def names(mask):return [BANK[n] for n in BANK if mask&(1<<n)]

def source_gate(original,candidates,reference_original,reference_candidates):
    need(set(original)==set(ORIGINAL) and set(candidates)==set(reference_candidates),'Exact bounded source group membership')
    for k in ORIGINAL:need(original[k]==reference_original[k],'Pinned actual original operands '+k)
    for name,rec in candidates.items():
        need(set(rec['groups'])=={'initializer','post_init','table_init','free'},'Four bounded candidate caller groups')
        for k,g in rec['groups'].items():need(g==reference_candidates[name]['groups'][k],'Pinned actual candidate operands '+name+'/'+k)

def context(root):
    folders={n:case(root,n) for n in PINS};B=runpy.run_path(str(folders['v4160-callback-frontiers-2026-10-22/binding-review']/'check.py'))
    for n,pin in PINS.items():B['closed'](folders[n],pin)
    C,decode,R,old=B['context'](root)
    _,_,rows,rdecode,prior=R['context'](root)
    return B,C,decode,R,rdecode,folders,old,prior

def defuse(original,record,R,bound=True,bank=None):
    """Finite may-def/use masks over actual CFG/call edges, not value execution."""
    selected=DIFFERENCES if bank is None else set(bank)
    groups=dict(original);groups.update(record['groups']);idx={k:{x['PC']:x for x in g} for k,g in groups.items()}
    graph={k:R['cfg'](g) for k,g in groups.items()};entries={g[0]['PC']:k for k,g in groups.items()}
    calls={k:{x['PC']:x['target'] for x in g['calls']} for k,g in graph.items()}
    tb=groups['table_init'][0]['PC'];post=groups['post_init'][0]['PC'];init=groups['initializer'][0]['PC']
    initial_stack=(('App_config',0x19aee),('initializer',init+0xd0),('post_init',post+0xc8))
    todo=[('table_init',tb+0x9e,initial_stack,sum(1<<n for n in selected))];seen={};reads=set();kills=set();front={};returns={}
    def boundary(store,key,mask):store[key]=store.get(key,0)|mask
    while todo:
        owner,pc,stack,mask=todo.pop();node=(owner,pc,stack)
        if node in seen and mask&~seen[node]==0:continue
        seen[node]=seen.get(node,0)|mask
        need(pc in idx[owner],'Captured caller CFG node');x=idx[owner][pc];op=x['op'];nextpc=pc+x['bytes']
        for n in (x['rs1'],x['rs2']):
            if n in selected and mask&(1<<n):reads.add((owner,pc,n))
        if x['rd'] in selected and mask&(1<<x['rd']):kills.add((owner,pc,x['rd']));mask&=~(1<<x['rd'])
        if pc in calls[owner]:
            target=calls[owner][pc]
            if owner=='table_init' and pc==tb+0x9c:
                if not bound:boundary(front,('unbound_config60',owner,pc,None),mask);continue
                target=0x197be
            if target not in entries:
                boundary(front,('unreviewed_direct_callee' if target is not None else 'unresolved_computed_callee',owner,pc,target),mask);continue
            todo.append((entries[target],target,stack+((owner,nextpc),),mask));continue
        if op=='jalr' and x['rd']==0:
            boundary(returns,(owner,pc),mask)
            if stack:
                caller,ret=stack[-1];todo.append((caller,ret,stack[:-1],mask))
            else:boundary(front,('external_return',owner,pc,None),mask)
            continue
        if op=='jal':edges=[x['target']]
        elif op in ('beq','bne','blt','bltu','bge','bgeu'):edges=[nextpc,x['target']]
        else:edges=[nextpc]
        for q in edges:todo.append((owner,q,stack,mask))
    return dict(candidate=record['candidate'],config60_binding_assumed=bound,tracked_entry_registers=[BANK[n] for n in BANK if n in selected],static_nodes=len(seen),
      reads_before_first_write=[dict(body=o,PC=p,register=BANK[n]) for o,p,n in sorted(reads)],
      first_writes_across_paths=[dict(body=o,PC=p,register=BANK[n]) for o,p,n in sorted(kills)],
      local_returns=[dict(body=o,PC=p,may_retain_callback_exit=names(m)) for (o,p),m in sorted(returns.items())],
      frontiers=[dict(kind=k,body=o,PC=p,target=t,may_retain_callback_exit=names(m)) for (k,o,p,t),m in sorted(front.items())],
      path_branches='Both edges of every actual branch; includes free null/out-of-range/merge and repeated write paths.',
      unknown_callees_summarized_as_preserving=False,PSABI_clobber_permission=False,ISA_execution=False)

def facts(original,candidates,R):
    profiles=[]
    for rec in candidates.values():
        profiles.append(defuse(original,rec,R))
        profiles.append(defuse(original,rec,R,False))
        profiles.append(defuse(original,rec,R,True,BANK))
    for p in profiles:
        if p['config60_binding_assumed'] and p['tracked_entry_registers']==[BANK[n] for n in BANK if n in DIFFERENCES]:
            need(not p['reads_before_first_write'],'No changed A1..A5 read before overwrite on bounded source paths')
            need(p['frontiers'] and all(x['PC']==0x19af8 and x['target']==0x19106 and not x['may_retain_callback_exit'] for x in p['frontiers']),'All five differences killed before precise next unreviewed callee')
    return dict(profiles=profiles,
      actual_call_sites=[dict(candidate=name,config_base=R['SOURCE'][name][5],table_entry=rec['groups']['table_init'][0]['PC'],config60_load_PC=rec['groups']['table_init'][0]['PC']+0x8e,config60_load_raw_hex='585c',call_PC=rec['groups']['table_init'][0]['PC']+0x9c,call_raw_hex='0297',return_jump_PC=rec['groups']['table_init'][0]['PC']+0x9e,return_jump_raw_hex='f9b7',loop_header=rec['groups']['table_init'][0]['PC']+0x6c) for name,rec in candidates.items()],
      actual_write_arguments=dict(A0='u32(fresh config+8 + fresh u16(config+12) * preincrement S2)',A1='fresh u16(config+12) >> 2; ignored by original write',A2='fresh R32(S1+32), allocated temporary source pointer',pre_call_store='W32(A2,A0) immediately before callback',S2_incremented_before_call=True,
        conditional_unchanged_defaults=dict(config8=0x08077c00,config12_block_bytes=256,config14_iterations=3,word_count=64,destinations=[0x08077c00,0x08077d00,0x08077e00]),defaults_used_to_prune_liveness=False),
      pointer_binding=dict(record_base='entry App SP+16',record_offset=60,store_stack_offset=76,runtime_pointer=0x197be,
        original_code_ranges=[dict(VA=0x19a80,file_offset=0x11a80,bytes=4,raw_hex='17070000',effect='AUIPC A4,0'),dict(VA=0x19a84,file_offset=0x11a84,bytes=4,raw_hex='1307e7d3',effect='ADDI A4,A4,-706'),dict(VA=0x19a88,file_offset=0x11a88,bytes=2,raw_hex='bac6',effect='SW A4,76(SP)')],
        computed_runtime_word_little_endian='be970100',literal_pointer_file_offset_proved=False,complete_pair_and_store_bytes=10,
        previous=dict(VA=0x19a7e,file_offset=0x11a7e,raw_hex='bac4',effect='SW A4,72(SP), record+56'),next=dict(VA=0x19a8a,file_offset=0x11a8a,raw_hex='1167',effect='LUI A4,0x4000'),analysis_VA_mapping_only=True,physical_mapping_proved=False),
      frame=dict(original_bytes=32,new_bytes=16,original_source_slot='callback entrySP-20..-17',original_fresh_reload_PC=0x197d2,new_source_held_in='S0',common_RA_slot='entrySP-4..-1',common_incoming_S0_slot='entrySP-8..-5',additional_new_incoming_S1_slot='entrySP-12..-9',
        original_pre_reload_write_addresses=[0x40022004,0x40022024,0x40022010,0x40022014],
        pre_reload_saved_source_unchanged_only_if='saved source word disjoint from those MMIO writes, other saved frame words and all asynchronous writes',
        retained_known_caller_explicit_SP_accesses_below_current_frame=False,
        frame_residue_observation_proved_absent_globally=False,source_reload_equivalent_only_under_no_adverse_alias=True),
      direct_timer_callers_in_reviewed_source=[dict(PC=0x197e2,target=0x19764,A0=1)],exhaustive_firmware_callers_enumerated=False,
      changed_exit_registers=['A1','A2','A3','A4','A5'],
      conditional_original_caller_register_projection=True,whole_memory_or_caller_replacement_proved=False,full_original_ABI_proved=False,
      first_unreviewed_edge=dict(PC=0x19af8,raw_hex='eff0efe0',kind='direct JAL RA',target=0x19106,normal_return=0x19afc,required_for_broader_claim='Actual callee body and memory observers of differing private-frame residue; no blind preserving summary.'),
      premises=['Original slot400A4 really uses the exact candidate; installed identity is not proved.','Original App record reaches this path and stays bound to197BE at+60; S0/config/heap preservation across prior read/allocator/optional+52 callbacks and no intervening pointer modification.','All code, loads/stores, valid aligned original32B/new16B frames, returns and original/native polls complete normally.','Same live readable GP scale byte, same fresh MMIO/input observations, no asynchronous code/register interference.','No adverse config/heap/source/destination/frame/MMIO alias or writes; differing private-frame residue excluded from observers.'],
      installed_ROM_proved=False,hardware_compatible=False,hardware=False,BIN_generated=False,ISA_execution=False)

def metadata(root):
    B,C,decode,R,rdecode,folders,old,prior=context(root)
    if (HERE/'seal.json').exists():B['closed'](HERE,sha(HERE/'seal.json'))
    ledger=read(HERE/'ledger.json');base=read(folders['v4160-callback-frontiers-2026-10-22/binding-review']/'ledger.json')['groups'];oldc=read(old['v4160-adc-caller-2026-10-22/continuation-review']/'ledger.json')['candidates'];oldinit={x['candidate']:x for x in read(prior/'ledger.json')['candidates']}
    blobs={};original=ledger['original'];candidates=ledger['candidates']
    for k,(a,z) in ORIGINAL.items():
        raw=b''.join(bytes.fromhex(x['raw_hex']) for x in original[k]);blobs[('original',k)]=raw
        need(len(raw)==z-a and C.rows(raw,a,decode)==original[k]==base[k],'All exact original bytes/operands '+k)
    for name,rec in candidates.items():
        need(rec['HEX_sha256']==R['SOURCE'][name][1],'Original candidate HEX identity')
        expected_mapped=[]
        for k,g in rec['groups'].items():
            raw=b''.join(bytes.fromhex(x['raw_hex']) for x in g);blobs[(name,k)]=raw
            expected=oldinit[name]['rows'] if k=='initializer' else oldc[name]['groups'][k]
            need(C.rows(raw,g[0]['PC'],rdecode)==g==expected,'All exact candidate original bytes/operands '+name+'/'+k)
            R['cfg'](g)
            a=g[0]['PC'];flash=R['source_address'](name,a)
            expected_mapped.append(dict(group=k,view_start=a,view_end_exclusive=a+len(raw),source_flash_start=flash,source_flash_end_exclusive=flash+len(raw),bytes=len(raw),rows=len(g),sha256=hashlib.sha256(raw).hexdigest(),holes_materialized=False))
            need(not any(x['rs1']==2 and x['memory_width'] and x['immediate']<0 for x in g),'Known resident callers have no explicit access below current SP frame')
        need(rec['mapped_ranges']==expected_mapped,'Every candidate source mapping/extent/hash')
    reference_candidates={name:dict(groups={**{k:rec['groups'][k] for k in ('table_init','post_init','free')},'initializer':oldinit[name]['rows']}) for name,rec in oldc.items()}
    source_gate(original,candidates,base,reference_candidates)
    proof=facts(original,candidates,R);need(proof==read(HERE/'def-use.json'),'Bounded source def-use replay')
    return B,C,decode,R,rdecode,original,candidates,blobs,proof

def controls(C,decode,R,rdecode,original,candidates,blobs):
    cases=[('original','App_config',0x19a84,'immediate'),('original','App_config',0x19af2,'rd'),('original','write_cb',0x197c4,'immediate'),('carrier','table_init',0x44152,'rs1'),('carrier','table_init',0x44154,'target'),('carrier','table_init',0x44124,'immediate'),('carrier','post_init',0x43c94,'rd'),('carrier','free',0x20000138,'rd'),('carrier','initializer',0x43de2,'rs1')]
    out=[];keys=('PC','bytes','op','rd','rs1','rs2','immediate','target','memory_width')
    for owner,k,pc,field in cases:
        groups=original if owner=='original' else candidates[owner]['groups'];rows=groups[k];a=rows[0]['PC'];old=next(x for x in rows if x['PC']==pc);dec=decode if owner=='original' else rdecode;chosen=None
        for bit in range(old['bytes']*8):
            raw=bytearray(blobs[(owner,k)]);raw[pc-a+bit//8]^=1<<(bit%8)
            try:q=dec(raw[pc-a:],pc)
            except ValueError:continue
            if q[field]==old[field] or any(q[z]!=old[z] for z in keys if z!=field):continue
            chosen=raw,bit,q;break
        need(chosen is not None,'Meaningful actual raw operand mutation');raw,bit,q=chosen;changed=C.rows(raw,a,dec)
        need(changed!=rows,'Changed actual source field')
        if owner=='original':neworig=dict(original);neworig[k]=changed;newc=candidates
        else:
            neworig=original;newc=dict(candidates);rec=dict(candidates[owner]);g=dict(rec['groups']);g[k]=changed;rec['groups']=g;newc[owner]=rec
        counter=None
        if pc in (0x19af2,0x43c94):
            try:counter=defuse(neworig,newc['carrier'],R)
            except ValueError as error:counter=dict(rejected_CFG=str(error))
        try:source_gate(neworig,newc,original,candidates)
        except ValueError as error:reason=str(error)
        else:raise ValueError('Changed actual source operand incorrectly admitted')
        if pc==0x19af2:need(counter and any('A1' in x['may_retain_callback_exit'] for x in counter['frontiers']),'Removing App A1 kill exposes actual A1 escape')
        if pc==0x43c94:need(counter and any(x['register']=='A3' for x in counter['reads_before_first_write']),'Removing post_init A3 kill exposes actual A3 read')
        out.append(dict(owner=owner,group=k,PC=pc,field=field,bit=bit,original=old[field],mutated=q[field],mutated_raw_hex=q['raw_hex'],rejected=True,reason=reason,counterfactual_defuse=counter))
    return out

def inspect(root,firmware=None,candidate_root=None):
    root=Path(root).resolve(strict=True);B,C,decode,R,rdecode,original,candidates,blobs,proof=metadata(root)
    result=dict(schema='TSL9-original-NV-caller-contract-v1',passed=True,metadata_only=firmware is None,actual_original_firmware_read=False,actual_original_source_bytes=0,actual_original_source_rows=0,actual_candidate_HEX_files_read=0,actual_candidate_source_bytes=0,actual_candidate_source_rows=0,
      source_contract=proof,raw_controls_replayed=False,full_original_ABI_proved=False,normal_caller_replacement_proved=False,hardware=False,target_or_ISA_or_ESIL_execution=False,HOST_or_native_execution=False,network=False,BIN_generated=False)
    need(candidate_root is None or firmware is not None,'Explicit candidate-source replay also requires original firmware')
    if firmware is not None:
        need(sha(firmware)==FW and Path(firmware).stat().st_size==76800,'Actual original ID2966 firmware');raw=Path(firmware).read_bytes()
        for k,(a,z) in ORIGINAL.items():need(C.rows(raw[a-0x8000:z-0x8000],a,decode)==original[k],'Actual original complete source '+k)
        neg=controls(C,decode,R,rdecode,original,candidates,blobs)
        result.update(actual_original_firmware_read=True,actual_original_source_bytes=sum(z-a for a,z in ORIGINAL.values()),actual_original_source_rows=sum(len(x) for x in original.values()),raw_controls_replayed=True,raw_controls=len(neg),controls=neg)
        if candidate_root is not None:
            sources=R['actual_sources'](root,Path(candidate_root));nbytes=nrows=0
            for name,(take,_) in sources.items():
                for k,g in candidates[name]['groups'].items():
                    a=g[0]['PC'];size=sum(x['bytes'] for x in g);flash=R['source_address'](name,a)
                    need(C.rows(take(flash,size),a,rdecode)==g,'Actual sparse candidate source '+name+'/'+k);nbytes+=size;nrows+=len(g)
            result.update(actual_candidate_HEX_files_read=2,actual_candidate_source_bytes=nbytes,actual_candidate_source_rows=nrows,holes_materialized=False)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project-root',required=True,type=Path);p.add_argument('--firmware',type=Path);p.add_argument('--candidate-root',type=Path);a=p.parse_args();print(json.dumps(inspect(a.project_root,a.firmware,a.candidate_root)))
