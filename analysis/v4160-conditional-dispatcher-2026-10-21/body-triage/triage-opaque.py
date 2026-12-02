"""Offline opaque-use ledger and explicitly hypothetical raw entry CFGs.

Only writes in this script's own new scope. Does not execute target instructions.
"""
from pathlib import Path
import collections, hashlib, importlib.util, json, runpy, subprocess, sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
PROJECT = W / 'experiments/tsl9-v4160-startup'
BASE = PROJECT / 'build/data-anchor-extension-96064cc66aec4f5e9fc950f985ed0530/verification.json'
BASE_SHA = 'fac5f7b420cf6666539a9c460affa20e48f7d01131634f4e4ac69331607db40b'
FW = W / 'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FW_SHA = '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
DECODER = W / 'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-review/review-vectors.py'
PRIOR = W / 'apk-analysis/tsl9-v4160-data-contracts-2026-10-20/resident-interface/actual-references.json'
PRIOR_SHA = 'eca16e95161910851842d0791d74bde0da82b90946850947f8f2428e2c915833'
ROOTS = [0x901a, 0xb0d0, 0x11442, 0x119c8, 0x17476, 0x1995c, 0x174ee, 0x1979a, 0x197be, 0x197f0]
NON_ENTRY = [0x19de0, 0x19dec, 0x19dfc, 0x1a0d8, 0x1a69c, 0x1ab1c]
SHA = lambda b: hashlib.sha256(b).hexdigest()

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m

def main():
    assert SHA(BASE.read_bytes()) == BASE_SHA and SHA(PRIOR.read_bytes()) == PRIOR_SHA
    baseline = json.loads(BASE.read_text()); previous = json.loads(PRIOR.read_text())
    assert baseline['passed'] and len(baseline['allocations']) == 599
    raw = FW.read_bytes(); assert len(raw) == 76800 and SHA(raw) == FW_SHA
    flow = load(DECODER, 'opaque_raw_flow'); flow.B = raw
    ELF = runpy.run_path(str(PROJECT / 'verify.py'))['ELF']
    alloc = baseline['allocations']; modes = {}
    for mode in ('c', 'cpp'):
        receipt = baseline['modes'][mode]
        elf = ELF(Path(receipt['integrated_object']))
        witness = ELF(BASE.parent / mode / 'ADDRESS-WITNESS-ONLY.elf')
        assert SHA(elf.raw) == receipt['integrated_sha256']
        assert SHA(witness.raw) == receipt['numeric_witness_sha256']
        assert len(elf.relocations) == 6672 and len(receipt['undefined_symbols']) == 23
        prior = {n: witness.symbol[n]['value'] for n in receipt['undefined_symbols']}
        for va in ROOTS + NON_ENTRY:
            name = '__tsl9v4160_address_' + format(va, 'x')
            assert prior[name] == va
            assert elf.symbol[name]['index'] == elf.symbol[name]['type'] == elf.symbol[name]['size'] == 0
        for name, a in alloc.items():
            if a['kind'] == 'RAM': continue
            s = elf.byname[name]; assert s['size'] == a['bytes']
            ws = witness.byname[name]
            assert ws['address'] == a['originalVA'] and ws['data'] == raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
        modes[mode] = (elf, witness, prior)
    elf, witness, prior = modes['c']
    providers = []
    for s in elf.symbols:
        if s['bind'] == 1 and 0 < s['index'] < len(elf.sections):
            section = elf.sections[s['index']]['name']
            if section in alloc:
                providers.append(dict(name=s['name'], originalVA=alloc[section]['originalVA']+s['value'], section=section, section_value=s['value'], elf_type=s['type'], size=s['size']))
    def normalize(r, e=elf, und=prior):
        s = e.symbols[r['symbol_index']]
        if s['index'] == 0: return (und[s['name']] if s['name'] else 0) + r['addend']
        if s['index'] == 0xfff1: return s['value'] + r['addend']
        return alloc[e.sections[s['index']]['name']]['originalVA'] + s['value'] + r['addend']
    refs = [dict(sourcePC=alloc[r['section']]['originalVA']+r['offset'], section=r['section'], type=r['type'], symbol=r['target'], addend=r['addend'], normalized_target=normalize(r)) for r in elf.relocations]
    cppe, _, cppund = modes['cpp']
    assert collections.Counter((r['section'],r['offset'],r['type'],normalize(r)) for r in elf.relocations) == collections.Counter((r['section'],r['offset'],r['type'],normalize(r,cppe,cppund)) for r in cppe.relocations)
    pinned = {}; receipts = []; boundary = {}
    def chain(path):
        r = json.loads(path.read_text()); receipts.append(dict(path=str(path),sha256=SHA(path.read_bytes())))
        for name, digest in r['source_files'].items():
            p=PROJECT/name; assert SHA(p.read_bytes()) == digest
            if p.name.endswith('-cfg.json'): pinned[str(p)] = digest
        if 'baseline_receipt' in r:
            p=Path(r['baseline_receipt']); assert SHA(p.read_bytes()) == r['baseline_receipt_sha256']; chain(p)
    chain(BASE)
    for name, digest in pinned.items():
        d=json.loads(Path(name).read_text())
        groups=[(g.get('entry'),g.get('instructions',[])) for g in d.get('graphs',[])] + [(None,d.get('instructions',[]))]
        for owner, rows in groups:
            for n in rows:
                pc=n.get('va')
                if pc is None: continue
                assert n['raw_hex']==raw[pc-0x8000:pc-0x8000+n['bytes']].hex()
                boundary.setdefault(pc,[]).append(dict(path=name,sha256=digest,root=owner,raw_hex=n['raw_hex'],bytes=n['bytes']))
    def containing(pc):
        return [dict(section=n,**a) for n,a in alloc.items() if a['originalVA'] <= pc < a['originalVA']+a['bytes']]
    graphs=[]
    for entry in ROOTS:
        todo=[(entry,None,'assumed_entry')]; nodes={}; stops=[]; outside=[]; limits=[]; bad=[]; calls=[]
        while todo:
            pc,src,why=todo.pop()
            if pc in nodes: continue
            old=containing(pc)
            if old:
                exact=[p for p in providers if p['originalVA']==pc and p['elf_type']==2]
                valid=len(old)==1 and old[0]['kind']=='code' and (pc in boundary or exact)
                stops.append(dict(sourcePC=src,target=pc,kind=why,storage=old,boundary=boundary.get(pc,[]),exact_FUNC_providers=exact,verified_code_boundary=bool(valid)))
                if not valid: bad.append(dict(pc=pc,reason='old_noncode_or_unproved_boundary'))
                continue
            if not 0x8000<=pc<0x8000+len(raw) or pc&1:
                outside.append(dict(sourcePC=src,target=pc,kind=why));continue
            if len(nodes)>=40000:
                limits.append(dict(pc=pc,reason='hard_safety_budget_no_completion_claim'));break
            width,kind,edges,call=flow.flow(pc)
            if pc+width>0x8000+len(raw): limits.append(dict(pc=pc,reason='truncated_instruction'));continue
            if kind in ('unsupported_or_invalid','exception_instruction'):bad.append(dict(pc=pc,reason=kind))
            n=dict(va=pc,bytes=width,raw_hex=raw[pc-0x8000:pc-0x8000+width].hex(),flow=kind,successors=edges)
            nodes[pc]=n
            if call:calls.append(dict(sourcePC=pc,**call))
            for target in edges:
                todo.append((target,pc,'linear_fallthrough' if target==pc+width and kind!='direct_jump' else 'explicit_control'))
        ranges=[]
        for pc,n in sorted(nodes.items()):
            if not ranges or ranges[-1]['end_exclusive']!=pc:ranges.append(dict(originalVA=pc,end_exclusive=pc+n['bytes']))
            else:ranges[-1]['end_exclusive']=pc+n['bytes']
        for r in ranges:r.update(bytes=r['end_exclusive']-r['originalVA'],sha256=SHA(raw[r['originalVA']-0x8000:r['end_exclusive']-0x8000]))
        argv=[str(flow.R2),'-n','-q','-a','riscv','-b','32','-m','0x8000']
        for r in ranges:argv+=['-c',f"pdj {sum(r['originalVA']<=pc<r['end_exclusive'] for pc in nodes)} @ {r['originalVA']}"]
        mismatches=[]
        if ranges:
            run=subprocess.run(argv+['-c','q',str(FW)],capture_output=True,text=True,encoding='utf-8',timeout=90);assert run.returncode==0
            dis={n['addr']:n for line in run.stdout.splitlines() if line.strip() for n in json.loads(line)}
            for pc,n in nodes.items():
                d=dis.get(pc)
                if not d or d['size']!=n['bytes'] or d['bytes']!=n['raw_hex'] or 'invalid' in d['opcode']:mismatches.append(pc)
                else:n['disassembly']=d['opcode']
        conflicts=[pc for pc,n in nodes.items() if any(v in nodes for v in range(pc+2,pc+n['bytes'],2))]
        covered={v for pc,n in nodes.items() for v in range(pc,pc+n['bytes'])}
        span=max(covered)+1-min(covered) if covered else 0
        graphs.append(dict(entry=entry,canonical_symbol='__tsl9v4160_address_'+format(entry,'x'),entry_assumption='execution begins at this original byte address; resident callback invocation and C ABI are not proved',canonical_elf_type=0,canonical_size=0,instructions=[nodes[pc] for pc in sorted(nodes)],ranges=ranges,bytes=len(covered),span_bytes=span,hole_bytes=span-len(covered),calls=calls,old_storage_stop_edges=stops,unknown_indirect_sites=[dict(sourcePC=pc,kind=n['flow'],raw_hex=n['raw_hex']) for pc,n in sorted(nodes.items()) if n['flow'] in ('indirect_call','indirect_tail')],outside_edges=outside,limits=limits,unsupported=bad,r2_mismatches=mismatches,instruction_conflicts=conflicts,conditional_capture_syntactically_supported=not(limits or outside or bad or mismatches or conflicts),complete_original_function_or_ABI_proved=False))
    nodes={};owners={}
    for g in graphs:
        for n in g['instructions']:
            if n['va'] in nodes:assert n==nodes[n['va']]
            nodes[n['va']]=n;owners.setdefault(n['va'],[]).append(g['entry'])
    fragments=[]
    for pc,n in sorted(nodes.items()):
        if not fragments or fragments[-1]['end_exclusive']!=pc:fragments.append(dict(originalVA=pc,end_exclusive=pc+n['bytes']))
        else:fragments[-1]['end_exclusive']=pc+n['bytes']
    for f in fragments:f.update(bytes=f['end_exclusive']-f['originalVA'],sha256=SHA(raw[f['originalVA']-0x8000:f['end_exclusive']-0x8000]),owner_entries=sorted({o for pc in nodes if f['originalVA']<=pc<f['end_exclusive'] for o in owners[pc]}))
    controls=[];pairs=[];special=[];gp=[]
    for pc,n in sorted(nodes.items()):
        width,kind,edges,call=flow.flow(pc)
        targets=([edges[0]] if kind in ('conditional_branch','direct_jump') else [])+([call['target']] if call and 'target' in call else [])
        for target in targets:controls.append(dict(sourcePC=pc,target=target,kind=kind,current_actual_captured_use=False,conditional_on_assumed_entry=True,existing_storage=containing(target),new_graph_owners=owners.get(target,[])))
        bits=int.from_bytes(bytes.fromhex(n['raw_hex']),'little')
        if width==4 and bits&127==0x17:
            lo=int.from_bytes(raw[pc+4-0x8000:pc+8-0x8000],'little');op=lo&127;rd=bits>>7&31
            if pc+4 in nodes and op in (3,0x13,0x23) and lo>>15&31==rd:
                imm=((lo>>25<<5)|(lo>>7&31)) if op==0x23 else lo>>20
                pairs.append(dict(highPC=pc,lowPC=pc+4,target=(pc+flow.S(bits&0xfffff000,32)+flow.S(imm,12))&0xffffffff,low_type='S' if op==0x23 else 'I',high_raw_hex=n['raw_hex'],low_raw_hex=nodes[pc+4]['raw_hex']))
            else:special.append(dict(highPC=pc,raw_hex=n['raw_hex'],following_raw_hex=raw[pc+4-0x8000:pc+12-0x8000].hex()))
        if width==4 and bits&127 in (3,0x13,0x23) and bits>>15&31==3:
            op=bits&127;imm=((bits>>25<<5)|(bits>>7&31)) if op==0x23 else bits>>20
            gp.append(dict(sourcePC=pc,raw_hex=n['raw_hex'],numeric_model_GP=0x20004000,offset=flow.S(imm,12),numeric_address=(0x20004000+flow.S(imm,12))&0xffffffff,disassembly=n.get('disassembly'),runtime_value_and_ABI_known=False))
    incoming_controls=[];incoming_linear=[];all_current_nodes={}
    for name,a in alloc.items():
        if a['kind']!='code':continue
        pc=a['originalVA'];end=pc+a['bytes']
        while pc<end:
            width,kind,edges,call=flow.flow(pc);assert pc+width<=end
            all_current_nodes[pc]=dict(bytes=width,kind=kind,section=name)
            ts=([edges[0]] if kind in ('conditional_branch','direct_jump') else [])+([call['target']] if call and 'target' in call else [])
            for t in ts:
                if t in ROOTS+NON_ENTRY or t in nodes:incoming_controls.append(dict(sourcePC=pc,target=t,kind=kind,source_section=name,raw_hex=raw[pc-0x8000:pc-0x8000+width].hex()))
            for t in edges:
                if t==pc+width and kind!='direct_jump' and t in nodes:incoming_linear.append(dict(sourcePC=pc,target=t,kind=kind,source_section=name))
            pc+=width
    # Actual same-site ADD/SUB pairs, not guesses based on symbol prefixes.
    addsites={}
    for r in refs:
        if r['type'] in (35,39):addsites.setdefault((r['section'],r['sourcePC']),[]).append(r)
    relative=[]
    for (section,pc),rows in addsites.items():
        adds=[r for r in rows if r['type']==35];subs=[r for r in rows if r['type']==39];assert len(adds)==len(subs)==1
        target=adds[0]['normalized_target'];base=subs[0]['normalized_target']
        assert ((target-base)&0xffffffff)==int.from_bytes(raw[pc-0x8000:pc-0x8000+4],'little')
        if target in ROOTS+NON_ENTRY or target in nodes:relative.append(dict(sourcePC=pc,target=target,base=base,section=section))
    assert len(addsites)==534
    # Non-relocated computed local dispatches proved in the existing source chain.
    special_current=[dict(sourcePC=0x8556,targets=list(range(0x855a,0x8598,4))),dict(sourcePC=0x85b6,targets=list(range(0x855a,0x8594,4)))]
    # Fresh actual symbol materializations must match the previously established ledger.
    relevant=[r for r in refs if r['normalized_target'] in ROOTS+NON_ENTRY and r['type'] in (23,)]
    assert len(relevant)==17
    raw_pairs=[]
    for h in relevant:
        pc=h['sourcePC'];v=int.from_bytes(raw[pc-0x8000:pc-0x8000+4],'little');lo=int.from_bytes(raw[pc+4-0x8000:pc+8-0x8000],'little')
        assert v&127==0x17 and lo&127==0x13 and (v>>7&31)==(lo>>15&31)
        assert (pc+flow.S(v&0xfffff000,32)+flow.S(lo>>20,12))&0xffffffff==h['normalized_target']
        low=[r for r in refs if r['sourcePC']==pc+4 and r['type']==24 and r['normalized_target']==pc];assert len(low)==1
        raw_pairs.append(dict(high=h,own_LOW=low[0],register=v>>7&31,raw_pair_hex=raw[pc-0x8000:pc-0x8000+8].hex()))
    assert {(x['high']['sourcePC'],x['high']['normalized_target'],x['raw_pair_hex']) for x in raw_pairs}=={(x['highPC'],x['address'],x['raw_pair_hex']) for x in previous['actual_references']}
    materialized_ingress=[r for r in refs if r['type']==23 and r['normalized_target'] in nodes]
    seedpath=W/'apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/consumer-proof/seeds.json'
    seedsha='5a762db08b49c6664502b4a899539de945dac3d9e6712ce2f361fed8db96c46a';assert SHA(seedpath.read_bytes())==seedsha
    seed=json.loads(seedpath.read_text());reg=seed['registration_to_call'];assert reg['selected_slot_consumer']['entry']==0x901a
    parentpath=HERE.parent/'parent-dispatcher-context.json';parentsha='8ca4e686abe7acfec1a1154bfe976cc33c06eb6375158ee41e88c00a132374fe';assert SHA(parentpath.read_bytes())==parentsha
    parent=json.loads(parentpath.read_text());g901a=graphs[0]
    assert len(g901a['instructions'])==parent['instruction_count']==38 and parent['bytes']==g901a['bytes']==96
    assert [(n['va'],n['raw_hex']) for n in g901a['instructions']]==[(n['addr'],n['bytes']) for n in parent['raw']]
    use_rows=[]
    for va in ROOTS+NON_ENTRY:
        name='__tsl9v4160_address_'+format(va,'x')
        rs=[r for r in refs if r['symbol']==name]
        use_rows.append(dict(name=name,originalVA=va,actual_symbol=dict(elf.symbol[name]),current_actual_references=rs,current_direct_references=[r for r in rs if r['type'] in (16,17,44,45)],current_relative32_target_references=[r for r in relative if r['target']==va],current_containing_storage=containing(va),hypothetical_code_diagnostic=va in ROOTS,proved_resident_callback_invocation=False,code_appearance_is_not_entry_evidence=True))
    result=dict(schema='ID2966-opaque16-conditional-entry-triage-v1',passed=all(g['conditional_capture_syntactically_supported'] for g in graphs),source=dict(path=str(FW),sha256=FW_SHA,bytes=len(raw),model_base=0x8000),baseline_receipt=dict(path=str(BASE),sha256=BASE_SHA),actual_object=dict(path=str(Path(baseline['modes']['c']['integrated_object'])),sha256=SHA(elf.raw),allocations=len(alloc),RELA=len(refs),UND=len(prior)),cpp_actual_object_sha256=SHA(cppe.raw),prior_resident_context=dict(path=str(PRIOR),sha256=PRIOR_SHA),current_use_ledger=use_rows,current_materialization_HI_count=len(relevant),current_direct_ingress_to_hypothetical_union=incoming_controls,current_relative32_ingress_to_hypothetical_union=relative,relative32_expressions_checked=len(addsites),known_self_dispatches_checked=special_current,graphs=graphs,instructions=[nodes[pc] for pc in sorted(nodes)],physical_union_fragments=fragments,total_unique_conditional_bytes=sum(f['bytes'] for f in fragments),shared_instruction_starts=[pc for pc,o in owners.items() if len(o)>1],conditional_direct_controls=controls,normal_PCREL_pairs=pairs,special_AUIPC=special,GP_relative_accesses=gp,old_CFG_pins=[dict(path=p,sha256=d) for p,d in pinned.items()],receipt_chain=receipts,non_entry_pointer_arguments_not_decoded=NON_ENTRY,current_actual_new_direct_or_relative_consumer_proof=False,original_resident_carrier_available=False,prototype_or_whole_function_proved=False,native_provider_generated=False,network=False,target_executed=False,emulated=False)
    result.update(current_actual_raw_HI_own_LOW_pairs=raw_pairs,current_linear_or_return_continuation_ingress_to_hypothetical_union=incoming_linear,current_materialized_ingress_to_hypothetical_union=materialized_ingress,dispatcher_existing_consumer_certificate=dict(path=str(seedpath),sha256=seedsha,registration_to_call=reg),parent_independent_901a_disassembly=dict(path=str(parentpath),sha256=parentsha),implementation_candidate=dict(entry=0x901a,bytes=96,instructions=38,canonical_symbol_remains_UND=True,new_storage_identity_type='NOTYPE',source_C_ABI_proved=False),other15_native_authorized=False,passed_meaning='input pins, C/C++ original-byte/semantic equality and bounded conditional diagnostic consistency; not resident invocation or ABI proof')
    encoded=json.dumps(result,indent=2)+'\n'
    if '--check' in sys.argv:assert (HERE/'triage.json').read_text()==encoded
    else:(HERE/'triage.json').write_text(encoded)
    print(json.dumps(dict(passed=result['passed'],diagnostic_roots=len(graphs),unique_diagnostic_bytes=result['total_unique_conditional_bytes'],candidate901a_bytes=96,candidate901a_instructions=38,current_direct_ingress=len(incoming_controls),current_relative_ingress=len(relative),current_linear_ingress=len(incoming_linear),pairs=len(pairs),special=len(special),native_generated=False)))

if __name__=='__main__':main()
