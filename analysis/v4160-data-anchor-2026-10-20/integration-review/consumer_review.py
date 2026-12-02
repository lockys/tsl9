"""Bounded independent static precheck; no execution of producer/target code."""
import argparse
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
load=importlib.util.spec_from_file_location('data_anchor_preparation',HERE/'inspect.py')
prep=importlib.util.module_from_spec(load);load.loader.exec_module(prep)
need,sha=prep.need,prep.sha
direct,indirect,signed=prep.helper.direct,prep.helper.indirect,prep.helper.signed


def predicate(rows):
    at=lambda pc:int.from_bytes(rows[pc],'little')
    z=at(0xf9ec);need(z&0x707f==0x13 and (z>>7)&31==15 and (z>>15)&31==3 and signed(z>>20,12)==84,'Initial-source-pointer-address-GP-plus84')
    need(rows[0xf9f0].hex()=='9c43','C-LW-a5-through-a5')
    z=at(0xf9f2);need(z&0x707f==0x4003 and (z>>7)&31==14 and (z>>15)&31==15 and signed(z>>20,12)==0,'Source-LBU-a4-at-pointer-plus0')
    z=at(0xf9f6);need(z&3==1 and z>>13==4 and (z>>10)&3==2 and 8+((z>>7)&7)==14 and signed(((z>>12)&1)<<5|((z>>2)&31),6)==7,'C-ANDI-a4-7')
    z=at(0xf9f8);need(z&0xe003==0xc001 and 8+((z>>7)&7)==14 and direct(0xf9f8,2,z)==(44,0xfa22),'Zero-guard-exits-before-base-or-read')
    hi,lo=at(0xf9fa),at(0xf9fe)
    need(hi&127==0x17 and (hi>>7)&31==13 and lo&0x707f==0x13 and (lo>>7)&31==(lo>>15)&31==13,'Base-AUIPC-own-ADDI-a3')
    need((0xf9fa+signed(hi&0xfffff000,32)+signed(lo>>20,12))&0xffffffff==0x1ab58,'Original-base-is-1AB58')
    need(at(0xfa02)==0x9736,'Unscaled-C-ADD-a4-a3')
    z=at(0xfa04);need(z&0x707f==0x4003 and (z>>7)&31==15 and (z>>15)&31==14 and signed(z>>20,12)==0,'Observed-LBU-only-one-byte-effective-offset0')


def run(workspace):
    r=prep.Preparation(workspace);baseline=r.run();base=workspace/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof'
    need(sha(r.read(base/'contract.json'))=='e1cdfc1a97429c24c3fbdbbf058ed32c46d3d39f865575a9513d73b92a22d707','Consumer-contract-final-pin')
    need(sha(r.read(base/'seal.json'))=='8b84682b14878c6fe9ab27a236867355ac0c134b5e2ffd16ef1d75b4de6110a6','Consumer-final-seal-pin')
    contract=r.json(base/'contract.json');seal=r.json(base/'seal.json');need(seal['passed'] and seal['sealed'],'Consumer-terminal-seal')
    for m in seal['members']:
        raw=r.read(base/m['path']);need(len(raw)==m['bytes'] and sha(raw)==m['sha256'],'All-consumer-sealed-members')
    row=r.json(workspace/prep.BASELINE);_,spec=r.spec_for(row);alloc=row['allocations'];addresses=dict(spec['expected_undefined_symbols']);addresses.update({n:v['originalVA'] for n,v in row['new_providers'].items()});addresses.update({n:v['originalVA'] for n,v in row['existing_code_views'].items()})
    result={}
    for mode in('c','cpp'):
        elf=r.elf(row['modes'][mode]['integrated_object']);snapshot=r.control_snapshot(elf,alloc,addresses,r.retained['objects'][mode]);rows=snapshot['rows'];predicate(rows)
        graph=contract['local_consumer']['CFG'];nodes={i['PC']:i for i in graph};need(len(nodes)==17,'Finite17-instruction-local-consumer')
        for pc,i in nodes.items():
            raw=rows[pc];need(raw.hex()==i['raw_hex'] and len(raw)==i['bytes'],'Current-actual-consumer-bytes-and-instruction-boundaries')
            d=direct(pc,len(raw),int.from_bytes(raw,'little'));j=indirect(pc,len(raw),int.from_bytes(raw,'little'))
            expected=[] if j else [d[1],pc+len(raw)] if d and d[0] in(16,44) else [d[1]] if d else [pc+len(raw)]
            need(set(expected)==set(i['successors']),'Every-original-local-CFG-successor')
        pending=[0xf9ec];seen=set()
        while pending:
            pc=pending.pop()
            if pc in seen or pc not in nodes:continue
            seen.add(pc);pending+=nodes[pc]['successors']
        need(seen==set(nodes),'All-local-nodes-reachable')
        pred={p:{q for q,i in nodes.items() if p in i['successors']} for p in nodes};dom={p:({p} if p==0xf9ec else set(nodes)) for p in nodes}
        changed=True
        while changed:
            changed=False
            for p in nodes:
                if p==0xf9ec:continue
                now={p}|set.intersection(*(dom[q] for q in pred[p]));changed|=now!=dom[p];dom[p]=now
        need({0xf9f2,0xf9f6,0xf9f8,0xf9fa,0xf9fe,0xfa02}<=dom[0xfa04],'Load-mask-zero-guard-base-ADD-dominate-read')
        domain=sorted({b&7 for b in range(256) if b&7});need(domain==[1,2,3,4,5,6,7],'All256-source-values-give-only-read-offsets1-through7')
        refs=[x for x in elf.relocations if r.normalize(elf,x,alloc,addresses)&0xffffffff==0x1ab58]
        need(len(refs)==1 and refs[0]['type']==23 and alloc[refs[0]['section']]['originalVA']+refs[0]['offset']==0xf9fa and refs[0]['symbol']['name']=='__tsl9v4160_address_1ab58' and refs[0]['addend']==0,'All6302-numeric-base-references-exactly-one-canonical-HI')
        lows=[x for x in elf.relocations if x['section']==refs[0]['section'] and alloc[x['section']]['originalVA']+x['offset']==0xf9fe];need(len(lows)==1 and lows[0]['type']==24 and r.normalize(elf,lows[0],alloc,addresses)==0xf9fa,'Own-LOW-real-anchor-at-F9FA')
        incoming=[e for e in snapshot['direct_edges'] if 0xf9ec<=e['target']<0xfa24 and not 0xf9ec<=e['sourcePC']<0xfa24];need([(e['sourcePC'],e['target']) for e in incoming]==[(0xd022,0xf9ec)],'Only-current-known-external-direct-entry-is-D022-normal-entry')
        fall=[]
        for pc,raw in rows.items():
            if pc not in nodes and pc+len(raw) in nodes and direct(pc,len(raw),int.from_bytes(raw,'little')) is None and indirect(pc,len(raw),int.from_bytes(raw,'little')) is None:fall.append(pc)
        need(not fall,'No-current-known-external-linear-fallthrough')
        relative_targets=[e['target_originalVA']+e['target_addend'] for e in r.expressions];need(len(relative_targets)==534 and not any(0xf9ec<=t<0xfa24 for t in relative_targets),'All534-native-relative-targets-avoid-consumer-interior')
        sp=contract['current_known_ingress']['self_PC_proof'];need(sha(r.read(sp['path']))==sp['sha256']=='652d268afb4de1acb5e9e6a43f60602755087eceebddf36f77471d0e7a7947c9','Retained-self-PC-domain-proof')
        edges=r.json(sp['path'])['computed_CFG_edges'];need(len(edges)==32 and not any(0xf9ec<=e['target']<0xfa24 for e in edges),'All32-admitted-self-PC-edges-avoid-consumer')
        for pc,raw in [(0x13d48,'4111'),(0x13d4a,'06c6'),(0x135e6,'4167'),(0x135e8,'9796ff1f'),(0xd026,'2244'),(0xd028,'b240'),(0xd02a,'4101'),(0x13c4e,'4167'),(0x13c50,'9796ff1f')]:need(rows[pc].hex()==raw,'Actual-live-pointer-sink-prefix')
        for pc,target in [(0xfa1e,0x13d48),(0x13d4c,0x135e6),(0xd022,0xf9ec),(0xd02c,0x13c4e)]:need(direct(pc,len(rows[pc]),int.from_bytes(rows[pc],'little'))[1]==target,'Actual-known-live-pointer-control-path')
        negatives=[]
        for test in contract['negative_raw_or_known_ingress_fixtures']:
            if 'replacement_hex' in test:
                mutation=dict(rows);mutation[test['PC']]=bytes.fromhex(test['replacement_hex']);reason=None
                try:predicate(mutation)
                except ValueError as e:reason=str(e)
                need(reason is not None,'Raw-negative-independently-rejected')
            elif test['case']=='known_external_guard_bypass':need(0xf9f8<=test['target']<=0xfa04,'Known-negative-enters-after-normalization-or-at-guard');reason='Known external target bypasses complete normal-entry dominator chain'
            else:need(test['proposed_offset'] not in ({test['source_byte']&7} if test['source_byte']&7 else set()),'Proposed0-or8-impossible-under-raw-mask-and-guard');reason='Effective offset excluded by raw mask and zero guard'
            negatives.append(dict(case=test['case'],independently_rejected=True,reason=reason))
        result[mode]=dict(object_sha256=sha(elf.raw),actual_RELA=len(elf.relocations),canonical_HI_references=len(refs),own_LOW_references=len(lows),local_instructions=len(nodes),source_byte_values_checked=256,read_offsets=domain,read_width=1,normalizer_guard_dominators=sorted(dom[0xfa04]),known_external_direct_entries=[dict(sourcePC=e['sourcePC'],target=e['target']) for e in incoming],known_linear_bypasses=0,relative_targets_checked=534,self_PC_edges_checked=32,raw_negative_results=negatives,pointer_sinks='Actual a4 replacement and a3 AUIPC overwrite prefixes along both represented exits; arbitrary callers/aliases/IRQ unknown')
    need(result['c']==result['cpp'],'C-CPP-consumer-proof-actual-equality')
    return dict(schema='ID2966-data-anchor-independent-consumer-precheck-v1',consumer_precheck_passed=True,integration_passed=None,sealed=False,contract_sha256=seal['contract_sha256'],baseline_receipt=str(workspace/prep.BASELINE),baseline_receipt_sha256=prep.BASELINE_SHA,modes=result,limits=contract['limits'],source_and_helper_inputs=sorted(r.inputs.values(),key=lambda x:x['path']),producer_executed=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,target_ready=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=prep.WORKSPACE);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write-precheck',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();need(a.workspace.is_absolute() and a.workspace.is_dir(),'Existing-workspace')
    if a.write_precheck:need(not(HERE/'final-audit.json').exists(),'Refuse-writing-sealed-scope')
    report=run(a.workspace.resolve());data=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode();path=HERE/'consumer-precheck.json'
    if a.write_precheck:path.write_bytes(data)
    else:need(path.read_bytes()==data,'Readonly-byte-exact-consumer-precheck')
    print(json.dumps(dict(consumer_precheck_passed=True,integration_passed=None,sealed=False,readonly_byte_exact=bool(a.check),precheck_sha256=sha(data),contract_sha256=report['contract_sha256'],modes=report['modes']),sort_keys=True))


if __name__=='__main__':
    try:main()
    except Exception as e:print(json.dumps(dict(consumer_precheck_passed=False,integration_passed=None,error_class=type(e).__name__,code=str(e))));raise SystemExit(1)
