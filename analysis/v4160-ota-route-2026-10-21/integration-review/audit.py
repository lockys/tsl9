"""Read-only actual ELF/CFG review. Static decoding only; no target execution."""
import argparse, ast, hashlib, importlib.util, json, re, sys
from collections import Counter
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
SCOPE=HERE.parent
PROJECT=W/'experiments/tsl9-v4160-startup'
def sha(x):return hashlib.sha256(x).hexdigest()
def need(x,message):
    if not x:raise ValueError(message)
def load(p):return json.loads(Path(p).read_bytes())
def module(name,p):
    s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def run():
    pins=load(HERE/'pins.json')
    for p,h in pins['helpers'].items():need(sha((W/p).read_bytes())==h,'Pinned-transitive-independent-helper:'+p)
    oldfolder=W/pins['old_review_folder']
    prior=module('ota_independent_previous_audit',oldfolder/'audit_current.py')
    helper=prior.helper
    class Audit(prior.Audit):
        def module_gate(self,e,plan):
            names={x['name'] for x in plan['sections']}
            actual={s['name'] for s in e.sections if s['flags']&2 and s['size']}
            combined=actual==set(alloc)
            need(combined or actual==names,'Exact-new-or-combined-storage-no-hole-padding')
            if combined:
                self.preserve_prior(before,e)
                for v in plan['existing_code_views']:
                    s=e.symbol(v['name']);sec=e.bysection[v['section']]
                    need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other'])==(sec['index'],v['offset'],0,0,1,0),'Actual-existing-view-NOTYPE0-exact-old-section-offset-default')
            else:
                need(e.und()==set(plan['expected_undefined_symbols']),'Exact-native-UND-no-fake-provider')
            defs={x['name']:x for x in plan['defined_symbols']}
            for n,a in defs.items():
                s=e.symbol(n);sec=e.bysection[a['section']]
                need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other'])==(sec['index'],a['originalVA']-newalloc[a['section']]['originalVA'],0,0,1,0),'Private-real-section-NOTYPE0-default-only')
            actualglobals={s['name'] for s in e.symbols if s['name'] and s['binding'] and s['index']!=0}
            allowed=set(defs)
            if combined:allowed|={s['name'] for s in before.symbols if s['name'] and s['binding'] and s['index']!=0}|{v['name'] for v in plan['existing_code_views']}
            need(actualglobals==allowed,'No-extra-global-canonical-ABS-or-dummy-provider')
            for n in plan['all_original_baseline_UND_required_to_remain_UND']:
                if combined:
                    s=e.symbol(n);need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other'])==(0,0,0,0,1,0),'All-original31-UND-identity-retained')
            for n,a in newalloc.items():
                s=e.bysection[n];raw=self.raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
                need((s['type'],s['flags'],s['size'],s['data'])==(1,6,a['bytes'],raw),'Every-new-storage-original-bits-exact')
            semantic=self.canonical(e,alloc,addresses)
            expected=delta+(self.canonical(before,alloc,addresses) if combined else Counter())
            need(semantic==expected,'Exact-semantic-RELA-Counter-with-multiplicity')
    a=Audit(W)
    basepath=Path(pins['baseline_receipt']);need(sha(a.read(basepath))==pins['baseline_receipt_sha256'],'Actual614-baseline-receipt')
    baseline=a.json(basepath);oldalloc=baseline['allocations']
    need(len(oldalloc)==614,'Old614-allocation-records')
    oldreview=a.json(oldfolder/'review.json');oldseal=a.json(oldfolder/'final-audit.json')
    need(oldseal['passed'] and oldseal['sealed'] and sha(a.read(oldfolder/'review.json'))==oldseal['review_sha256'],'Old-independent-review-seal')
    for x in oldseal['members']:need(sha(a.read(oldfolder/x['path']))==x['sha256'],'Old-seal-every-member')
    nativefolder=SCOPE/pins.get('native_folder','native');nativepath=nativefolder/pins.get('native_receipt','build/643ff0bf65a544d8bd7fbfdabdb58794/verification.json')
    need(sha(a.read(nativepath))==pins.get('native_receipt_sha256','e57d883f7d951946b5efea7f2fe39fd56c97cfd66eb4fbedcb410d0c75752d4f'),'Final-native-receipt')
    nr=a.json(nativepath)
    for p,h in nr['source_files'].items():need(sha(a.read(nativefolder/p))==h,'Every-final-native-source-pin')
    plan=a.json(nativefolder/'plan.json');cfg=a.json(nativefolder/'cfg-proof.json')
    need(sha(a.read(nativefolder/'cfg-proof.json'))==plan['CFG_review_sha256'],'Plan-binds-actual-CFG')
    for x in cfg['evidence_pins']:need(sha(a.read(x['path']))==x['sha256'],'Every-CFG-provenance-pin')
    need((plan['code_bytes'],plan['RO_bytes'],len(plan['sections']),len(plan['defined_symbols']),len(plan['relocations']))==(900,0,6,7,70),'Exact-new-scope')
    need(all(plan[k] is False for k in ('source_C_ABI_proved','full_original_function_extent_proved','network','target_executed','emulation','hardware','target_ready','ota_verified','native_BIN')) and plan['canonical_provider_count']==0,'No-unsupported-canonical-ABI-readiness-claim')
    need(not plan['relative32_expressions'] and not plan['fixed_layout_fallthrough_contracts'] and not plan['new_RAM_views'],'No-new-RO-relative-RAM-or-fallthrough-domain')
    newalloc={x['name']:dict(x,flags=6) for x in plan['sections']};alloc=dict(oldalloc,**newalloc)
    rootspec=a.json(PROJECT/'evidence/ota-handler-integration.json');oldspec=a.json(PROJECT/'evidence/conditional-runtime-integration.json')
    need(rootspec['modules'][:-1]==oldspec['modules'],'Every-prior-module-spec-identical')
    last=rootspec['modules'][-1]
    for k,rel in [('source_sha256',last['source']),('header_sha256',last['header']),('plan_sha256',last['plan']),('cfg_sha256',last['cfg_evidence'])]:need(sha(a.read(PROJECT/rel))==last[k],'Actual-ROOT-module-file-pin')
    need(a.read(PROJECT/last['plan'])==a.read(nativefolder/'plan.json') and a.read(PROJECT/last['cfg_evidence'])==a.read(nativefolder/'cfg-proof.json'),'Actual-root-copy-identical-to-final-native-plan-CFG')
    a.spec=rootspec;a.plan=plan;a.expressions=[];contracts=[]
    expression_spec=a.json(PROJECT/'evidence/callback-bodies-integration.json')
    a.spec=dict(rootspec,modules=expression_spec['modules']+rootspec['modules'])
    for m in expression_spec['modules']:
        p=a.json(PROJECT/m['plan']);a.expressions+=p.get('relative32_expressions',[]);contracts+=p.get('fixed_layout_fallthrough_contracts',[])
    need(len(a.expressions)==534 and len(contracts)==6,'All-old534-expressions-and-six-adjacency-contracts')
    addresses=dict(rootspec['expected_undefined_symbols'])
    for k in ('new_providers','existing_code_views','existing_data_anchors'):
        addresses.update({n:x['originalVA'] for n,x in baseline[k].items()})
    addresses.update({x['name']:x['originalVA'] for x in plan['defined_symbols']+plan['existing_code_views']})
    delta=Counter((x['section'],x['offset'],x['type_number'],x['target_originalVA']+x['addend']) for x in plan['relocations'])
    # Reuse only the raw CFG method, removing the previous stage's literal-specific
    # assertions and assumptions about zero incoming edges; all decoding stays intact.
    tree=ast.parse((oldfolder/'audit_current.py').read_text());method=next(x for x in ast.walk(tree) if isinstance(x,ast.FunctionDef) and x.name=='runtime')
    keep=[]
    for node in method.body:
        if node.lineno>=172:break
        if node.lineno==163:
            node=ast.parse("need(len(gp)==10,'Exact10-new-GP-sites')").body[0]
        if node.lineno==169:continue
        keep.append(node)
    keep.append(ast.parse("return dict(passed=True,new_code_bytes=sum(map(len,rows.values())),instruction_starts=len(rows),conditional_graphs=len(cfg['graphs']),direct_controls=direct,normal_PCREL_pairs=pairs,indirect_transfers=indirect,old_stops=oldstops,GP_relative_sites=gp,external_direct_entries=external_direct,external_linear_entries=linear)").body[0])
    method.body=keep;method.name='new_runtime';method.decorator_list=[]
    ns=dict(helper=helper,need=need,deque=prior.deque);exec(compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),str(HERE/'audit.py')+':pinned-static-CFG','exec'),ns)
    Audit.new_runtime=ns['new_runtime']
    native_results={}
    for mode in ('c','cpp'):
        before=a.elf(baseline['modes'][mode]['integrated_object']);need(sha(before.raw)==baseline['modes'][mode]['integrated_sha256']==oldreview['modes'][mode]['object_sha256'],'Actual-old-object-reviewed-hash')
        meta=nr['modes'][mode];obj=a.elf(meta['object']);combined=a.elf(meta['combined_actual_object']);a.module_gate(obj,plan);a.module_gate(combined,plan)
        need(sha(obj.raw)==meta['object_sha256'] and sha(combined.raw)==meta['combined_actual_object_sha256'],'Native-actual-object-hashes')
        negatives=[]
        for fixture in meta['negative_fixture_records']:
            bad=a.elf(fixture['path']);need(sha(bad.raw)==fixture['sha256'],'Actual-negative-file-pin')
            try:a.module_gate(bad,plan)
            except ValueError as error:reason=str(error)
            else:raise ValueError('Independent-gate-accepted-negative:'+fixture['case'])
            negatives.append(dict(case=fixture['case'],sha256=sha(bad.raw),independent_rejection=reason))
        need(len(negatives)==18,'All18-actual-native-negatives-per-language')
        native_results[mode]=dict(object_sha256=sha(obj.raw),combined_object_sha256=sha(combined.raw),negative_count=len(negatives),negative_fixtures=negatives)
    need(native_results['c']['object_sha256']==native_results['cpp']['object_sha256'],'Native-C-C++-actual-object-equality')
    need('receipt' in pins,'Waiting-for-actual-ROOT-receipt-no-integration-PASS')
    path=Path(pins['receipt']);need(sha(a.read(path))==pins['receipt_sha256'],'Final-ROOT-receipt-pin');r=a.json(path)
    oldkeys=set(baseline['source_files']);newkeys=set(r['source_files'])
    need(len(oldkeys)==26 and len(newkeys)==30 and oldkeys-newkeys=={'evidence\\conditional-runtime-integration.json'} and len(newkeys-oldkeys)==5 and all(r['source_files'][n]==baseline['source_files'][n] for n in oldkeys&newkeys),'Source-manifest-replaces-stage-spec-and-adds-only-four-module-inputs')
    for name,h in baseline['source_files'].items():need(sha(a.read(PROJECT/name))==h,'Every-old26-actual-file-remains-byte-identical-including-retained-prior-spec')
    for name,h in r['source_files'].items():need(sha(a.read(PROJECT/name))==h,'Each-current-actual-source-file-hash')
    need(len(r['allocations'])==620 and all(r['allocations'][n]==v for n,v in oldalloc.items()) and set(r['allocations'])-set(oldalloc)==set(newalloc),'Exactly-old614-plus-new6-allocations')
    alloc=r['allocations']
    need(all(r['new_providers'][n]==v for n,v in baseline['new_providers'].items()),'All-old-provider-metadata-retained')
    need(set(r['new_providers'])-set(baseline['new_providers'])=={x['name'] for x in plan['defined_symbols']},'Only-seven-new-private-providers')
    need(r['existing_data_anchors']==baseline['existing_data_anchors'],'Old-typed-data-anchor-model-identical')
    need(all(r['existing_code_views'][n]==v for n,v in baseline['existing_code_views'].items()) and set(r['existing_code_views'])-set(baseline['existing_code_views'])=={'__tsl9v4160_existing_code_13b4c'},'Old-two-plus-only-new13B4C-code-view')
    analysis=prior.previous.guard.domains.analyze(W)
    for x in analysis['inputs']:
        need(x['path'] not in a.inputs or a.inputs[x['path']]==x,'Transitive-read-domain-input-pin-consistent')
        a.inputs[x['path']]=x
    view_adapter={n:dict(v) for n,v in r['existing_code_views'].items()}
    v=view_adapter['__tsl9v4160_existing_code_13b4c'];need(v['type']==v['elf_type']==0 and v['section_bytes']==90 and v['boundary_root_originalVA']==0x13e98,'New-view-current-schema-type-and-boundary-owner')
    # The inherited reader spells this field differently; preserve the original
    # receipt and map only the field name in the independent adapter.
    v['existing_section_sha256']=v['section_sha256']
    modes={};certificates={}
    for mode in ('c','cpp'):
        meta=r['modes'][mode];before=a.elf(baseline['modes'][mode]['integrated_object']);e=a.elf(meta['integrated_object']);w=a.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
        need(sha(e.raw)==meta['integrated_sha256'] and sha(w.raw)==meta['numeric_witness_sha256'],'Actual-current-object-witness-hashes')
        preserved=a.preserve_prior(before,e)
        for name in oldalloc:need(e.bysection[name]['align']==before.bysection[name]['align'],'Every-old-section-alignment-also-retained')
        def locals_of(obj):return Counter((obj.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['binding'],s['other']) for s in obj.symbols if not s['binding'] and s['index']not in(0,helper.SHN_ABS)and obj.sections[s['index']]['flags']&2)
        nativeobj=a.elf(nr['modes'][mode]['object']);section_locals=Counter((n,'',0,0,3,0,0) for n in newalloc)
        need(locals_of(e)==locals_of(before)+locals_of(nativeobj)+section_locals,'Exact-full-local-Counter-old4049-plus44-native-and-six-ld-r-SECTION-records')
        intervals=a.allocations(e,alloc);a.allocations(w,alloc,True);a.providers(e,r['new_providers'],alloc);a.providers(w,r['new_providers'],alloc,True);a.relative(e,alloc,addresses);a.anchor(e);a.anchor(w,True);views=a.code_views(e,view_adapter,alloc,before);a.code_views(w,view_adapter,alloc,before,True);a.ram(e,meta['RAM_views'],alloc);a.fixed_layout(e,w,alloc,contracts)
        need(meta['RAM_views']==baseline['modes'][mode]['RAM_views'],'No-new-RAM-view')
        old=a.canonical(before,alloc,addresses);now=a.canonical(e,alloc,addresses);need(sum(old.values())==7238 and now==old+delta and sum(now.values())==7308,'Every-old7238-semantic-RELA-and-only70-new')
        need(e.und()==before.und()==set(rootspec['expected_undefined_symbols']) and len(e.und())==31,'All31-real-UND-retained')
        for name in before.und():
            s=e.symbol(name);need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other'])==(0,0,0,0,1,0),'Every-UND-raw-metadata-retained')
        a.module_gate(e,plan)
        snapshot=a.control_snapshot(e,alloc,addresses,before);runtime=a.new_runtime(e,w,alloc,addresses,snapshot,plan,cfg,oldalloc);local,anchor=a.ingress(e,w,alloc,addresses,snapshot,analysis)
        certificate10630=dict(anchor,guard_region=anchor['old_guard_regions']['10630'])
        runtime.update(allocation_sections=len(alloc),integrated_object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),source_proof_sha256=sha(a.read(nativefolder/'cfg-proof.json')),original_canonical_UND_retained=True,original_ROM_entry_or_ABI_proved=False,known_guard_bypass=[])
        certificates[mode]=dict(current_anchor_ingress=anchor,local_read_domains=local,read_domain_10630=certificate10630,conditional_ota_handler=runtime)
        log=a.read(path.parent/mode/'strict-final-link.log');need(not(path.parent/mode/'strict-incomplete.elf').exists() and {x.decode() for x in re.findall(rb'undefined symbol: (\w+)',log)}==e.und(),'Strict31-UND-fatal-no-output-ELF')
        def syms(binding):return Counter((e.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['binding'],s['other']) for s in e.symbols if bool(s['binding'])==binding and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2)
        ind=Counter(x['kind'] for x in snapshot['indirect_transfers']);roles=Counter()
        for name in e.und():
            types={x['type'] for x in e.relocations if x['symbol']['name']==name};need(types,'Every-UND-used');d=bool(types&{16,17,44,45});roles['ROM' if name=='__tsl9v4160_rom_entry' else 'mixed' if d and 23 in types else 'direct_only' if d else 'materialized_only']+=1
        need(roles==Counter(ROM=1,materialized_only=30),'Same31-UND-roles-not-address-prefix-guess')
        modes[mode]=dict(object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),old_preservation=preserved,allocated_globals=sum(syms(True).values()),allocated_full_locals=sum(syms(False).values()),semantic_RELA=sum(now.values()),indirect_counts=dict(ind),undefined_roles=dict(roles),code_views=views,strict_no_ELF=True,instruction_starts=len(snapshot['rows']))
    need(modes['c']==modes['cpp'] and certificates['c']==certificates['cpp'],'C-C++-all-actual-bytes-metadata-and-three-current-certificates-equal')
    c=modes['c'];ind=c['indirect_counts']
    counts=dict(allocation_sections=620,code_bytes=sum(x['bytes'] for x in alloc.values() if x['kind']=='code'),RO_bytes=sum(x['bytes'] for x in alloc.values() if x['kind']=='RO'),old_semantic_relocations=7238,new_semantic_relocations=70,semantic_relocations=7308,new_code_bytes=900,new_RO_bytes=0,new_private_NOTYPE_symbols=7,new_FUNC_symbols=0,existing_code_views=3,existing_data_anchors=1,RAM_views=27,RAM_NOBITS_bytes=35160,relative32_expressions=534,known_local_computed_dispatch_sites=16,indirect_call_sites=ind['indirect-call'],indirect_tail_sites=ind['non-return-indirect-jump'],return_sites=ind['return-via-ra'],undefined_symbols=31,undefined_roles=c['undefined_roles'],allocated_globals=c['allocated_globals'],allocated_full_locals=c['allocated_full_locals'],actual_negative_cases=36)
    locals_actual=[s for s in e.symbols if not s['binding'] and s['index']not in(0,helper.SHN_ABS) and e.sections[s['index']]['flags']&2]
    counts.update(file_backed_sections=619,allocated_global_symbols=c['allocated_globals'],allocated_local_symbols=c['allocated_full_locals'],allocated_named_local_symbols=sum(bool(s['name']) for s in locals_actual),allocated_unnamed_SECTION_symbols=sum(not s['name']and s['type']==3 for s in locals_actual),module_providers=len(r['new_providers']),new_module_providers=7,opaque_canonical_contracts_closed=0,data_anchor_storage_bytes=0,native_actual_negative_cases=36)
    docs={n:sha(a.read(W/n)) for n in pins.get('documents',[])}
    delivery={n:sha(a.read(W/n)) for n in pins.get('delivery_helpers',{})};need(delivery==pins.get('delivery_helpers',{}),'Frozen-delivery-helper-bytes')
    return dict(schema='ID2966-independent-OTA-route-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=pins['receipt_sha256'],baseline_receipt=str(basepath),baseline_receipt_sha256=pins['baseline_receipt_sha256'],counts=counts,modes=modes,**certificates['c'],standalone_native_review=dict(receipt=str(nativepath),receipt_sha256=sha(a.read(nativepath)),modes=native_results),reviewed_document_hashes=docs,reviewed_delivery_helper_hashes=delivery,inputs=sorted(a.inputs.values(),key=lambda x:x['path']),helper_pins=pins['helpers'],limits=['Conditional original execution storage only; canonical ROM/C/callback/IRQ ABI remains open.','Only current-known control/materialized/finite edges; arbitrary dynamic ingress, aliases, mutation and interrupt ordering remain unknown.','13B4C is a zero-size existing-code view; its original90B storage is not emitted again.','Numeric witnesses and host checks are not a BIN or physical OTA acceptance.'],target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)
def main():
    p=argparse.ArgumentParser();p.add_argument('--write-review',action='store_true');p.add_argument('--check',action='store_true');args=p.parse_args();need(args.write_review!=args.check,'Choose-write-or-readonly-check')
    if args.write_review:need(not(HERE/'final-audit.json').exists(),'Sealed-review-no-writes')
    r=run();raw=(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    if args.write_review:(HERE/'review.json').write_bytes(raw)
    else:
        need((HERE/'review.json').read_bytes()==raw,'Readonly-byte-exact-review')
        if (HERE/'final-audit.json').exists():
            seal=load(HERE/'final-audit.json');need(seal['passed'] and seal['sealed'] and seal['review_sha256']==sha(raw),'Final-seal-binds-exact-review')
            for member in seal['members']:
                p=(HERE/member['path']).resolve();need(p.is_relative_to(HERE),'Seal-member-inside-own-scope');data=p.read_bytes();need(len(data)==member['bytes'] and sha(data)==member['sha256'],'Readonly-every-sealed-member-byte-exact')
    print(json.dumps(dict(passed=True,readonly_byte_exact=args.check,review_sha256=sha(raw),counts=r['counts']),sort_keys=True))
if __name__=='__main__':main()
