"""Bounded raw/static def-use contracts. Never calls/emulates target code."""
from pathlib import Path
import collections,hashlib,importlib.util,json,re,runpy,subprocess,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup';SHA=lambda b:hashlib.sha256(b).hexdigest()
BASE=PROJECT/'build/data-anchor-extension-ecb8f64d6d3640f2b8d2d6f6f6ad776e/verification.json';BASE_SHA='df90a9590431a62c937231117675a308feac9887a9aebce5825ee9bc76d86c09'
PREVIOUS=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/literal-consumers/review.json';PREVIOUS_SHA='df41679c12e84c6877c34cc166ccb80642bc96a75eea3922c48e8c45ef298d2b'
CFG=PROJECT/'evidence/conditional-runtime-cfg.json';CFG_SHA='ab1fd505f1e6de0e76d1cc27a5ee2e09c4492bd2cf8573c4941400bd42f42c08'
HEADER=W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h';HEADER_SHA='fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e'
SAVED_REVIEW=W/'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/resident-interface/resident-review.json';SAVED_SHA='22544d5dab8353fa36ae1a2a56d42e4856bcf417969f8f0b332cde9c65f0e72f'
OLD23=PROJECT/'build/data-anchor-extension-a137702d5f1041ec919699a600e75a60/verification.json';OLD23_SHA='b7c1f42a25b5cc7b1824ae58a8764d7357865f4e31d285527f3c7b5e55712515'
PLAN=PROJECT/'evidence/conditional-runtime-plan.json';PLAN_SHA='7241a305c9f27b2002168fb1e31e6ae021fce842e16dd6126e11289e5695c032'
REGS=['zero','ra','sp','gp','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3','a4','a5','a6','a7','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t3','t4','t5','t6']
SAVED=set(['sp','gp','tp']+['s'+str(i)for i in range(12)])

def main():
    for p,h in[(BASE,BASE_SHA),(PREVIOUS,PREVIOUS_SHA),(CFG,CFG_SHA),(HEADER,HEADER_SHA),(SAVED_REVIEW,SAVED_SHA),(OLD23,OLD23_SHA),(PLAN,PLAN_SHA)]:assert SHA(p.read_bytes())==h
    baseline=json.loads(BASE.read_text());previous=json.loads(PREVIOUS.read_text());cfg=json.loads(CFG.read_text());saved=json.loads(SAVED_REVIEW.read_text())
    assert baseline['passed']and len(baseline['allocations'])==614 and len(baseline['modes']['c']['undefined_symbols'])==31
    old23=json.loads(OLD23.read_text());plan=json.loads(PLAN.read_text());oldnames=set(old23['modes']['c']['undefined_symbols']);newnames={n for n,m in plan['expected_undefined_symbols'].items()if not m['existing_actual_provider_contract']};assert len(oldnames)==23 and len(newnames)==8 and not oldnames&newnames
    source=Path(cfg['source']['path']);raw=source.read_bytes();assert SHA(raw)==cfg['source']['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    graph=next(g for g in cfg['graphs']if g['entry']==0x119c8);nodes={n['va']:n for n in graph['instructions']};assert len(nodes)==912 and graph['bytes']==2878
    ELF=runpy.run_path(str(PROJECT/'verify.py'))['ELF'];modes={}
    for mode in('c','cpp'):
        e=ELF(Path(baseline['modes'][mode]['integrated_object']));we=ELF(BASE.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
        assert SHA(e.raw)==baseline['modes'][mode]['integrated_sha256']and SHA(we.raw)==baseline['modes'][mode]['numeric_witness_sha256']and len(e.relocations)==7238
        for n in nodes.values():assert n['raw_hex']==raw[n['va']-0x8000:n['va']-0x8000+n['bytes']].hex()
        for name,a in baseline['allocations'].items():
            if a['kind']=='RAM':continue
            ss=we.byname[name];assert ss['address']==a['originalVA']and ss['data']==raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
        und={n:we.symbol[n]['value']for n in baseline['modes'][mode]['undefined_symbols']}
        assert set(und)==oldnames|newnames
        tab=next(s for s in e.sections if s['type']==2)
        for name in und:
            s=e.symbol[name];index=next(k for k,x in enumerate(e.symbols)if x['name']==name)
            assert s['index']==s['type']==s['size']==0 and s['bind']==1 and e.raw[tab['offset']+16*index+13]==0
        def normal(r):
            s=e.symbols[r['symbol_index']]
            if s['index']==0:return(und[s['name']]if s['name']else 0)+r['addend']
            if s['index']==0xfff1:return s['value']+r['addend']
            return baseline['allocations'][e.sections[s['index']]['name']]['originalVA']+s['value']+r['addend']
        actualpairs=[]
        for row in previous['literal_ledger']:
            hi=row['HI_PC'];lo=row['LOW_PC'];hrs=[r for r in e.relocations if baseline['allocations'][r['section']]['originalVA']+r['offset']==hi and r['type']==23];lrs=[r for r in e.relocations if baseline['allocations'][r['section']]['originalVA']+r['offset']==lo and r['type']==24]
            assert len(hrs)==len(lrs)==1 and normal(hrs[0])==row['target']and normal(lrs[0])==hi
            actualpairs.append(dict(highPC=hi,lowPC=lo,target=row['target'],high_symbol=hrs[0]['target'],high_addend=hrs[0]['addend'],own_LOW_symbol=lrs[0]['target']))
        modes[mode]=dict(actual_object_sha256=SHA(e.raw),actual_witness_sha256=SHA(we.raw),RELA=7238,allocations=614,UND=31,literal17_actual_pairs=actualpairs)
    assert modes['c']['literal17_actual_pairs']==modes['cpp']['literal17_actual_pairs']
    decoder=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';sp=importlib.util.spec_from_file_location('literal_rawflow',decoder);flow=importlib.util.module_from_spec(sp);sp.loader.exec_module(flow);flow.B=raw
    command=[str(flow.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000','-c','pdj 912 @ 0x119c8','-c','q',str(source)]
    run=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',timeout=90);assert run.returncode==0;dis={n['addr']:n for n in json.loads(run.stdout)}
    for pc,n in nodes.items():assert dis[pc]['bytes']==n['raw_hex']and dis[pc]['size']==n['bytes']and dis[pc]['opcode']==n['disassembly']
    pred={pc:[]for pc in nodes}
    for pc,n in nodes.items():
        width,kind,edges,call=flow.flow(pc);assert width==n['bytes']and kind==n['flow']and edges==n['successors']
        for t in edges:
            if t in pred:pred[t].append(pc)
    def parts(pc):
        text=nodes[pc]['disassembly'];op,_,tail=text.partition(' ');return op,[x.strip()for x in tail.split(',')if x.strip()]
    def writes(pc,reg):
        op,args=parts(pc)
        if nodes[pc]['flow']in('conditional_branch','direct_jump','indirect_tail','return','mret')or op in('sb','sh','sw','fence','fence.i'):return False
        if nodes[pc]['flow']in('direct_call','indirect_call'):return reg=='ra'
        return bool(args and args[0]==reg and reg!='zero')
    def reaching(pc,reg,mode):
        todo=[(p,())for p in pred[pc]];seen=set();defs={};entries=[];barriers=set()
        while todo:
            p,b=todo.pop()
            # Finite CFG traversal; loop paths need not be unrolled or executed.
            if p in seen:continue
            seen.add(p);n=nodes[p]
            if n['flow']in('direct_call','indirect_call'):
                barriers.add(p)
                if mode=='strict' or reg not in SAVED:
                    defs[(p,'call_unknown')]=dict(PC=p,kind='return_a0_or_arbitrary_call_effect'if reg=='a0'else'arbitrary_call_effect',register=reg,raw_hex=n['raw_hex']);continue
            if writes(p,reg):defs[(p,'write')]=dict(PC=p,kind='explicit_register_definition',register=reg,raw_hex=n['raw_hex'],disassembly=n['disassembly']);continue
            if not pred[p]:entries.append(p)
            todo.extend((q,b)for q in pred[p])
        return list(defs.values()),sorted(set(entries)),sorted(barriers)
    dag={};active=set()
    def resolve(pc,reg,mode,depth=0):
        key=mode+':'+format(pc,'x')+':'+reg
        if key in active:return dict(key=key,constants=[],unknown=True,cycle=True)
        if key in dag:return dag[key]['summary']
        if depth>24:return dict(key=key,constants=[],unknown=True,depth_limit=True)
        active.add(key)
        if reg=='zero':defs=[];entry=[];barriers=[];vals=[0];unknown=False;edges=[]
        else:
            defs,entry,barriers=reaching(pc,reg,mode);vals=[];unknown=bool(entry or not defs);edges=[]
            for definition in defs:
                p=definition['PC'];op,args=parts(p);item=dict(definition=definition,source_queries=[])
                if definition['kind']!='explicit_register_definition':unknown=True;edges.append(item);continue
                def query(r):
                    v=resolve(p,r,mode,depth+1);item['source_queries'].append(v['key']);return v
                value=[];u=False
                try:
                    if op=='li':value=[int(args[1],0)&0xffffffff]
                    elif op=='lui':value=[(int(args[1],0)<<12)&0xffffffff]
                    elif op=='auipc':value=[(p+(int(args[1],0)<<12))&0xffffffff]
                    elif op=='mv':a=query(args[1]);value=a['constants'];u=a['unknown']
                    elif op in('addi','andi','ori','xori','slli','srli','srai'):
                        a=query(args[1]);imm=int(args[2],0);u=a['unknown']
                        for x in a['constants']:
                            value.append({'addi':lambda:(x+imm),'andi':lambda:(x&imm),'ori':lambda:(x|imm),'xori':lambda:(x^imm),'slli':lambda:(x<<(imm&31)),'srli':lambda:(x>>(imm&31)),'srai':lambda:((x-0x100000000 if x&0x80000000 else x)>>(imm&31))}[op]()&0xffffffff)
                    elif op in('add','sub','mul','and','or','xor'):
                        a=query(args[1]);b=query(args[2]);u=a['unknown']or b['unknown']
                        for x in a['constants']:
                            for y in b['constants']:value.append({'add':lambda:x+y,'sub':lambda:x-y,'mul':lambda:x*y,'and':lambda:x&y,'or':lambda:x|y,'xor':lambda:x^y}[op]()&0xffffffff)
                    elif op in('lw','lbu','lb','lhu','lh'):
                        m=re.fullmatch(r'(-?(?:0x[0-9a-f]+|\d+))\((\w+)\)',args[1]);assert m
                        a=query(m[2]);imm=int(m[1],0);item['memory_address_constants']=sorted({(v+imm)&0xffffffff for v in a['constants']});item['memory_address_unresolved']=a['unknown'];item['read_width']={'lw':4,'lbu':1,'lb':1,'lhu':2,'lh':2}[op];u=True
                    else:
                        for x in args[1:]:
                            if x in REGS:query(x)
                        u=True
                except(ValueError,IndexError):u=True
                vals.extend(value);unknown|=u;edges.append(item)
        vals=sorted(set(vals))
        if len(vals)>32:vals=vals[:32];unknown=True
        summary=dict(key=key,constants=vals,unknown=unknown,conditional_saved_register_preservation=bool(mode=='nominal_saved_registers_preserved'and reg in SAVED and barriers),call_barriers=barriers)
        dag[key]=dict(PC=pc,register=reg,mode=mode,reaching_definitions=defs,entry_unknown_at=entry,through_call_barriers=barriers,definition_expression_edges=edges,summary=summary);active.remove(key);return summary
    calls=[]
    for callPC in sorted({r['call_PC']for r in previous['literal_ledger']}):
        assert flow.flow(callPC)[1]=='indirect_call';contracts={}
        for mode in('strict','nominal_saved_registers_preserved'):
            queries={r:resolve(callPC,r,mode)['key']for r in['a'+str(k)for k in range(8)]};queries['call_target_a5']=resolve(callPC,'a5',mode)['key']
            root=dag[queries['call_target_a5']];loads=[x for x in root['definition_expression_edges']if'memory_address_constants'in x]
            seenkeys=set();assumptions=set()
            def visit(key):
                if key in seenkeys or key not in dag:return
                seenkeys.add(key);n=dag[key]
                if n['summary'].get('conditional_saved_register_preservation'):assumptions.update(n['through_call_barriers'])
                for x in n['definition_expression_edges']:
                    for q in x['source_queries']:visit(q)
            visit(queries['call_target_a5'])
            contracts[mode]=dict(register_queries=queries,slot_loads=loads,slot_address_saved_register_preservation_assumption_calls=sorted(assumptions),complete_original_ABI_proved=False)
        pc=callPC+nodes[callPC]['bytes'];uses=[];visited=set();todo=[pc]
        while todo:
            p=todo.pop()
            if p in visited or p not in nodes:continue
            visited.add(p);op,args=parts(p);reads_a0=any('a0'==x or '(a0)'in x for x in args[(1 if writes(p,'a0')else 0):])
            if reads_a0:uses.append(dict(PC=p,raw_hex=nodes[p]['raw_hex'],disassembly=nodes[p]['disassembly'],successors=nodes[p]['successors']));continue
            if writes(p,'a0')or nodes[p]['flow']in('direct_call','indirect_call','indirect_tail','return'):uses.append(dict(PC=p,disassembly=nodes[p]['disassembly'],a0_overwritten_or_forwarded_without_local_read=True));continue
            todo.extend(nodes[p]['successors'])
        calls.append(dict(callPC=callPC,raw_hex=nodes[callPC]['raw_hex'],return_continuation=pc,literal_addresses=[r['target']for r in previous['literal_ledger']if r['call_PC']==callPC],parameter_source_contracts=contracts,first_postcall_a0_uses=uses,opaque_resident_body_available=False,callee_read_width_proved=False))
    headerlines=HEADER.read_bytes().decode('latin1').splitlines();selected=[]
    for k,line in enumerate(headerlines,1):
        if any(s in line for s in('Version           : V1.40','typedef unsigned char           BOOL;','typedef uint8_t                 bStatus_t;','#define VER_FILE','#define LIB_FLASH_BASE_ADDRESSS','#define FUNCITON_BASE_ADDRESSS','#define  BLE_LIB_JT(n)','#define    tmos_memcmp','#define    tmos_memcpy','#define    GAPRole_CentralStartDevice')):selected.append(dict(line=k,text=line))
    assert any('BLE_LIB_JT(2)'in r['text']and'TRUE - same'in r['text']for r in selected)
    assert any('BLE_LIB_JT(6)'in r['text']for r in selected)and any('BLE_LIB_JT(95)'in r['text']for r in selected)
    slots={}
    for c in calls:
        ss={v for x in c['parameter_source_contracts']['nominal_saved_registers_preserved']['slot_loads']for v in x['memory_address_constants']};assert len(ss)==1
        slot=next(iter(ss));slots.setdefault(slot,[]).append(c['callPC'])
        c['nominal_slot_numeric_address']=slot;c['original_slot_pointer_word_available']=False
        c['candidate_interface_if_saved_header_applies']='tmos_memcmp BOOL(src1,src2,uint32len), TRUE same / FALSE different'if slot==0x4003c else'GAPRole_CentralStartDevice(uint8 taskid,pCB,pAppCallbacks)'
        c['candidate_name_not_original_ROM_ABI_proof']=True
    assert len(slots[0x4003c])==15 and slots[0x401b0]==[0x12382]
    snapshot=Path(saved['candidate_pointer_table']['path']);assert SHA(snapshot.read_bytes())==saved['candidate_pointer_table']['file_sha256'];sd=json.loads(snapshot.read_text());table=next(r for r in sd['regions']if r['label']=='public-jump-table-envelope');tablebytes=bytes.fromhex(table['raw_hex']);assert len(tablebytes)==576 and SHA(tablebytes)==saved['candidate_pointer_table']['sha256']
    candidate_slots=[]
    for slot in(0x4003c,0x4004c,0x401b0):
        value=int.from_bytes(tablebytes[slot-0x40000:slot-0x40000+4],'little');coverage=[r for r in saved['candidate_saved_regions']if r['candidate_VA']<=value<r['candidate_VA']+r['bytes']]
        candidate_slots.append(dict(slot=slot,candidate_snapshot_word=value,candidate_source_revision=sd['source']['revision'],numeric_point_in_saved_region_catalog=bool(coverage),candidate_complete_body_available=False,original_target_pointer_word_proved=False))
    assert candidate_slots[0]['candidate_snapshot_word']==0x20000442 and not candidate_slots[0]['numeric_point_in_saved_region_catalog']
    fresh_facts=[]
    for hi,load,call,base_reg,offset in[(0x11d62,0x11d66,0x11d76,22,60),(0x12040,0x12056,0x1205e,26,60),(0x1236a,0x1236e,0x12382,15,432)]:
        h=int.from_bytes(raw[hi-0x8000:hi-0x8000+4],'little');l=int.from_bytes(raw[load-0x8000:load-0x8000+4],'little');assert h&127==0x37 and h>>7&31==base_reg and(h&0xfffff000)==0x40000 and l&127==3 and l>>15&31==base_reg and flow.S(l>>20,12)==offset
        assert not any(nodes[pc]['flow']in('direct_call','indirect_call')for pc in nodes if hi<pc<call)
        fresh_facts.append(dict(base_definition_PC=hi,slot_word_load_PC=load,callPC=call,numeric_slot=0x40000+offset,raw_base_hex=nodes[hi]['raw_hex'],raw_load_hex=nodes[load]['raw_hex'],first_shown_local_path_has_no_intervening_call=True,actual_pointer_word_unknown=True,does_not_close_reentered_loop_or_saved_register_ABI=True))
    derived=previous['derived_pointer_1a638'];first=[0x1a638+6*x for x in range(256)];allp=sorted({0x1a638+6*(2*i+x)for i in range(4)for x in range(256)})
    assert min(first)==derived['first_iteration_before_any_call_after_initialization']['min_pointer_VA']and max(first)==derived['first_iteration_before_any_call_after_initialization']['max_pointer_VA']and max(allp)==derived['max_pointer_VA']
    boundary=0x8000+len(raw);hyp=dict(explicit_assumption='Only if target slot implements the saved candidate tmos_memcmp signature and reads len bytes; not original target proof',assumed_read_width=6,first_iteration_pointer_values_count=len(first),first_iteration_pointer_min=min(first),first_iteration_pointer_max=max(first),first_iteration_max_end_exclusive=max(first)+6,first_iteration_beyond_original_image_bytes=max(first)+6-boundary,loop_conditional_pointer_count=len(allp),loop_conditional_pointer_min=min(allp),loop_conditional_pointer_max=max(allp),loop_max_end_exclusive=max(allp)+6,loop_beyond_original_image_bytes=max(allp)+6-boundary,actual_target_read_extent_proved=False)
    actual_direct=[];actual_linear=[];actual_materialized=[];actual_relative=[];grouped={}
    for rr in e.relocations:
        sourcePC=baseline['allocations'][rr['section']]['originalVA']+rr['offset'];target=normal(rr)
        if rr['type']in(16,17,44,45):
            width,kind,edges,call=flow.flow(sourcePC);rt=call['target']if call and'target'in call else edges[0];assert rt==target
            if target in nodes and sourcePC not in nodes:actual_direct.append(dict(sourcePC=sourcePC,target=target,type=rr['type']))
        if rr['type']==23 and target in nodes:actual_materialized.append(dict(sourcePC=sourcePC,target=target,symbol=rr['target']))
        if rr['type']in(35,39):grouped.setdefault((rr['section'],rr['offset']),[]).append(rr)
    assert len(grouped)==534
    for (sec,off),rs in grouped.items():
        a=[rr for rr in rs if rr['type']==35];b=[rr for rr in rs if rr['type']==39];assert len(a)==len(b)==1
        target=normal(a[0]);base=normal(b[0]);pc=baseline['allocations'][sec]['originalVA']+off;assert(target-base)&0xffffffff==int.from_bytes(raw[pc-0x8000:pc-0x8000+4],'little')
        if target in nodes:actual_relative.append(dict(sourcePC=pc,target=target))
    for sec,a in baseline['allocations'].items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            width,kind,edges,call=flow.flow(pc);assert pc+width<=end
            for target in edges:
                if target==pc+width and kind!='direct_jump'and target in nodes and pc not in nodes:actual_linear.append(dict(sourcePC=pc,target=target,kind=kind))
            pc+=width
    assert not(actual_direct or actual_linear or actual_relative)
    assert actual_materialized==[dict(sourcePC=0x12546,target=0x119c8,symbol='__tsl9v4160_address_119c8')]
    assert all(q in dag for n in dag.values()for edge in n['definition_expression_edges']for q in edge['source_queries'])
    ingress=dict(actual614_raw_direct_external=actual_direct,actual614_raw_linear_or_return_continuation_external=actual_linear,actual7238_HI_materializations=actual_materialized,actual534_relative_targets=actual_relative,known_self_PC_domains=[dict(sourcePC=0x8556,targets=list(range(0x855a,0x8598,4))),dict(sourcePC=0x85b6,targets=list(range(0x855a,0x8594,4)))],arbitrary_indirect_incoming_not_closed=True,all_parameter_DAGs_conditional_on_selected_entry=True)
    marker=b'CH32V20x_BLE_LIB_V1.3\0';marker_offset=raw.find(marker);assert marker_offset>=0
    result=dict(schema='ID2966-literal17-resident-parameter-return-contract-v1',passed=True,source=cfg['source'],baseline_receipt=dict(path=str(BASE),sha256=BASE_SHA),modes=modes,inputs=[dict(path=str(p),sha256=h)for p,h in[(PREVIOUS,PREVIOUS_SHA),(CFG,CFG_SHA),(HEADER,HEADER_SHA),(SAVED_REVIEW,SAVED_SHA),(OLD23,OLD23_SHA),(PLAN,PLAN_SHA)]],literal_address_count=17,unique_callsites=len(calls),conditional_owner_entry=0x119c8,owner_original_bytes=2878,owner_original_instruction_starts=912,callsites=calls,register_source_DAG=dag,fresh_local_slot_facts=fresh_facts,nominal_slot_counts={hex(k):len(v)for k,v in slots.items()},analysis_scope='finite intra-CFG reaching definitions and syntactic constant expression reduction, not target execution or emulation',strict_call_effects='all registers except x0 may change across any unproved direct or indirect call',nominal_mode='explicit assumption only: s0..s11/sp/gp/tp survive calls; a0..a7/temporaries remain unknown after calls',infeasible_path_filtering=False,arbitrary_entry_dynamic_alias_or_callpreservation_proved=False,saved_candidate_header=dict(path=str(HEADER),sha256=HEADER_SHA,declarations=selected,source_version='V1.40',original_target_version_match_proved=False),target_library_marker=dict(file_offset=marker_offset,bytes=len(marker),sha256=SHA(marker),label='CH32V20x_BLE_LIB_V1.3'),saved_candidate_snapshot=dict(path=str(snapshot),sha256=SHA(snapshot.read_bytes()),source=sd['source'],slots=candidate_slots,header_and_snapshot_source_version_identity_proved=False),original_resident_carrier_available=False,literal_read_extent_closed=False,new_RO_carriers=[],actual_31_UND=sorted(oldnames|newnames),all_old23_and_new8_UND_preserved=True,derived_pointer_1a638_hypothetical_candidate_read=hyp,r2=dict(path=str(flow.R2),sha256=SHA(flow.R2.read_bytes()),command=command,all912_raw_bytes_widths_and_mnemonics_match=True),network=False,target_execution=False,emulation=False,hardware=False,native_BIN=False,ROOT_written=False,D_written=False)
    result['current_actual_owner_ingress']=ingress
    encoded=json.dumps(result,indent=2)+'\n'
    if '--check'in sys.argv:assert (HERE/'literal-abi.json').read_text()==encoded
    else:(HERE/'literal-abi.json').write_text(encoded)
    print(json.dumps(dict(passed=True,addresses=17,calls=len(calls),DAG_nodes=len(dag),nominal_slots=[dict(call=hex(c['callPC']),slots=[hex(v)for x in c['parameter_source_contracts']['nominal_saved_registers_preserved']['slot_loads']for v in x['memory_address_constants']],uncertain=any(x['memory_address_unresolved']for x in c['parameter_source_contracts']['nominal_saved_registers_preserved']['slot_loads']))for c in calls],hypothetical_1a638_end=hex(hyp['loop_max_end_exclusive']),no_RO=True)))

if __name__=='__main__':main()
