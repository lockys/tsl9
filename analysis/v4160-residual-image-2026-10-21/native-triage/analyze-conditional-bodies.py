"""Additional real direct dependencies of explicitly conditional entry graphs."""
from pathlib import Path
import hashlib,importlib.util,json,runpy,subprocess,sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];PROJECT=W/'experiments/tsl9-v4160-startup';SHA=lambda b:hashlib.sha256(b).hexdigest()

def main():
    fw=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin';raw=fw.read_bytes();assert SHA(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    tpath=HERE/'ingress-inventory.json';t=json.loads(tpath.read_text());assert t['passed']and t['baseline_receipt']['sha256']=='8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852'
    bpath=PROJECT/'build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json';assert SHA(bpath.read_bytes())=='8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852';base=json.loads(bpath.read_text());alloc=base['allocations']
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
    roots=[0x85c8,0x8b90];callback_seeds=[];dispatches={}
    record_words=[int.from_bytes(raw[va-0x8000:va-0x8000+4],'little')for va in [0x19de0,0x19de4,0x19de8]];assert record_words==[0x8b90,0,0x85c8]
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
        graphs.append(dict(entry=entry,entry_kind='conditional_role_record_entry_unproved_resident_consumption'if entry in [0x85c8,0x8b90] else'necessary_dependency_from_conditional_role_record_entry',instructions=[nodes[pc]for pc in sorted(nodes)],ranges=ranges,bytes=sum(n['bytes']for n in nodes.values()),calls=calls,known_storage_stop_edges=stops,unknown_indirect_sites=[dict(sourcePC=pc,kind=n['flow'],raw_hex=n['raw_hex'])for pc,n in sorted(nodes.items())if n['flow']in('indirect_call','indirect_tail')],outside_edges=outside,limits=limits,unsupported=bad,r2_mismatches=mismatch,instruction_conflicts=overlap,passed=not(outside or limits or bad or mismatch or overlap),whole_original_function_or_ABI_proved=False))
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
    result=dict(schema='ID2966-conditional-residual-record-entry-closure-v1',passed=all(g['passed']for g in graphs),source=t['source'],baseline_receipt=str(bpath),baseline_receipt_sha256=SHA(bpath.read_bytes()),original_primary_triage=dict(path=str(tpath),sha256=SHA(tpath.read_bytes())),initial_missing_direct_roots=roots,additional_conditional_callback_seeds=callback_seeds,all_dependency_entries=sorted(done),finite_dispatches=list(dispatches.values()),graphs=graphs,instructions=[nodes[pc]for pc in sorted(nodes)],physical_ranges=ranges,total_unique_new_bytes=sum(r['bytes']for r in ranges),normal_PCREL_pairs=pairs,special_AUIPC=special,direct_controls=controls,network=False,target_executed=False,emulation=False,hardware=False,native_BIN=False)
    (HERE/'conditional-bodies.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=result['passed'],initial_roots=len(roots),all_entries=len(done),code=result['total_unique_new_bytes'],ranges=len(ranges),instructions=len(nodes),pairs=len(pairs),special=special,unknown_indirect=[s for g in graphs for s in g['unknown_indirect_sites']],limits=[g['limits']for g in graphs if g['limits']],unsupported=[g['unsupported']for g in graphs if g['unsupported']])))

if __name__=='__main__':main()
