"""Bounded source-proof checks only. No new native integration verdict or producer execution."""
import argparse
import importlib.util
import json
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('independent_frontier_parser',HERE/'inspect.py')
parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
need=parser.need

def check(workspace):
    r=parser.Review(workspace);r.baseline_contract();root=workspace/'apk-analysis/tsl9-v4160-direct-frontier-2026-10-20';ret=r.retained;before=ret['objects']['c'];alloc=ret['allocations']
    pins={'triage/triage.json':'5c3c9136562e62f98b2f8f4d257a4b5a87e71e635a085ff43bf445ae0fbc594b','triage/relationships.json':'264a5fcf95fd8858dd58120d60434bfdb38c747a5bbcc9bcdd022526b1405992','triage/validation.json':'adf799e6f24ce4c27b90d33a0e232a953fc5f90f76f8a331eae766ffcf5ede2b','materialized-review/copy-source-proof.json':'239bc1096bd43554712a6e09d7bb79d47ddd3a07ae5847ebc70fd1b02cc1477c','materialized-review/dispatch-proof.json':'ec482c9abc31d95e23c250e54219355cf31d48bd711f3b98c31dfa532a371635','materialized-review/dispatch-relationships.json':'0bd187422d23c56056f5a1de738428a85f5383817b83db28f60156f15137ff58'}
    data={}
    for name,digest in pins.items():
        raw=r.read(root/name);need(parser.sha(raw)==digest,'Exact-frozen-input-'+name);data[name]=json.loads(raw)
    tri=data['triage/triage.json'];rel=data['triage/relationships.json'];val=data['triage/validation.json'];copy=data['materialized-review/copy-source-proof.json'];dispatch=data['materialized-review/dispatch-proof.json']
    for name,digest in val['source_files'].items():need(parser.sha(r.read(root/'triage'/name))==digest,'Triage-validator-source-pin')
    need(tri['source']['sha256']==parser.FW_SHA and tri['baseline_receipt_sha256']==parser.BASELINE_RECEIPT_SHA and tri['existing_allocations']==alloc,'Triage-fixed-source-and-actual-baseline')
    roots={x['symbol']['name'] for x in before.relocations if x['symbol']['index']==0 and x['type'] in(16,17,44,45)}-{'__tsl9v4160_rom_entry'}
    need(len(roots)==84 and {g['symbol'] for g in tri['graphs']}==roots,'All84-actual-ordinary-direct-identities')
    def graph(g):
        rows={x['va']:x for x in g['instructions']};need(len(rows)==len(g['instructions']),'Unique-graph-instruction-starts');edges={};physical={};calls=[]
        for pc,i in rows.items():
            raw=bytes.fromhex(i['raw_hex']);width=4 if int.from_bytes(raw[:2],'little')&3==3 else 2;w=int.from_bytes(raw,'little');nxt=pc+width
            need(width==len(raw)==i['bytes'] and raw==r.raw[pc-parser.BASE:pc-parser.BASE+width],'Original-instruction-size-and-byte-equality')
            j=parser.indirect(pc,width,w);d=parser.direct(pc,width,w)
            if j:flow={'indirect-call':'indirect_call','return-via-ra':'return','non-return-indirect-jump':'indirect_tail'}[j['kind']];successors=[nxt] if flow=='indirect_call' else []
            elif d:
                conditional=d[0] in(16,44);is_call=(d[0]==17 and(w>>7)&31!=0)or(d[0]==45 and w&0xe003==0x2001)
                flow='conditional_branch' if conditional else 'direct_call' if is_call else 'direct_jump';successors=[d[1],nxt] if conditional else [nxt] if is_call else [d[1]]
                if is_call:calls.append((pc,d[1],nxt))
            else:flow='linear';successors=[nxt]
            need((flow,successors)==(i['flow'],i['successors']),'All-raw-CFG-successor-fields');edges[pc]=successors
            for k,b in enumerate(raw):need(pc+k not in physical,'No-overlapping-graph-instructions');physical[pc+k]=b
        reached=set();pending=[g['entry']]
        while pending:
            pc=pending.pop()
            if pc in reached or pc not in rows:continue
            reached.add(pc);pending.extend(edges[pc])
        need(reached==set(rows),'All-selected-nodes-reachable-under-normal-call-return-premise')
        need(Counter(calls)==Counter((x['site'],x['target'],x['return_address']) for x in g['calls'] if 'target'in x),'Raw-direct-calls-and-return-addresses')
        if 'reachable_ranges'in g:
            selected=set()
            for v in g['reachable_ranges']:
                a,b=v['start'],v['end_exclusive'];need(b-a==v['bytes'] and parser.sha(r.raw[a-parser.BASE:b-parser.BASE])==v['sha256'],'Reachable-interval-hash');selected.update(range(a,b))
            need(selected==set(physical) and len(physical)==g['reachable_bytes'] and g['span']['bytes']-len(physical)==g['hole_bytes'],'All-reachable-ranges-and-unfilled-holes')
            need(not any(g.get(k) for k in('limits','unsupported_sites','instruction_overlap_sites','r2_mismatch_sites','unclosed_linear_boundary')) and not g['full_original_function_extent_proved'],'No-hidden-cutoff-or-whole-function-claim')
        return rows,physical
    main_rows={};main_bytes={}
    for g in tri['graphs']:
        rows,physical=graph(g);need(not(set(rows)&set(main_rows)) and not(set(physical)&set(main_bytes)),'Main84-have-no-shared-physical-storage');main_rows.update(rows);main_bytes.update(physical)
    need(len(main_rows)==1002 and len(main_bytes)==rel['total_unique_reachable_bytes']==rel['proposed_unique_new_bytes']==2992 and len(rel['proposed_physical_fragments'])==84,'Actual2992B84-fragment-union')
    for fragment in rel['proposed_physical_fragments']:
        a,b=fragment['start'],fragment['end_exclusive'];need(b-a==fragment['bytes'] and parser.sha(r.raw[a-parser.BASE:b-parser.BASE])==fragment['sha256'] and set(range(a,b))<=set(main_bytes),'Proposed-physical-range-only-visited-bytes')
    pair_sites=set()
    for p in rel['AUIPC_inventory']:
        pc,lp=p['originalPC'],p['lowPC'];hi=int.from_bytes(bytes.fromhex(main_rows[pc]['raw_hex']),'little');lo=int.from_bytes(bytes.fromhex(main_rows[lp]['raw_hex']),'little')
        need(lp==pc+4 and hi&127==0x17 and(hi>>7)&31==(lo>>15)&31,'Own-adjacent-AUIPC-low-register-pair')
        imm=parser.signed(lo>>20,12) if p['low_type']=='I' else parser.signed(((lo>>25)<<5)|((lo>>7)&31),12)
        need((pc+parser.signed(hi&0xfffff000,32)+imm)&0xffffffff==p['target'],'Raw-PCREL-target-not-guessed-symbol-type');pair_sites.add(pc)
    need(len(pair_sites)==119 and pair_sites=={pc for pc,i in main_rows.items() if i['bytes']==4 and int.from_bytes(bytes.fromhex(i['raw_hex']),'little')&127==0x17},'Every-main-AUIPC-covered')
    all_rows=dict(main_rows);all_bytes=dict(main_bytes);follow=[]
    for v in val['necessary_followups']:
        raw=r.read(v['path']);need(parser.sha(raw)==v['sha256'],'Each-necessary-followup-pin');f=json.loads(raw);rows,physical=graph(f['graph'])
        need(len(physical)==v['bytes'] and not(set(physical)&set(all_bytes)),'Followup-only-new-visited-bytes');all_rows.update(rows);all_bytes.update(physical);follow.append(dict(entry=v['originalVA'],bytes=len(physical),hole_bytes=f['graph']['hole_bytes']))
    need(sum(x['bytes'] for x in follow)==264 and len(all_bytes)==3256,'Four-followups264B-before-finite-cases')
    for g in dispatch['graphs']:
        rows,physical=graph(g)
        for pc,i in rows.items():need(pc not in all_rows or all_rows[pc]['raw_hex']==i['raw_hex'],'Finite-case-shared-instruction-identity');all_rows[pc]=i
        for pc,b in physical.items():need(pc not in all_bytes or all_bytes[pc]==b,'Finite-case-shared-physical-identity');all_bytes[pc]=b
    need(len(all_bytes)==3312 and set(range(0x1805a,0x180f0))<=set(all_bytes),'Proposed3312B-union-and150B-visited-coalescing-not-span-fill')
    old_code=set(pc for a in alloc.values() if a['kind']=='code' for pc in range(a['originalVA'],a['originalVA']+a['bytes']));need(not(set(all_bytes)&old_code),'No-new-code-duplicates453-old-allocations')
    reuse=[]
    for v in val['required_existing_code_storage']:
        s=before.bysection[v['section']];sym=before.symbol(v['real_provider']);records=[x for x in before.relocations if x['section']==v['section']]
        need(parser.sha(s['data'])==v['sha256'] and s['size']==v['bytes']==140 and s['flags']==6 and len(records)==v['existing_RELA_count']==17,'Existing13D48-full140B17RELA')
        need((sym['index'],sym['type'],sym['size'],sym['value'])==(s['index'],2,140,0),'Actual-existing-FUNC-provider-not-ABS')
        for e in v['new_to_old_control_edges']:
            i=all_rows[e['sourcePC']];raw=bytes.fromhex(i['raw_hex']);need(raw.hex()==e['raw_hex'] and parser.direct(e['sourcePC'],len(raw),int.from_bytes(raw,'little'))==(17,v['originalVA']),'Every-new-to-old-edge-real-encoded-JAL')
        need(not any(i['flow'] in('linear','conditional_branch','direct_call','indirect_call') and pc+i['bytes']==v['originalVA'] for pc,i in all_rows.items()),'No-new-to-old-operand-free-fallthrough')
        reuse.append(dict(originalVA=v['originalVA'],bytes=len(s['data']),RELA=len(records),provider=sym['name']))
    helper=copy['helper'];s=before.bysection[helper['section']];need(s['size']==helper['bytes']==182 and parser.sha(s['data'])==helper['sha256'],'Existing19BF0-helper-exact-storage')
    helper_graph=dict(entry=helper['originalVA'],instructions=helper['CFG'],calls=[]);helper_rows,_=graph(helper_graph)
    def w(pc):return int.from_bytes(bytes.fromhex(helper_rows[pc]['raw_hex']),'little')
    source_loads=[]
    for pc,i in helper_rows.items():
        v=w(pc)
        if i['bytes']==4 and v&127==3 and(v>>15)&31==11:
            f=(v>>12)&7;need(f in(2,4),'Only-word-or-unsigned-byte-source-reads');source_loads.append((pc,4 if f==2 else 1,parser.signed(v>>20,12)))
        elif i['bytes']==2 and v&0xe003==0x4000 and 8+((v>>7)&7)==11:
            imm=((v>>5)&1)<<6|((v>>10)&7)<<3|((v>>6)&1)<<2;source_loads.append((pc,4,imm))
    need(source_loads==[(0x19c08,1,0),(0x19c22,1,0)]+[(pc,4,n*4) for n,pc in enumerate(range(0x19c40,0x19c60,4))]+[(0x19c68,4,-4),(0x19c92,4,0)],'All-source-read-widths-prefix-nine-word-unroll-and-tail')
    need(w(0x19bf0)==0x00a5c7b3 and w(0x19bf4)==0x8b8d and w(0x19bf6)==0x00c50733,'Alignment-XOR-mask-and-destination-end')
    need((w(0x19c3c)&0x707f,(w(0x19c3c)>>15)&31,(w(0x19c3c)>>20)&31)==(0x7063,15,12),'Unsigned-unroll-guard-current-destination-versus-rounded-end-minus32')
    need(w(0x19c34)==0xffc77693 and w(0x19c38)==0xfe068613 and w(0x19c60)==0x02458593 and w(0x19c88)==0x02478793 and w(0x19c68)==0xffc5a803,'Round-end-minus32-36B-advances-and-ninth-word-after-advance')
    certificates=[]
    for c in copy['proofs']:
        base,N=c['base'],c['N'];need(N in(96,94,106) and base+N==c['end_exclusive'] and parser.sha(r.raw[base-parser.BASE:base-parser.BASE+N])==c['sha256'],'Exact-conditional-source-carrier-interval')
        hp=c['highPC'];hi=int.from_bytes(r.raw[hp-parser.BASE:hp-parser.BASE+4],'little');lo=int.from_bytes(r.raw[hp+4-parser.BASE:hp+8-parser.BASE],'little');n=int.from_bytes(r.raw[c['N_PC']-parser.BASE:c['N_PC']-parser.BASE+4],'little')
        need(hi&127==0x17 and(hi>>7)&31==(lo>>15)&31==(lo>>7)&31==11 and lo&0x707f==0x13 and(hp+parser.signed(hi&0xfffff000,32)+parser.signed(lo>>20,12))&0xffffffff==base,'Caller-own-PCREL-source-a1')
        need(n&0x707f==0x13 and(n>>7)&31==12 and(n>>15)&31==0 and parser.signed(n>>20,12)==N,'Actual-caller-N-a2-constant')
        call=c['callPC'];v=int.from_bytes(r.raw[call-parser.BASE:call-parser.BASE+4],'little');need(parser.direct(call,4,v)==(17,0x19bf0) and(v>>7)&31==1,'Actual-caller-JAL-to-real19BF0')
        raw_dest=r.raw[c['destPC']-parser.BASE:c['destPC']-parser.BASE+2].hex();need(raw_dest==c['dest_raw'] and raw_dest in('0a85','4800'),'Actual-SP-or-SP-plus4-destination-expression-not-chosen-address')
        all_cases=[]
        for cert in c['all_alignment_interval_certificate']:
            sm,dm=cert['source_mod4'],cert['destination_mod4'];reads=[]
            if sm!=dm:reads=[(k,k+1,1) for k in range(N)];prefix=groups=words=tail=None
            else:
                prefix=(-dm)&3;W=(N-prefix)//4*4;groups=W//36;words=(W%36)//4;tail=N-prefix-W
                reads=[(k,k+1,1) for k in range(prefix)]+[(prefix+k,prefix+k+4,4) for k in range(0,W,4)]+[(k,k+1,1) for k in range(prefix+W,N)]
            declared=[]
            for interval in cert['source_read_intervals']:
                a,b,z=interval['start_offset'],interval['end_offset_exclusive'],interval['read_width'];need(z in(1,4) and 0<=a<b<=N and(b-a)%z==0,'Each-read-interval-within-source-and-width');declared.extend((k,k+z,z) for k in range(a,b,z))
            need(reads==declared and(prefix,groups,words,tail)==tuple(cert[k] for k in('prefix_bytes','unroll_groups','remaining_words','tail_bytes')),'Independent-all16-alignment-prefix36B-tail-arithmetic')
            need(Counter(k for a,b,_ in reads for k in range(a,b))==Counter(range(N)),'Every-source-byte-exactly-once-no-overread');all_cases.append((sm,dm))
        need(set(all_cases)=={(a,b) for a in range(4) for b in range(4)} and len(all_cases)==16 and c['source_aligned_mod4']==base%4==0,'Every-alignment-case-covered')
        need(not c['physical_destination_validity_or_callee_ABI_proved'] and not c['whole_original_object_extent_proved'],'Conditional-range-not-physical-stack-or-whole-object-claim')
        certificates.append(dict(originalVA=base,bytes=N,alignment_cases=16,read_widths=[1,4],source_read_interval=[base,base+N],destination_conditions=c['destination_conditions'],physical_stack_or_ABI_verified=False))
    need(sum(c['bytes'] for c in certificates)==296,'Three-conditional-readonly-carriers296B')
    return dict(status='preliminary_frozen_source_proofs_checked_awaiting_final_native',integration_passed=None,sealed=False,frozen_input_hashes=pins,baseline_receipt_sha256=parser.BASELINE_RECEIPT_SHA,source_firmware_sha256=parser.FW_SHA,triage=dict(ordinary_direct_roots=len(roots),main_code_bytes=len(main_bytes),main_instructions=len(main_rows),main_fragments=len(rel['proposed_physical_fragments']),main_AUIPC_pairs=len(pair_sites),necessary_followups=follow,pre_finite_code_bytes=3256,proposed_final_visited_code_union=len(all_bytes),existing_storage_reuse=reuse,final_native_plan_still_required=True),conditional_copy_source_proofs=certificates,source_copy_helper=dict(originalVA=helper['originalVA'],bytes=s['size'],sha256=parser.sha(s['data']),source_load_sites=[dict(PC=pc,width=z,immediate=imm) for pc,z,imm in source_loads],no_instruction_or_CPU_execution=True),limits=['Caller-SP destinations and D>=32/no32wrap are explicit model premises, not physical RAM or ABI verification.','Final actual current code/RELA and finite/literal incoming rescan are pending.','1AB58 remains a base-UND obligation; no full8B object has been admitted.'],target_execution=False,emulation=False,network=False,hardware=False,target_ready=False,native_bin=False)

def main():
    args=argparse.ArgumentParser();args.add_argument('--workspace',type=Path,default=parser.WORKSPACE);args.add_argument('--write',action='store_true');a=args.parse_args();need(a.workspace.is_absolute() and a.workspace.is_dir(),'Existing-explicit-workspace-only');need(not(HERE/'final-audit.json').exists(),'No-preliminary-writes-after-seal')
    result=check(a.workspace.resolve());raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    if a.write:(HERE/'preliminary-evidence.json').write_bytes(raw)
    print(json.dumps(dict(status=result['status'],integration_passed=None,sealed=False,triage=result['triage'],conditional_copy_bytes=sum(x['bytes'] for x in result['conditional_copy_source_proofs']),evidence_sha256=parser.sha(raw)),sort_keys=True))

if __name__=='__main__':main()
