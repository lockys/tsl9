"""Additional real direct dependencies of explicitly conditional entry graphs."""
from pathlib import Path
import hashlib,importlib.util,json,runpy,subprocess,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup';SHA=lambda b:hashlib.sha256(b).hexdigest()

def main():
    fw=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';raw=fw.read_bytes();assert SHA(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    tpath=W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/flash-reachability/flash-route.json';t=json.loads(tpath.read_text());assert t['passed']and SHA(tpath.read_bytes())=='3ba760b86fc6f7f06da1035daad7b375721abf780a189a22c2a6016e314ae12a'
    bpath=PROJECT/'build/data-anchor-extension-674b00a38c9f45b1a783ca47e4a38b4a/verification.json';assert SHA(bpath.read_bytes())=='e6fa3ef7ea0fc3263a4f9c41659a0936cde86f9cc3aadf501c3e1f3b6f523325';base=json.loads(bpath.read_text());alloc=base['allocations']
    decoder=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py';s=importlib.util.spec_from_file_location('closure_flow',decoder);flow=importlib.util.module_from_spec(s);s.loader.exec_module(flow);flow.B=raw
    primary={}
    def old(pc):return[dict(section=name,**a)for name,a in alloc.items()if a['originalVA']<=pc<a['originalVA']+a['bytes']]
    oldboundaries=set()
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA']
        while pc<a['originalVA']+a['bytes']:
            oldboundaries.add(pc);width,_,_,_=flow.flow(pc);pc+=width
        assert pc==a['originalVA']+a['bytes']
    roots=[0x888c,0x14056]
    callback_seeds=[dict(originalVA=0x13f36,materialization_highPC=0x136a4,materialization_lowPC=0x136a8,registration_callPC=0x136ac,registration_callee=0x9124,consumer_callPC=0x9058,conditional_value_flow_only=True),dict(originalVA=0x13f88,materialization_highPC=0x13dfa,materialization_lowPC=0x13dfe,registration_callPC=0x13e04,registration_callee=0x9124,consumer_callPC=0x9058,conditional_value_flow_only=True)]
    for cb in callback_seeds:
        hi=cb['materialization_highPC'];lo=cb['materialization_lowPC'];v=int.from_bytes(raw[hi-0x8000:hi-0x8000+4],'little');w=int.from_bytes(raw[lo-0x8000:lo-0x8000+4],'little')
        assert v&127==0x17 and v>>7&31==10 and w&127==0x13 and w>>7&31==w>>15&31==10
        assert(hi+flow.S(v&0xfffff000,32)+flow.S(w>>20,12))&0xffffffff==cb['originalVA']
        call=flow.flow(cb['registration_callPC']);assert(call[3]and call[3].get('target')==0x9124)or(call[1]=='direct_jump'and call[2][0]==0x9124)
        cb['raw_pair_hex']=raw[hi-0x8000:lo-0x8000+4].hex()
    assert flow.flow(0x9058)[1]=='indirect_call'

    # Raw finite targets; the independent consumer certificate will be hash-bound
    # before sealing. These edges are table semantics, not encoded direct branches.
    dispatches={}
    for jr,base,count in [(0x126e6,0x1a58c,7),(0x1452c,0x1a6a4,5)]:
        entries=[]
        for index in range(count):
            word=int.from_bytes(raw[base-0x8000+4*index:base-0x8000+4*index+4],'little');target=(base+word)&0xffffffff
            assert target%2==0 and 0x8000<=target<0x8000+len(raw)
            entries.append(dict(index=index,word_originalVA=base+index*4,original_u32=word,target=target))
        dispatches[jr]=dict(sourcePC=jr,base_originalVA=base,entries=entries,domain=list(range(count)),existing_raw_original_VA_fixed_table=(base==0x1a58c),arbitrary_relocation_safe=False)
    assert raw[0x14516-0x8000:0x14518-0x8000].hex()=='1147'
    assert raw[0x126ac-0x8000:0x126ae-0x8000].hex()=='1947'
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
            if pc in dispatches:
                assert kind=='indirect_tail';kind='proved_local_relative_dispatch';edges=sorted({e['target']for e in dispatches[pc]['entries']})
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
        graphs.append(dict(entry=entry,entry_kind='conditional_registry_callback_followup'if entry in [0x13f36,0x13f88] else'conditional_GATT_ingress_or_necessary_direct_dependency',instructions=[nodes[pc]for pc in sorted(nodes)],ranges=ranges,bytes=sum(n['bytes']for n in nodes.values()),calls=calls,known_storage_stop_edges=stops,unknown_indirect_sites=[dict(sourcePC=pc,kind=n['flow'],raw_hex=n['raw_hex'])for pc,n in sorted(nodes.items())if n['flow']in('indirect_call','indirect_tail')],outside_edges=outside,limits=limits,unsupported=bad,r2_mismatches=mismatch,instruction_conflicts=overlap,passed=not(outside or limits or bad or mismatch or overlap),whole_original_function_or_ABI_proved=False))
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
    result=dict(schema='ID2966-GATT-ingress-necessary-direct-closure-v1',passed=all(g['passed']for g in graphs),source=t['source'],baseline_receipt=str(bpath),baseline_receipt_sha256=SHA(bpath.read_bytes()),original_primary_triage=dict(path=str(tpath),sha256=SHA(tpath.read_bytes())),initial_missing_direct_roots=roots,additional_conditional_callback_seeds=callback_seeds,all_dependency_entries=sorted(done),finite_dispatches=list(dispatches.values()),graphs=graphs,instructions=[nodes[pc]for pc in sorted(nodes)],physical_ranges=ranges,total_unique_new_bytes=sum(r['bytes']for r in ranges),normal_PCREL_pairs=pairs,special_AUIPC=special,direct_controls=controls,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
    (HERE/'raw-closure.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=result['passed'],initial_roots=len(roots),all_entries=len(done),code=result['total_unique_new_bytes'],ranges=len(ranges),instructions=len(nodes),pairs=len(pairs),special=special,unknown_indirect=[s for g in graphs for s in g['unknown_indirect_sites']],limits=[g['limits']for g in graphs if g['limits']],unsupported=[g['unsupported']for g in graphs if g['unsupported']])))

if __name__=='__main__':main()
