"""Additional real direct dependencies of explicitly conditional entry graphs."""
from pathlib import Path
import hashlib,importlib.util,json,runpy,subprocess,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup';SHA=lambda b:hashlib.sha256(b).hexdigest()

def main():
    tpath=W/'apk-analysis/tsl9-v4160-opaque-contracts-2026-10-21/body-triage/triage.json';assert SHA(tpath.read_bytes())=='3a9aed2516b41f40274f668bb5d1ac4a983a61ab269847ed40bd41c3f85fe7ad';t=json.loads(tpath.read_text())
    bpath=PROJECT/'build/data-anchor-extension-a137702d5f1041ec919699a600e75a60/verification.json';assert SHA(bpath.read_bytes())=='b7c1f42a25b5cc7b1824ae58a8764d7357865f4e31d285527f3c7b5e55712515';base=json.loads(bpath.read_text());alloc=base['allocations']
    fw=Path(t['source']['path']);raw=fw.read_bytes();assert SHA(raw)==t['source']['sha256']
    decoder=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';s=importlib.util.spec_from_file_location('closure_flow',decoder);flow=importlib.util.module_from_spec(s);s.loader.exec_module(flow);flow.B=raw
    primary={n['va']:n for g in t['graphs']if g['entry']!=0x901a for n in g['instructions']}
    def old(pc):return[dict(section=name,**a)for name,a in alloc.items()if a['originalVA']<=pc<a['originalVA']+a['bytes']]
    oldboundaries=set()
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA']
        while pc<a['originalVA']+a['bytes']:
            oldboundaries.add(pc);width,_,_,_=flow.flow(pc);pc+=width
        assert pc==a['originalVA']+a['bytes']
    roots=sorted({c['target']for c in t['conditional_direct_controls']if c['sourcePC']in primary and c['target']not in primary and not old(c['target'])})
    # Newly exposed conditional registry input, independently confirmed by the
    # consumer reviewer: this is not a body selected for its appearance.
    high=int.from_bytes(raw[0x13d18-0x8000:0x13d1c-0x8000],'little');low=int.from_bytes(raw[0x13d1c-0x8000:0x13d20-0x8000],'little')
    assert high&127==0x17 and high>>7&31==10 and low&127==0x13 and low>>15&31==10 and low>>7&31==10
    assert (0x13d18+flow.S(high&0xfffff000,32)+flow.S(low>>20,12))&0xffffffff==0x13eb4
    assert flow.flow(0x13d20)[3]['target']==0x9124
    callback_seeds=[dict(originalVA=0x13eb4,materialization_highPC=0x13d18,materialization_lowPC=0x13d1c,registration_callPC=0x13d20,registration_callee=0x9124,consumer_callPC=0x9058,conditional_value_flow_only=True,raw_pair_hex=raw[0x13d18-0x8000:0x13d20-0x8000].hex())]
    pending=list(roots)+[r['originalVA']for r in callback_seeds];done=set();graphs=[]
    while pending:
        entry=pending.pop(0)
        if entry in done:continue
        done.add(entry);nodes={};todo=[(entry,None,'entry')];stops=[];outside=[];bad=[];limits=[];calls=[]
        while todo:
            pc,src,why=todo.pop()
            if pc in nodes:continue
            prior=old(pc)
            if prior:
                valid=len(prior)==1 and prior[0]['kind']=='code'and pc in oldboundaries
                stops.append(dict(sourcePC=src,target=pc,kind=why,old_storage=prior,actual_old_instruction_boundary=valid))
                if not valid:bad.append(dict(pc=pc,reason='old_noncode_or_invalid_boundary'))
                continue
            if pc in primary:
                stops.append(dict(sourcePC=src,target=pc,kind=why,known_primary_instruction=primary[pc]));continue
            if not 0x8000<=pc<0x8000+len(raw)or pc&1:outside.append(dict(sourcePC=src,target=pc));continue
            if len(nodes)>=40000:limits.append(dict(pc=pc,reason='hard_safety_budget'));break
            width,kind,edges,call=flow.flow(pc)
            if pc+width>0x8000+len(raw):limits.append(dict(pc=pc,reason='truncated_instruction'));continue
            if kind in('unsupported_or_invalid','exception_instruction'):bad.append(dict(pc=pc,reason=kind))
            nodes[pc]=dict(va=pc,bytes=width,raw_hex=raw[pc-0x8000:pc-0x8000+width].hex(),flow=kind,successors=edges)
            if call:
                calls.append(dict(sourcePC=pc,**call))
                if 'target'in call and call['target']not in primary and not old(call['target'])and call['target']not in done:pending.append(call['target'])
            for target in edges:todo.append((target,pc,'fallthrough'if target==pc+width and kind!='direct_jump'else'explicit_control'))
        ranges=[]
        for pc,n in sorted(nodes.items()):
            if not ranges or ranges[-1]['end_exclusive']!=pc:ranges.append(dict(originalVA=pc,end_exclusive=pc+n['bytes']))
            else:ranges[-1]['end_exclusive']=pc+n['bytes']
        for r in ranges:r.update(bytes=r['end_exclusive']-r['originalVA'],sha256=SHA(raw[r['originalVA']-0x8000:r['end_exclusive']-0x8000]))
        args=[str(flow.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000']
        for r in ranges:args+=['-c',f"pdj {sum(r['originalVA']<=pc<r['end_exclusive']for pc in nodes)} @ {r['originalVA']}"]
        mismatch=[]
        if ranges:
            run=subprocess.run(args+['-c','q',str(fw)],capture_output=True,text=True,encoding='utf-8',timeout=90);assert run.returncode==0
            dis={n['addr']:n for line in run.stdout.splitlines()if line.strip()for n in json.loads(line)}
            for pc,n in nodes.items():
                d=dis.get(pc)
                if not d or d['size']!=n['bytes']or d['bytes']!=n['raw_hex']or'invalid'in d['opcode']:mismatch.append(pc)
                else:n['disassembly']=d['opcode']
        overlap=[pc for pc,n in nodes.items()if any(x in nodes for x in range(pc+2,pc+n['bytes'],2))]
        graphs.append(dict(entry=entry,entry_kind='conditional_registry_callback_followup'if entry==0x13eb4 else'necessary_direct_dependency_conditional_on_initial_nine_entry_assumptions',instructions=[nodes[pc]for pc in sorted(nodes)],ranges=ranges,bytes=sum(n['bytes']for n in nodes.values()),calls=calls,known_storage_stop_edges=stops,unknown_indirect_sites=[dict(sourcePC=pc,kind=n['flow'],raw_hex=n['raw_hex'])for pc,n in sorted(nodes.items())if n['flow']in('indirect_call','indirect_tail')],outside_edges=outside,limits=limits,unsupported=bad,r2_mismatches=mismatch,instruction_conflicts=overlap,passed=not(outside or limits or bad or mismatch or overlap),whole_original_function_or_ABI_proved=False))
    nodes={n['va']:n for g in graphs for n in g['instructions']};ranges=[]
    for pc,n in sorted(nodes.items()):
        if not ranges or ranges[-1]['end_exclusive']!=pc:ranges.append(dict(originalVA=pc,end_exclusive=pc+n['bytes']))
        else:ranges[-1]['end_exclusive']=pc+n['bytes']
    for r in ranges:r.update(bytes=r['end_exclusive']-r['originalVA'],sha256=SHA(raw[r['originalVA']-0x8000:r['end_exclusive']-0x8000]))
    pairs=[];special=[];controls=[]
    for pc,n in sorted(nodes.items()):
        width,kind,edges,call=flow.flow(pc)
        targets=([edges[0]]if kind in('conditional_branch','direct_jump')else[])+([call['target']]if call and'target'in call else[])
        for target in targets:controls.append(dict(sourcePC=pc,target=target,kind=kind))
        v=int.from_bytes(bytes.fromhex(n['raw_hex']),'little')
        if width==4 and v&127==0x17:
            lo=int.from_bytes(raw[pc+4-0x8000:pc+8-0x8000],'little');op=lo&127
            if pc+4 in nodes and op in(3,0x13,0x23)and lo>>15&31==v>>7&31:
                imm=((lo>>25<<5)|(lo>>7&31))if op==0x23 else lo>>20;pairs.append(dict(highPC=pc,lowPC=pc+4,target=(pc+flow.S(v&0xfffff000,32)+flow.S(imm,12))&0xffffffff,low_type='S'if op==0x23 else'I',high_raw_hex=n['raw_hex'],low_raw_hex=nodes[pc+4]['raw_hex']))
            else:special.append(dict(highPC=pc,raw_hex=n['raw_hex'],following_raw_hex=raw[pc+4-0x8000:pc+12-0x8000].hex()))
    result=dict(schema='ID2966-conditional-runtime-necessary-direct-closure-v1',passed=all(g['passed']for g in graphs),source=t['source'],baseline_receipt=str(bpath),baseline_receipt_sha256=SHA(bpath.read_bytes()),original_primary_triage=dict(path=str(tpath),sha256=SHA(tpath.read_bytes())),initial_missing_direct_roots=roots,additional_conditional_callback_seeds=callback_seeds,all_dependency_entries=sorted(done),graphs=graphs,instructions=[nodes[pc]for pc in sorted(nodes)],physical_ranges=ranges,total_unique_new_bytes=sum(r['bytes']for r in ranges),normal_PCREL_pairs=pairs,special_AUIPC=special,direct_controls=controls,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
    (HERE/'direct-closure-triage.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=result['passed'],initial_roots=len(roots),all_entries=len(done),code=result['total_unique_new_bytes'],ranges=len(ranges),instructions=len(nodes),pairs=len(pairs),special=special,unknown_indirect=[s for g in graphs for s in g['unknown_indirect_sites']],limits=[g['limits']for g in graphs if g['limits']],unsupported=[g['unsupported']for g in graphs if g['unsupported']])))

if __name__=='__main__':main()
