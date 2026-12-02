"""Independent actual GATT-stage ELF review. Never runs producer or target."""
import argparse,ast,collections,hashlib,importlib.util,json,re,struct,sys
from collections import Counter,deque
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];SCOPE=HERE.parent;PROJECT=W/'experiments/tsl9-v4160-startup'
sha=lambda b:hashlib.sha256(b).hexdigest()
def need(c,s):
    if not c:raise ValueError(s)
def load(p):return json.loads(Path(p).read_bytes())
def module(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def run(write=False):
    prep=load(HERE/'preparation.json');priorfolder=W/'apk-analysis/tsl9-v4160-ota-route-2026-10-21/integration-review'
    for p,h in prep['transitive_independent_helpers'].items():need(sha((W/p).read_bytes())==h,'Pinned-transitive-independent-reader')
    libfolder=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review';lib=module('gatt_inherited_independent_audit',libfolder/'audit_current.py');helper=lib.helper
    class Audit(lib.Audit):
        def gate(self,e):
            actual={s['name'] for s in e.sections if s['flags']&2 and s['size']};combined=actual==set(alloc)
            need(combined or actual==set(newalloc),'Only-exact-new-or-full-storage')
            if combined:self.preserve_prior(before,e)
            for n,x in newalloc.items():
                sec=e.bysection[n];data=bytearray(self.raw[x['originalVA']-0x8000:x['originalVA']-0x8000+x['bytes']])
                for z in plan['relative32_expressions']:
                    if z['section']==n:struct.pack_into('<I',data,z['offset'],0)
                need((sec['type'],sec['flags'],sec['size'],sec['data'])==(1,x['flags'],x['bytes'],bytes(data)),'Original-new-code-literal-and-explicit-zero-expression-initials')
                need(sec['align']==x['alignment'],'Exact-new-section-alignment')
            for n,x in defs.items():
                s=e.symbol(n);sec=e.bysection[x['section']];need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other'])==(sec['index'],x['originalVA']-newalloc[x['section']]['originalVA'],x['elf_type'],x['size'],1,0),'Exact-real-NOTYPE-or-OBJECT-provider-no-FUNC-ABS')
            actualglobals={s['name']for s in e.symbols if s['name']and s['binding']and s['index']!=0};allowed=set(defs)
            if combined:allowed|={s['name']for s in before.symbols if s['name']and s['binding']and s['index']!=0}
            need(actualglobals==allowed,'No-canonical-alias-extra-ABS-or-storage-provider')
            need(self.canonical(e,alloc,addresses)==delta+(self.canonical(before,alloc,addresses)if combined else Counter()),'Full-semantic-RELA-Counter-including-extra-cancelling-pairs')
            need(e.und()==(before.und()if combined else set(plan['expected_undefined_symbols'])),'Exact-true-UND-frontier')
    a=Audit(W);oldseal=a.json(priorfolder/'final-audit.json');oldreview=a.json(priorfolder/'review.json')
    need(sha(a.read(priorfolder/'review.json'))==prep['baseline_review_sha256']==oldseal['review_sha256'] and oldseal['passed']and oldseal['sealed'],'Prior620-sealed-independent-review')
    for x in oldseal['members']:need(sha(a.read(priorfolder/x['path']))==x['sha256'],'Prior-review-all-sealed-members')
    basepath=Path(prep['baseline_receipt']);need(sha(a.read(basepath))==prep['baseline_receipt_sha256'],'Actual-baseline620-receipt');baseline=a.json(basepath);oldalloc=baseline['allocations']
    path=PROJECT/'build/data-anchor-extension-ffd4a69b972f49c49ac160191624e4ba/gatt-ingress-verification.json';need(sha(a.read(path))=='8f9435ee0ca05bf89de5c4d563fa018a580d5f68f7b5e8ac8bdbad46811ef852','Actual-adapted-ROOT-receipt');receipt=a.json(path)
    native=SCOPE/'native';nativepath=native/'build/bbb5b9d3d534431cb037824c7e1ceb94/verification.json';need(sha(a.read(nativepath))=='1260d9ea2fd188b1d09bc9e23927b654053ad5688cc2e353e3cb7522f15c8629','Actual-native-final-receipt');nr=a.json(nativepath)
    for n,h in nr['source_files'].items():need(sha(a.read(native/n))==h,'Every-native-source-script-layout-pin')
    plan=a.json(native/'plan.json');cfg=a.json(native/'cfg-proof.json');need(sha(a.read(native/'plan.json'))=='3e40dfb85c54c79e4f6e764aa1add64db9bbbb2f3d1f6d4a08002bda494bdefc'and sha(a.read(native/'cfg-proof.json'))==plan['CFG_review_sha256']=='dc394218d9d25b7c8ab72183c59cff90af7d2d11346c6e10406e32d106420eb5','Frozen-new-plan-and-CFG')
    need(all(plan[k]is False for k in ('source_C_ABI_proved','full_original_function_extent_proved','network','target_executed','emulation','hardware','native_BIN','target_ready','ota_verified','generic_relocation_obligations_closed'))and plan['canonical_provider_count']==0,'No-unsupported-canonical-ABI-relocation-or-readiness-claim')
    for x in cfg['evidence_pins']:need(sha(a.read(x['path']))==x['sha256'],'Every-new-CFG-source-evidence-pin')
    proof=a.json(SCOPE/'protocol-review/contract.json');need(sha(a.read(SCOPE/'protocol-review/contract.json'))=='5926c7be49df29165fce3396979e30249ccce6325ec21828b990bf615362a2b6','Independent-frozen-raw-consumer-proof')
    spec=a.json(PROJECT/'evidence/gatt-ingress-integration.json');oldspec=a.json(PROJECT/'evidence/ota-handler-integration.json');need(spec['modules'][:-1]==oldspec['modules'],'Only-new-GATT-module-added')
    last=spec['modules'][-1]
    for k,f in [('source_sha256','source'),('header_sha256','header'),('plan_sha256','plan'),('cfg_sha256','cfg_evidence')]:need(sha(a.read(PROJECT/last[f]))==last[k],'Actual-ROOT-source-copy-pin')
    need(a.read(PROJECT/last['plan'])==a.read(native/'plan.json')and a.read(PROJECT/last['cfg_evidence'])==a.read(native/'cfg-proof.json'),'ROOT-plan-CFG-byte-identical-native')
    newalloc={x['name']:dict(x,flags=6 if x['kind']=='code' else 2)for x in plan['sections']};alloc=receipt['allocations'];defs={x['name']:x for x in plan['defined_symbols']}
    need(len(oldalloc)==620 and len(alloc)==638 and all(alloc[n]==x for n,x in oldalloc.items())and set(alloc)-set(oldalloc)==set(newalloc),'Every-old620-allocation-record-plus-exact-new18')
    need(all(receipt['new_providers'][n]==v for n,v in baseline['new_providers'].items())and set(receipt['new_providers'])-set(baseline['new_providers'])==set(defs),'All-old-provider-records-plus-only-new-defined-symbols')
    need(receipt['existing_code_views']==baseline['existing_code_views']and receipt['existing_data_anchors']==baseline['existing_data_anchors'],'Three-codeviews-and-typed-anchor-retained')
    need(all(sha(a.read(PROJECT/n))==h for n,h in baseline['source_files'].items()),'Every-old30-actual-source-file-preserved')
    for n,h in receipt['source_files'].items():need(sha(a.read(PROJECT/n))==h,'Every-current35-source-file-hash')
    need(len(receipt['source_files'])==35 and set(baseline['source_files'])-set(receipt['source_files'])=={'evidence\\ota-handler-integration.json'},'Only-stage-spec-manifest-replacement-plus-module-and-adapter')
    expression_spec=a.json(PROJECT/'evidence/callback-bodies-integration.json');a.spec=dict(spec,modules=expression_spec['modules']+spec['modules']);a.plan=plan;a.expressions=[];contracts=[]
    for m in a.spec['modules']:
        p=a.json(PROJECT/m['plan']);a.expressions+=p.get('relative32_expressions',[]);contracts+=p.get('fixed_layout_fallthrough_contracts',[])
    a.inherited_expressions=[x for x in a.expressions if x not in plan['relative32_expressions']]
    need(len(a.expressions)==539 and len(a.inherited_expressions)==534 and len(contracts)==6,'534-inherited-plus-five-symbolic-expressions-and-old-adjacency')
    addresses=dict(spec['expected_undefined_symbols'])
    for k in ('new_providers','existing_code_views','existing_data_anchors'):addresses.update({n:x['originalVA']for n,x in receipt[k].items()})
    for n,x in plan['expected_undefined_symbols'].items():
        need(n not in addresses or addresses[n]==x['originalVA'],'Standalone-role-matches-actual-integrated-role');addresses[n]=x['originalVA']
    delta=Counter((x['section'],x['offset'],x['type_number'],x['target_originalVA']+x['addend'])for x in plan['relocations']);need(sum(delta.values())==775,'Exact-new-semantic-record-count')
    modes_native={}
    for mode in ('c','cpp'):
        before=a.elf(baseline['modes'][mode]['integrated_object']);need(sha(before.raw)==baseline['modes'][mode]['integrated_sha256']==oldreview['modes'][mode]['object_sha256'],'Actual-old620-reviewed-object')
        meta=nr['modes'][mode];obj=a.elf(meta['object']);combined=a.elf(meta['combined_actual_object']);a.gate(obj);a.gate(combined)
        need(sha(obj.raw)==meta['object_sha256']and sha(combined.raw)==meta['combined_actual_object_sha256'],'Actual-native-objects-hash-readback')
        negatives=[]
        for x in meta['negative_fixture_records']:
            bad=a.elf(x['path']);need(sha(bad.raw)==x['sha256'],'Actual-negative-file-hash')
            try:a.gate(bad)
            except ValueError as error:reason=str(error)
            else:raise ValueError('Independent-gate-accepted-native-negative:'+x['case'])
            negatives.append(dict(case=x['case'],sha256=sha(bad.raw),independent_rejection=reason))
        need(len(negatives)==22,'Twenty-two-actual-negatives-per-language')
        modes_native[mode]=dict(object_sha256=sha(obj.raw),combined_object_sha256=sha(combined.raw),negative_count=len(negatives),negative_fixtures=negatives)
    # Reuse the pinned static raw-CFG decoder, explicitly extending only this
    # review's new RO/relative/fixed-domain shape, not the original engine.
    tree=ast.parse((libfolder/'audit_current.py').read_text());method=next(x for x in ast.walk(tree)if isinstance(x,ast.FunctionDef)and x.name=='runtime');body=[]
    for node in method.body:
        if node.lineno>=172:break
        if node.lineno==101:node.iter=ast.parse("[x for x in plan['sections'] if x['kind']=='code']",mode='eval').body
        if node.lineno==109:
            extra=ast.parse("finite={t['JR_PC']:sorted({z['target'] for z in t['entries']}) for t in proof['finite_dispatches']}").body[0];body.append(extra)
        if node.lineno==110:
            for part in ast.walk(node):
                if isinstance(part,ast.If)and part.lineno==124:
                    part.body=ast.parse("\nif pc in finite:\n    flow='proved_local_relative_dispatch';targets=finite[pc]\nelse:\n    flow={'indirect-call':'indirect_call','non-return-indirect-jump':'indirect_tail','return-via-ra':'return'}[j['kind']]\n    targets=[pc+len(raw)]if j['kind']=='indirect-call'else[]\n").body
        if node.lineno==152:node=ast.parse("need(len(direct)+2*len(pairs)+2*len(plan['relative32_expressions'])==len(plan['relocations']),'All-new-control-pair-and-relative-roles-account-for-every-record')").body[0]
        if node.lineno==163:node=ast.parse("need(len(gp)==49,'Exact49-original-GP-relative-sites')").body[0]
        if node.lineno==169:continue
        if node.lineno==170:node=ast.parse("need(not any(x['target_originalVA']+x['target_addend']in rows for x in self.inherited_expressions),'Old534-relative-targets-do-not-enter-new-conditional-regions')").body[0]
        body.append(node)
    body.append(ast.parse("return dict(passed=True,known_guard_bypass=[],new_code_bytes=sum(map(len,rows.values())),instruction_starts=len(rows),conditional_graphs=len(cfg['graphs']),direct_controls=direct,normal_PCREL_pairs=pairs,indirect_transfers=indirect,old_stops=oldstops,GP_relative_sites=gp,external_direct_entries=external_direct,external_linear_entries=linear,finite_domains=finite)").body[0]);method.body=body;method.name='new_runtime';method.decorator_list=[]
    ns=dict(helper=helper,need=need,deque=deque,proof=proof);exec(compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),str(HERE/'review.py')+':pinned-CFG','exec'),ns);Audit.new_runtime=ns['new_runtime']
    adapter_result=adapter_checks(a,helper,receipt,plan,alloc,addresses,delta,baseline,write)
    analysis=lib.previous.guard.domains.analyze(W)
    for x in analysis['inputs']:
        need(x['path']not in a.inputs or a.inputs[x['path']]==x,'Transitive-read-domain-input-consistent');a.inputs[x['path']]=x
    views={n:dict(v)for n,v in receipt['existing_code_views'].items()};views['__tsl9v4160_existing_code_13b4c']['existing_section_sha256']=views['__tsl9v4160_existing_code_13b4c']['section_sha256']
    modes={};certs={}
    for mode in ('c','cpp'):
        before=a.elf(baseline['modes'][mode]['integrated_object']);meta=receipt['modes'][mode];e=a.elf(meta['integrated_object']);w=a.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf');need(sha(e.raw)==meta['integrated_sha256']and sha(w.raw)==meta['numeric_witness_sha256'],'Actual-current638-object-witness')
        preserved=a.preserve_prior(before,e)
        for n in oldalloc:need(e.bysection[n]['align']==before.bysection[n]['align'],'All-old-section-alignments-retained')
        nativeobj=a.elf(nr['modes'][mode]['object']);local=lambda obj:Counter((obj.sections[s['index']]['name'],s['name'],s['value'],s['size'],s['type'],s['binding'],s['other'])for s in obj.symbols if not s['binding']and s['index']not in(0,helper.SHN_ABS)and obj.sections[s['index']]['flags']&2)
        need(local(e)==local(before)+local(nativeobj)+Counter((n,'',0,0,3,0,0)for n in newalloc),'Every-old-full-local-plus-only-native-and-ld-r-SECTION-records')
        a.gate(e);a.allocations(e,alloc);a.allocations(w,alloc,True);a.providers(e,receipt['new_providers'],alloc);a.providers(w,receipt['new_providers'],alloc,True);a.relative(e,alloc,addresses);a.anchor(e);a.anchor(w,True);a.code_views(e,views,alloc,before);a.code_views(w,views,alloc,before,True);a.ram(e,meta['RAM_views'],alloc);a.fixed_layout(e,w,alloc,contracts)
        need(meta['RAM_views']==baseline['modes'][mode]['RAM_views']and e.und()==before.und()and len(e.und())==31,'RAM-views-and-exact31-UND-retained')
        for n in e.und():
            s=e.symbol(n);need((s['index'],s['value'],s['type'],s['size'],s['binding'],s['other'])==(0,0,0,0,1,0),'Every-original-UND-full-identity')
        roles=Counter()
        for n in e.und():
            types={z['type']for z in e.relocations if z['symbol']['name']==n};direct=bool(types&{16,17,44,45});need(types,'Every-UND-still-referenced');roles['ROM'if n=='__tsl9v4160_rom_entry'else'mixed'if direct and 23 in types else'direct_only'if direct else'materialized_only']+=1
        need(roles==Counter(ROM=1,materialized_only=30),'Actual31-UND-roles-not-name-prefix-assumption')
        old=a.canonical(before,alloc,addresses);now=a.canonical(e,alloc,addresses);need(sum(old.values())==7308 and now==old+delta,'Every-old7308-semantic-record-plus-only775')
        snapshot=a.control_snapshot(e,alloc,addresses,before);runtime=a.new_runtime(e,w,alloc,addresses,snapshot,plan,cfg,oldalloc);fixed=fixed_tables(a,e,w,alloc,plan,proof,snapshot)
        localcert,anchor=a.ingress(e,w,alloc,addresses,snapshot,analysis)
        protected={x['PC']for x in analysis['critical_fields']}|set(range(0xf9ec,0xfa24))|set(range(0x10630,0x1069e))
        need(not any(z['target']in protected for t in plan['existing_original_VA_fixed_tables']for z in t['entries']),'New-seven-fixed-targets-do-not-bypass-inherited-read-guards')
        for cert in (localcert,anchor):cert['known_original_VA_fixed_targets_checked']=7;cert['arbitrary_indirect_entry_excluded']=False
        runtime.update(allocation_sections=len(alloc),integrated_object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),source_proof_sha256=sha(a.read(native/'cfg-proof.json')),original_canonical_UND_retained=True,original_ROM_entry_or_ABI_proved=False,existing_original_VA_fixed_table_checks=fixed,arbitrary_relocation_safe=False)
        certs[mode]=dict(current_anchor_ingress=anchor,local_read_domains=localcert,conditional_gatt_ingress=runtime)
        ind=Counter(x['kind']for x in snapshot['indirect_transfers']);globalrows=[s for s in e.symbols if s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2];localsrows=[s for s in e.symbols if not s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2]
        log=a.read(path.parent/mode/'strict-final-link.log');need(not(path.parent/mode/'strict-incomplete.elf').exists()and{x.decode()for x in re.findall(rb'undefined symbol: (\w+)',log)}==e.und(),'Strict31-fatal-no-output-ELF')
        modes[mode]=dict(object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),old_preservation=preserved,allocated_globals=len(globalrows),allocated_full_locals=len(localsrows),allocated_named_locals=sum(bool(s['name'])for s in localsrows),allocated_SECTION_locals=sum(not s['name']and s['type']==3 for s in localsrows),semantic_RELA=sum(now.values()),indirect_counts=dict(ind),instruction_starts=len(snapshot['rows']),fixed_table_certificate=fixed,strict_no_ELF=True,undefined_roles=dict(roles))
    need(modes['c']==modes['cpp']and certs['c']==certs['cpp'],'Both-language-actual-metadata-and-three-certificates-identical')
    ind=modes['c']['indirect_counts'];counts=dict(allocation_sections=len(alloc),code_bytes=sum(x['bytes']for x in alloc.values()if x['kind']=='code'),RO_bytes=sum(x['bytes']for x in alloc.values()if x['kind']=='RO'),semantic_relocations=sum(a.canonical(e,alloc,addresses).values()),old_semantic_relocations=7308,new_semantic_relocations=sum(delta.values()),allocated_global_symbols=modes['c']['allocated_globals'],allocated_local_symbols=modes['c']['allocated_full_locals'],allocated_named_local_symbols=modes['c']['allocated_named_locals'],allocated_unnamed_SECTION_symbols=modes['c']['allocated_SECTION_locals'],module_providers=len(receipt['new_providers']),new_module_providers=len(defs),new_NOTYPE_symbols=sum(x['elf_type']==0 for x in defs.values()),new_OBJECT_symbols=sum(x['elf_type']==1 for x in defs.values()),new_FUNC_symbols=sum(x['elf_type']==2 for x in defs.values()),existing_code_views=len(receipt['existing_code_views']),existing_data_anchors=len(receipt['existing_data_anchors']),relative32_expressions=len(a.expressions),original_VA_fixed_entries=7,known_local_computed_dispatch_sites=oldreview['counts']['known_local_computed_dispatch_sites']+len(proof['finite_dispatches']),indirect_call_sites=ind['indirect-call'],indirect_tail_sites=ind['non-return-indirect-jump'],return_sites=ind['return-via-ra'],RAM_views=len(meta['RAM_views']),RAM_NOBITS_bytes=meta['RAM_NOBITS_bytes'],undefined_symbols=len(e.und()),native_actual_negative_cases=44,adapter_actual_negative_cases=len(adapter_result['actual_negative_cases']),opaque_canonical_contracts_closed=0)
    docs=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/GATT-INGRESS.md']+[str(SCOPE.relative_to(W)/n).replace('\\','/')for n in ['README.md','NEXT-WORK.md','integration-repair/README.md']];helpers=['scripts/deliver-v4160-gatt-ingress.py','scripts/stage-v4160-gatt-ingress.py']
    return dict(schema='ID2966-independent-GATT-ingress-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=sha(a.read(path)),baseline_receipt=str(basepath),baseline_receipt_sha256=prep['baseline_receipt_sha256'],counts=counts,modes=modes,**certs['c'],standalone_native_review=dict(receipt=str(nativepath),receipt_sha256=sha(a.read(nativepath)),modes=modes_native),adapter_review=adapter_result,reviewed_document_hashes={n:sha(a.read(W/n))for n in docs},reviewed_delivery_helper_hashes={n:sha(a.read(W/n))for n in helpers},independent_helper_pins=prep['transitive_independent_helpers'],inputs=sorted(a.inputs.values(),key=lambda x:x['path']),limits=['Conditional original execution storage only; original resident/GATT/C/IRQ ABI is not proved.','Original1A58C table remains fixed-original-VA raw data with no new RELA; arbitrary relocation is not safe.','Current-known ingress excludes no arbitrary dynamic entries, aliases, memory mutation or interrupt ordering.','Numeric witnesses and host validation are not a BIN, target execution or physical OTA acceptance.'],target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)

def fixed_tables(a,e,w,alloc,plan,proof,snapshot):
    table=plan['existing_original_VA_fixed_tables'][0];independent=next(t for t in proof['finite_dispatches']if t['base_originalVA']==0x1a58c);need(table['bytes']==28 and table['section_offset']==69 and not table['new_storage']and not table['new_RELA_emitted'],'Only-old-raw-table-no-provider-or-storage-invention')
    out=[]
    for obj,linked in ((e,False),(w,True)):
        sec=obj.bysection[table['section']];s=obj.symbol(table['base_symbol']);need((sec['type'],sec['flags'],sec['size'],sha(sec['data']))==(1,2,191,table['old_carrier_sha256']),'Actual-old-OBJECT191-raw-bytes-and-flags');need((s['index'],s['type'],s['size'],s['binding'],s['other'],s['value'])==(sec['index'],1,191,1,0,alloc[table['section']]['originalVA']if linked else 0),'Actual-old-OBJECT191-identity')
        if linked:need(sec['address']+69==0x1a58c,'Actual-fixed-table-original-placement')
        for i,z in enumerate(table['entries']):
            value=struct.unpack_from('<I',sec['data'],69+4*i)[0];target=(0x1a58c+helper_signed(value,32))&0xffffffff;need(value==z['original_u32']==independent['entries'][i]['raw_u32']and target==z['target']==independent['entries'][i]['target']and target in snapshot['rows'],'Actual-seven-raw-relative-words-and-true-code-instruction-starts');owner=next((n,x)for n,x in alloc.items()if x['kind']=='code'and x['originalVA']<=target<x['originalVA']+x['bytes']);code=obj.bysection[owner[0]];off=target-owner[1]['originalVA'];need(code['data'][off:off+len(snapshot['rows'][target])]==snapshot['rows'][target],'Actual-fixed-table-target-code-bytes')
            if linked:need(code['address']==owner[1]['originalVA'],'Actual-target-original-placement')
        need(not any(z['section']==table['section'] and 69<=z['offset']<97 for z in obj.relocations),'No-silent-new-RELA-in-old-table')
    return dict(passed=True,allocation_sections=len(alloc),integrated_object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),source_proof_sha256=sha((SCOPE/'protocol-review/contract.json').read_bytes()),base_originalVA=0x1a58c,old_section=table['section'],old_OBJECT_size=191,section_offset=69,original_raw_entries=7,new_storage=0,new_RELA=0,original_VA_layout_required=True,arbitrary_relocation_safe=False)
def helper_signed(x,n):return x-(1<<n)if x&(1<<(n-1))else x

def adapter_checks(a,helper,receipt,plan,alloc,addresses,delta,baseline,write):
    return adapter_module(a,helper,receipt,plan,alloc,addresses,delta,baseline,write)
def adapter_module(*args):
    m=module('gatt_independent_adapter_checks',HERE/'adapter_checks.py');return m.run(*args)
def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');args=p.parse_args();need(args.write!=args.check,'Choose-mode')
    if args.write:need(not(HERE/'final-audit.json').exists(),'Sealed-review-no-writes')
    r=run(args.write);raw=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
    if args.write:(HERE/'review.json').write_bytes(raw)
    else:
        need((HERE/'review.json').read_bytes()==raw,'Readonly-byte-exact-review')
        if(HERE/'final-audit.json').exists():
            seal=load(HERE/'final-audit.json');need(seal['passed']and seal['sealed']and seal['review_sha256']==sha(raw),'Final-seal-review-binding')
            for x in seal['members']:
                p=(HERE/x['path']).resolve();need(p.is_relative_to(HERE),'Seal-member-inside-own-scope');b=p.read_bytes();need(len(b)==x['bytes']and sha(b)==x['sha256'],'Readonly-byte-exact-sealed-member')
    print(json.dumps(dict(passed=True,readonly_byte_exact=args.check,review_sha256=sha(raw),counts=r['counts'])))
if __name__=='__main__':main()
