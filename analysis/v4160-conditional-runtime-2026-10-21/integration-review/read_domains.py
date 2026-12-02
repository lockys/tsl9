"""Independent finite static read-domain/current-ingress analysis; no CPU stepper."""
import argparse, importlib.util, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('data_domain_baseline',HERE/'inspect.py');base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
need,sha=base.need,base.sha


def analyze(workspace):
    p=base.Preparation(workspace);baseline=p.run();snap=p.snapshot;e=p.current_objects['c'];alloc=p.current_allocations
    path=workspace/'apk-analysis/tsl9-v4160-post-table-code-2026-10-20/native/cfg-proof.json';need(sha(p.read(path))=='0ca58cd57b4a8b44dfd04ca9a157d1d2974fbb30136533dda93ee5140bd7e1eb','Retained-original-CFG-provenance');proof=p.json(path);original={r['va']:r for r in proof['instructions']}
    protected={pc for pc in snap['rows']if 0xcafa<=pc<=0xcb32 or 0xcc3e<=pc<=0xcc52}
    critical=[]
    for pc in sorted(protected):
        row=original[pc];need(snap['rows'][pc].hex()==row['raw_hex'],'Every-protected-original-instruction-current-exact');critical.append(dict(PC=pc,raw_hex=row['raw_hex'],retained_disassembly=row['disassembly']))
    exact={0xcafa:'83474400',0xcafe:'93861700',0xcb02:'bd8a',0xcb0c:'13f7070c',0xcb10:'13f60703',0xcb14:'63150712',0xcb18:'11c2',0xcb1a:'2947',0xcb1c:'83475400',0xcb20:'bd8b',0xcb22:'3e97',0xcb24:'1207',0xcb26:'97d70000',0xcb2a:'9387273b',0xcb2e:'ba97',0xcb30:'b697',0xcb32:'83c70700',0xcc3e:'0147',0xcc40:'11c2',0xcc42:'0d47',0xcc44:'9983',0xcc46:'ba97',0xcc48:'9207',0xcc4a:'17d70000',0xcc4e:'1307e73c',0xcc52:'f1bd'}
    need(set(exact)<=protected and all(snap['rows'][pc].hex()==raw for pc,raw in exact.items()),'All-index-guard-scale-base-shared-tail-critical-raw-fields')
    # Pure finite arithmetic over independently sampled byte fields, not target execution.
    offsets1=set();offsets2=set()
    for b4 in range(256):
        high2=b4>>6;mid2=bool(b4&48);column=(b4+1)&15
        for low_nibble_byte5 in range(16):
            if high2==0:offsets1.add(16*(low_nibble_byte5+(10 if mid2 else 0))+column)
            else:offsets2.add(16*(high2+(3 if mid2 else 0))+column)
    need(offsets1==set(range(416))and offsets2==set(range(16,112)),'Exact-first416-and-second96-byte-conditional-read-domains')
    # CFG topology covers all local continuations through the shared read, stopping there.
    seen=set();pending=[0xcafa];cfg=[]
    while pending:
        pc=pending.pop()
        if pc in seen:continue
        need(pc in protected,'No-unaccounted-guard-path-leaves-protected-region');seen.add(pc);raw=snap['rows'][pc];d=base.helper.direct(pc,len(raw),int.from_bytes(raw,'little'));need(base.helper.indirect(pc,len(raw),int.from_bytes(raw,'little'))is None,'No-call-or-indirect-inside-normalizer')
        if pc==0xcb32:targets=[]
        elif d:targets=[d[1],pc+len(raw)]if d[0]in(16,44)else[d[1]]
        else:targets=[pc+len(raw)]
        need(set(targets)==set(original[pc]['successors'])if pc!=0xcb32 else True,'All-original-local-successors-accounted');cfg.append(dict(sourcePC=pc,targets=targets));pending+=targets
    need(seen==protected,'Entire-protected-topology-reachable-no-first-RET-span-guess')
    external_direct=[x for x in snap['direct_edges']if x['target']in protected and x['sourcePC']not in protected];need(not external_direct,'No-current598-known-external-direct-guard-bypass')
    fall=[]
    for pc,raw in snap['rows'].items():
        if pc in protected or pc+len(raw)not in protected:continue
        word=int.from_bytes(raw,'little');d=base.helper.direct(pc,len(raw),word);j=base.helper.indirect(pc,len(raw),word)
        returns_to_next=d and((len(raw)==4 and word&127==0x6f and(word>>7)&31!=0)or(len(raw)==2 and word&0xe003==0x2001))
        if(d is None and j is None)or(d and d[0]in(16,44))or returns_to_next or(j and j['kind']=='indirect-call'):fall.append(dict(sourcePC=pc,target=pc+len(raw),raw_hex=raw.hex()))
    need(fall==[dict(sourcePC=0xcaf6,target=0xcafa,raw_hex='e38a07ea')],'Only-known-external-sequential-entry-is-normal-start-after-CAF6-branch')
    materialized=[]
    for r in e.relocations:
        value=p.normalize(e,r,alloc,p.addresses)
        if value not in protected or r['type']in(16,17,44,45):continue
        materialized.append(dict(section=r['section'],offset=r['offset'],type=r['type'],target=value))
        hi_section=e.sections[r['symbol']['index']]if r['symbol']['index']not in(0,base.helper.SHN_ABS)else None
        need(r['type']==24 and hi_section is not None and r['section']==hi_section['name'] and r['offset']==r['symbol']['value']+4 and value in(0xcb26,0xcc4a),'Interior-reference-is-own-LOW-anchor-not-materialized-control-pointer')
    need(len(materialized)==2,'Exactly-two-own-LOW-anchors-inside-protected-region')
    rel=[x for x in p.expressions if x['target_originalVA']+x['target_addend']in protected];need(not rel,'All534-relative-case-targets-avoid-guard-interior')
    selfpath=workspace/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json';selfproof=p.json(selfpath);selfedges=selfproof['current_known_ingress']['self_PC_computed_edges'];need(len(selfedges)==32 and not any(x['target']in protected for x in selfedges),'All32-known-self-PC-targets-avoid-guard-interior')
    first,last=0x19ed8,0x1a088;overlaps=[];symbols=[]
    for name,a in alloc.items():
        if a['kind']=='RAM':continue
        low=max(first,a['originalVA']);high=min(last,a['originalVA']+a['bytes'])
        if low<high:
            sec=e.bysection[name];overlaps.append(dict(section=name,originalVA=a['originalVA'],bytes=a['bytes'],overlap_start=low,overlap_end_exclusive=high,overlap_bytes=high-low,flags=sec['flags'],section_type=sec['type'],sha256=sha(sec['data'])))
            symbols.extend(dict(name=s['name'],elf_type=s['type'],size=s['size'],bind=s['binding'],visibility=s['other'],section_value=s['value'],section=name)for s in e.symbols if s['index']==sec['index'])
    need(not overlaps and not symbols,'All-old598-storage-and-RO-overlap-with432-read-union-is-empty')
    canonical=[]
    for address in(0x19ed8,0x1a018):
        name=f'__tsl9v4160_address_{address:x}';s=e.symbol(name);need((s['index'],s['type'],s['size'],s['binding'],s['other'])==(0,0,0,1,0),'Actual-unresolved-canonical-identity-is-NOTYPE0-default-visible')
        canonical.append(dict(name=name,originalVA=address,elf_type=0,size=0,bind=1,visibility=0,proposed_section_offset=address-first))
    need(0x1a018-first==320 and first+416==0x1a078 and 0x1a018+16==0x1a028 and 0x1a018+112==last,'Exact-domain-union-and-interior-address-view-offset')
    raw3={pc:snap['rows'][pc].hex()for pc in(0xcef6,0xcf06,0xcf0a,0xcf20,0xcf3e,0xcf40,0xcf44,0xcf5a,0xcf66,0xcf6c,0xcf7a,0xcf7c,0xcf80)}
    offsets3={16*row+col for row in range(256)for col in range(16)};need(offsets3==set(range(4096))and raw3[0xcf3e]=='1207'and raw3[0xcf7c]=='93767700','Third-domain-AND7-modifies-a3-not-unmasked-row-a4')
    return dict(schema='ID2966-independent-current598-data-read-contract-v1',analysis_passed=True,integration_passed=None,sealed=False,baseline_receipt_sha256=base.RECEIPT_SHA,baseline_actual_object_sha256=baseline['modes']['c']['object_sha256'],source_CFG=dict(path=str(path),sha256=sha(p.read(path))),critical_fields=critical,local_CFG=sorted(cfg,key=lambda x:x['sourcePC']),read_domains=[dict(address=0x19ed8,read_width=1,read_offsets=list(range(416)),bytes=416,condition='normal CAFA entry; byte4 high2=0'),dict(address=0x1a018,read_width=1,read_offsets=list(range(16,112)),bytes=96,condition='normal CAFA entry; byte4 high2 in1..3 via CC3E; base/prescaled-row register roles exchange and rejoin CB2E')],observed_union=dict(originalVA=first,end_exclusive=last,bytes=432,old_allocated_overlaps=overlaps,old_symbol_views_in_overlaps=symbols,old_RO_overlap_bytes=0,existing_carrier_reuse=[],new_physical_difference=[dict(originalVA=first,end_exclusive=last,bytes=432)],proposed_canonical_NOTYPE_views=canonical,original_C_same_object_proved=False,new_data_anchor_model_required=False),current_ingress=dict(captured_code_sections=sum(x['kind']=='code'for x in alloc.values()),captured_instructions=len(snap['rows']),actual_RELA=len(e.relocations),external_direct_entries=external_direct,external_sequential_entries=fall,own_LOW_anchors=materialized,relative_expressions_checked=len(p.expressions),self_PC_edges_checked=len(selfedges),known_guard_bypass=[]),unclosable_carrier_domain=dict(address=0x1a078,read_width=1,conservative_read_offsets=[0,4095],dense_bytes=4096,available_source_bytes=2952,missing_source_bytes=1144,critical_raw_fields=raw3,reason='CF06/CF0A reload unsigned a4; CF7C masks into a3 only; CF3E shifts original a4. REM3/writeback occurs on another path before fresh reload and cannot bound it without a separate invariant.'),remaining_conditions=['New native data object and two original NOTYPE0 views need actual ELF/source/semanticCounter/provenance proof before integration admission.','Normal-entry static domain is not original C object extent, arbitrary indirect-entry closure, RAM/IRQ alias invariant or physical memory acceptance.','Unrecognized raw data pointers, opaque resident code, runtime mutation and arbitrary dynamic callers remain unknown.'],inputs=sorted(p.inputs.values(),key=lambda x:x['path']),new_provider=False,target_ready=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,ota_verified=False)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workspace',type=Path,default=base.W);g=parser.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');args=parser.parse_args();need(args.workspace.is_absolute()and args.workspace.is_dir(),'Existing-explicit-workspace')
    if args.write:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-scope-write')
    report=analyze(args.workspace.resolve());raw=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode();path=HERE/'read-domain-audit.json'
    if args.write:path.write_bytes(raw)
    else:need(path.read_bytes()==raw,'Readonly-byte-exact-read-domain-audit')
    print(json.dumps(dict(analysis_passed=True,integration_passed=None,readonly_byte_exact=bool(args.check),report_sha256=sha(raw),union_bytes=report['observed_union']['bytes'],old_overlap_bytes=report['observed_union']['old_RO_overlap_bytes'],known_guard_bypass=report['current_ingress']['known_guard_bypass'])))

if __name__=='__main__':
    try:main()
    except Exception as error:print(json.dumps(dict(analysis_passed=False,integration_passed=None,error_class=type(error).__name__,code=str(error))));raise SystemExit(1)
