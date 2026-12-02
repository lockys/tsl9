"""Independent conditional-runtime audit. Host static checks only; --check is read-only."""
import argparse
import importlib.util
import json
import re
from collections import Counter, deque
from pathlib import Path

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
SCOPE=Path('apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21')
PRIOR=Path('apk-analysis/tsl9-v4160-opaque-contracts-2026-10-21')
ROOT_ID='data-anchor-extension-ecb8f64d6d3640f2b8d2d6f6f6ad776e'
ROOT_SHA='df90a9590431a62c937231117675a308feac9887a9aebce5825ee9bc76d86c09'
NATIVE_ID='216da7fb58a649a8b0145b248e818151'
NATIVE_SHA='54df55568a4c6e6f4c10158385adb63688fd5862fb7a90e9555f441492cb03ac'
PINS=['0071b501bd5129ff1840e644d06070ca1eeb548ffcba998c37254c9fd196fda4','a2ee28d9b96717de07dfbe20f718287161d95962589263e756bc57552fbb1a4b','7241a305c9f27b2002168fb1e31e6ae021fce842e16dd6126e11289e5695c032','ab1fd505f1e6de0e76d1cc27a5ee2e09c4492bd2cf8573c4941400bd42f42c08']

def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

previous=module('previous_conditional_host_audit',HERE/'previous_audit.py')
helper=previous.helper
need,sha=previous.need,previous.sha


def prepare(workspace):
    folder=workspace/SCOPE/'reconstruction-contract'
    report=folder/'contract.json'
    need(sha(report.read_bytes())=='43f05e3ff4c0b0dad51c2e8b3455f919c5e2b0a1573ceaf33164f4539b3cad67','Final-independent-reconstruction-admission-core')
    seal=json.loads((folder/'final-audit.json').read_bytes())
    need(sha((folder/'final-audit.json').read_bytes())=='d1354f980be306f0ab4dcd435b3cdd5351e9a29b828353044323f9834e3bd823'and seal['passed']and seal['sealed'],'Admission-contract-terminal-seal')
    for x in seal['members']:
        b=(folder/x['path']).read_bytes();need(len(b)==x['bytes']and sha(b)==x['sha256'],'Every-sealed-admission-contract-member')
    inspector=module('sealed_runtime_admission_contract',folder/'inspect.py')
    result=inspector.build(workspace)
    need(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2).encode()+b'\n'==report.read_bytes(),'Readonly-byte-exact-contract-and-current600-baseline')
    return result


class Audit(previous.Audit):
    def proofs(self):
        out={}
        for name,seal_name,digest in [('native','seal.json','5e20f4979689e195f9d78db64ea03f0a39112ac021417150f181164732dbc7ad'),('literal-consumers','seal.json','24825a3aa564e9d20bf1f6ffe9c40faa54172689fd5e1592baad4546026a843f'),('flash-evidence','seal.json','050c92d7cce4ab9d3625329e9f1350a0f69d73d7f3fb9680657f2eff9b5855bd'),('reconstruction-contract','final-audit.json','d1354f980be306f0ab4dcd435b3cdd5351e9a29b828353044323f9834e3bd823')]:
            folder=self.workspace/SCOPE/name;path=folder/seal_name;need(sha(self.read(path))==digest,'Exact-sealed-source-scope-'+name);seal=self.json(path);need(seal['passed']and(seal.get('sealed')or seal.get('writes_complete')),'Terminal-source-scope-'+name);count=0
            for field in('members','files'):
                members=seal.get(field,{})
                if isinstance(members,dict):
                    for n,h in members.items():need(sha(self.read(folder/n))==h,'Every-sealed-source-member-'+name);count+=1
                else:
                    for x in members:
                        raw=self.read(folder/x['path']);need(len(raw)==x['bytes']and sha(raw)==x['sha256'],'Every-sealed-source-member-'+name);count+=1
            out[name]=dict(seal_sha256=digest,members=count)
        return out

    def module_gate(self,e,plan):
        alloc={x['name']:dict(x,flags=6)for x in plan['sections']}
        defs={x['name']:x for x in plan['defined_symbols']}
        need(plan['RO_bytes']==0 and plan['relative32_expressions']==[]and plan['existing_code_views']==[],'Conditional-runtime-adds-no-RO-or-model-view')
        self.allocations(e,alloc);self.providers(e,defs,alloc)
        need(e.und()==set(plan['expected_undefined_symbols']),'Exact-actual-module-dependencies')
        need({s['name']for s in e.symbols if s['name']and s['binding']and s['index']!=0}==set(defs),'Exact-private-module-globals-no-extra-alias-or-ABS')
        need(not any(s['type']==2 for s in e.symbols),'No-new-local-or-global-STT-FUNC')
        forbidden=set(plan['all_original_baseline_UND_required_to_remain_UND'])
        need(not any(s['name']in forbidden for s in e.symbols),'No-original-canonical-name-declaration-definition-or-local-alias-in-new-module')
        for name in defs:
            s=e.symbol(name)
            need(name.startswith('__tsl9v4160_conditional_code_')and(s['type'],s['size'],s['binding'],s['other'])==(0,0,1,0),'Every-new-private-entry-is-real-default-visible-NOTYPE0-storage')
        for name in e.und():
            s=e.symbol(name);need((s['type'],s['size'],s['binding'],s['other'],s['value'])==(0,0,1,0,0),'Undefined-storage-reference-does-not-invent-C-signature-or-ABI')
        want=Counter((x['section'],x['offset'],x['type_number'],x['target_originalVA']+x['addend'])for x in plan['relocations'])
        external_addresses={name:row['originalVA']for name,row in plan['expected_undefined_symbols'].items()}
        need(self.canonical(e,alloc,external_addresses)==want,'Complete-actual-module-semantic-RELA-multiset')

    def native(self,plan):
        folder=self.workspace/SCOPE/'native';path=folder/'build'/NATIVE_ID/'verification.json';need(sha(self.read(path))==NATIVE_SHA,'Final-native-receipt-not-earlier-draft');r=self.json(path)
        for n,h in r['source_files'].items():need(sha(self.read(folder/n))==h,'Every-native-source-parser-and-script-pin')
        for n,h in r['tools'].items():self.pin_file(n,h)
        modes={}
        for mode in('c','cpp'):
            meta=r['modes'][mode];e=self.elf(meta['object']);w=self.elf(meta['numeric_witness']);need(sha(e.raw)==meta['object_sha256']and sha(w.raw)==meta['numeric_witness_sha256'],'Native-object-and-numeric-witness-readback');self.module_gate(e,plan)
            partial=self.elf(meta['partial_object']);combined=self.elf(meta['combined_actual_object']);cw=self.elf(meta['combined_numeric_witness']);need(sha(partial.raw)==meta['partial_sha256']and sha(combined.raw)==meta['combined_actual_object_sha256']and sha(cw.raw)==meta['combined_numeric_witness_sha256'],'Native-partial-and-combined-actual-file-hashes')
            fixtures=[]
            for x in meta['negative_fixture_records']:
                bad=self.elf(x['path']);need(sha(bad.raw)==x['sha256'],'Actual-negative-file-hash-not-producer-assertion');reason=None
                try:self.module_gate(bad,plan)
                except ValueError as error:reason=str(error)
                need(reason is not None,'Every-actual-negative-rejected-by-independent-gate')
                for field,source in(('original_raw_symbol',e),('mutated_raw_symbol',bad)):
                    if field not in x:continue
                    t=x[field];s=next(s for s in source.symbols if s['record_offset']==t['file_offset']);need((s['value'],s['size'],s['binding']*16+s['type'],s['other'],s['index'])==(t['value'],t['size'],t['info'],t['other'],t.get('index',t.get('shndx'))),'Actual-negative-symbol-raw-metadata-matches-file')
                fixtures.append(dict(case=x['case'],path=x['path'],sha256=sha(bad.raw),independent_rejection=reason))
            need(len(fixtures)==14,'Fourteen-actual-negative-files-per-language-including-S-to-I')
            log=self.read(path.parent/mode/'strict.log');need({x.decode()for x in re.findall(rb'undefined symbol: (\w+)',log)}==set(plan['expected_undefined_symbols']),'Standalone-strict-frontier-exact-no-dummy')
            modes[mode]=dict(object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),partial_sha256=sha(partial.raw),combined_actual_object_sha256=sha(combined.raw),combined_witness_sha256=sha(cw.raw),actual_negative_count=len(fixtures),fixtures=fixtures)
        need({k:v for k,v in modes['c'].items()if k!='fixtures'}=={k:v for k,v in modes['cpp'].items()if k!='fixtures'},'Native-both-language-byte-and-metadata-equality')
        return dict(receipt=str(path),receipt_sha256=NATIVE_SHA,actual_negative_count=28,modes=modes,producer_executed=False)

    def runtime(self,e,w,alloc,addresses,snapshot,plan,cfg,before):
        rows={};expected={x['va']:x for x in cfg['instructions']};newnames={x['name']for x in plan['sections']}
        for a in plan['sections']:
            need(a['kind']=='code','Only-proved-instruction-storage-no-literal-carrier')
            data=e.bysection[a['name']]['data'];off=0
            while off<len(data):
                width=4 if int.from_bytes(data[off:off+2],'little')&3==3 else 2;pc=a['originalVA']+off;raw=data[off:off+width]
                need(len(raw)==width and raw==self.raw[pc-0x8000:pc-0x8000+width]and pc in expected and expected[pc]['raw_hex']==raw.hex()and expected[pc]['bytes']==width,'Every-new-instruction-original-bits-and-provenance')
                need(pc not in rows,'No-double-allocated-instruction');rows[pc]=raw;off+=width
        need(set(rows)==set(expected)and sum(map(len,rows.values()))==plan['code_bytes'],'Exact-reachable-physical-instruction-union-no-filled-holes')
        direct=[];indirect=[];edges=[];covered=set();oldstops=[]
        for g in cfg['graphs']:
            need(not any(g.get(k,[])for k in('outside_edges','unsupported','r2_mismatches','instruction_conflicts')),'Each-conditional-root-has-represented-CFG-with-no-distance-cutoff')
            seen=set();pending=deque([g['entry']])
            while pending:
                pc=pending.popleft()
                if pc in seen:continue
                if pc not in rows:
                    need(pc in snapshot['rows']and any(a['kind']=='code'and a['originalVA']<=pc<a['originalVA']+a['bytes']for a in before.values()),'Only-actual-old-code-instruction-boundary-may-stop-a-new-root')
                    oldstops.append(dict(entry=g['entry'],target=pc));continue
                seen.add(pc);raw=rows[pc];v=int.from_bytes(raw,'little');d=helper.direct(pc,len(raw),v);j=helper.indirect(pc,len(raw),v)
                if d:
                    call=(d[0]==17 and(v>>7)&31!=0)or(d[0]==45 and v&0xe003==0x2001)
                    flow='direct_call'if call else'conditional_branch'if d[0]in(16,44)else'direct_jump'
                    targets=[pc+len(raw)]if call else[d[1],pc+len(raw)]if d[0]in(16,44)else[d[1]]
                elif j:
                    flow={'indirect-call':'indirect_call','non-return-indirect-jump':'indirect_tail','return-via-ra':'return'}[j['kind']]
                    targets=[pc+len(raw)]if j['kind']=='indirect-call'else[]
                else:flow='linear';targets=[pc+len(raw)]
                need(flow==expected[pc]['flow']and targets==expected[pc]['successors'],'Every-new-raw-control-and-linear-successor-equivalent')
                pending.extend(targets)
            need(seen=={x['va']for x in g['instructions']},'Each-root-full-original-reachable-set-exact-not-enclosing-span')
            covered|=seen
        need(covered==set(rows),'All-new-storage-needed-by-finite-original-entry-or-dependency-graph')
        for pc,raw in sorted(rows.items()):
            d=helper.direct(pc,len(raw),int.from_bytes(raw,'little'));j=helper.indirect(pc,len(raw),int.from_bytes(raw,'little'))
            if j:indirect.append(j)
            if not d:continue
            owner=next(a for a in plan['sections']if a['originalVA']<=pc<a['originalVA']+a['bytes']);matches=[r for r in e.relocations if r['section']==owner['name']and(r['offset'],r['type'])==(pc-owner['originalVA'],d[0])]
            need(len(matches)==1 and self.normalize(e,matches[0],alloc,addresses)==d[1],'Every-new-encoded-direct-control-has-one-exact-semantic-reference')
            sym=matches[0]['symbol'];need(sym['index']not in(0,helper.SHN_ABS)and e.sections[sym['index']]['flags']&4 and d[1]in snapshot['rows'],'Every-new-direct-target-has-real-code-provider-at-instruction-boundary')
            direct.append(dict(sourcePC=pc,type=d[0],target=d[1],provider=sym['name'],provider_section=e.sections[sym['index']]['name'],addend=matches[0]['addend']))
        pairs=[]
        for p in cfg['normal_PCREL_pairs']:
            hi,lo=(int.from_bytes(rows[p[k]],'little')for k in('highPC','lowPC'))
            need(hi&127==0x17 and(hi>>7)&31==(lo>>15)&31 and p['low_type']in('I','S'),'Raw-new-AUIPC-register-and-low-format')
            imm=helper.signed(lo>>20,12)if p['low_type']=='I'else helper.signed(((lo>>25)<<5)|((lo>>7)&31),12)
            target=(p['highPC']+helper.signed(hi&0xfffff000,32)+imm)&0xffffffff
            need(target==p['target'],'Every-new-normal-pair-raw-numeric-target')
            a=next(a for a in plan['sections']if a['originalVA']<=p['highPC']<a['originalVA']+a['bytes']);hi_r=[r for r in e.relocations if r['section']==a['name']and(r['offset'],r['type'])==(p['highPC']-a['originalVA'],23)];low_r=[r for r in e.relocations if r['section']==a['name']and(r['offset'],r['type'])==(p['lowPC']-a['originalVA'],24 if p['low_type']=='I' else 25)]
            need(len(hi_r)==len(low_r)==1 and self.normalize(e,hi_r[0],alloc,addresses)==target,'One-actual-HI-and-correct-I-or-S-LOW')
            low=low_r[0];need(low['symbol']['index']==e.bysection[a['name']]['index']and low['symbol']['value']==hi_r[0]['offset']and low['addend']==0,'Every-low-reloc-binds-own-real-section-HI-anchor')
            pairs.append(dict(highPC=p['highPC'],lowPC=p['lowPC'],target=target,HI_symbol=hi_r[0]['symbol']['name'],HI_addend=hi_r[0]['addend'],low_type=p['low_type']))
        need(len(direct)+2*len(pairs)==len(plan['relocations']),'Every-new-RELA-has-raw-control-or-pair-role')
        original_names=plan['all_original_baseline_UND_required_to_remain_UND']
        for name in original_names:
            s=e.symbol(name);need((s['index'],s['type'],s['size'],s['binding'],s['other'],s['value'])==(0,0,0,1,0,0),'Original23-canonicals-stay-actual-UND-even-in-new-storage')
        need({pc for pc,raw in rows.items()if len(raw)==4 and int.from_bytes(raw,'little')&127==0x17}=={p['highPC']for p in pairs}and not cfg['special_AUIPC'],'Every-new-AUIPC-has-exact-normal-pair-no-unclassified-new-self-PC-dispatch')
        gp=[]
        for p in cfg['GP_relative_accesses']:
            raw=rows[p['originalPC']];v=int.from_bytes(raw,'little');need(len(raw)==4 and(v>>15)&31==3 and v&127 in(0x03,0x13,0x23),'Every-reported-GP-relative-instruction-has-raw-gp-base')
            offset=helper.signed(((v>>25)<<5)|((v>>7)&31),12)if v&127==0x23 else helper.signed(v>>20,12)
            need(raw.hex()==p['raw_hex']and offset==p['offset']and 0x20004000+offset==p['numeric_address'],'Every-GP-relative-original-offset-retained-under-explicit-model')
            gp.append(dict(PC=p['originalPC'],offset=offset,numeric_address=p['numeric_address'],runtime_gp_or_value_proved=False))
        need(len(gp)==16,'Exact16-original-GP-relative-access-sites')
        external_direct=[x for x in snapshot['direct_edges']if x['target']in rows and x['sourcePC']not in rows];linear=[]
        for pc,raw in snapshot['rows'].items():
            if pc in rows or pc+len(raw)not in rows:continue
            v=int.from_bytes(raw,'little');d=helper.direct(pc,len(raw),v);j=helper.indirect(pc,len(raw),v);call=d and((d[0]==17 and(v>>7)&31!=0)or(d[0]==45 and v&0xe003==0x2001))
            if(d is None and j is None)or(d and d[0]in(16,44))or call or(j and j['kind']=='indirect-call'):linear.append(dict(sourcePC=pc,target=pc+len(raw)))
        need(not external_direct and not linear,'No-known-baseline-direct-or-linear-entry-into-new-assumed-context')
        need(not any(x['target_originalVA']+x['target_addend']in rows for x in self.expressions),'All534-current-relative-targets-avoid-new-conditional-regions')
        knownself=self.json(self.workspace/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json')['current_known_ingress']['self_PC_computed_edges'];need(len(knownself)==32 and not any(x['target']in rows for x in knownself),'All32-known-selfPC-edges-avoid-new-conditional-regions')
        points=self.json(self.workspace/SCOPE/'literal-consumers/storage-map.json');existing_points=[]
        for p in points['existing_storage_point_views']:
            pair=next(x for x in pairs if x['highPC']==p['HI_PC']);a=next(x for x in plan['sections']if x['originalVA']<=p['HI_PC']<x['originalVA']+x['bytes']);rr=next(x for x in e.relocations if x['section']==a['name']and(x['offset'],x['type'])==(p['HI_PC']-a['originalVA'],23));s=rr['symbol'];sec=e.sections[s['index']]
            need((s['name'],s['type'],s['size'],s['binding'],s['other'],sec['name'],sec['flags'],sec['type'])==(p['OBJECT_symbol'],1,191,1,0,p['section'],2,1)and sha(sec['data'])==p['section_source_sha256'],'Every-nine-existing-RO-point-reference-binds-actual-old-OBJECT191')
            need(rr['addend']==p['offset']and pair['target']==p['address'],'Old-RO-object-plus-exact-offset-not-new-extent-or-carrier');existing_points.append(dict(HI_PC=p['HI_PC'],address=p['address'],symbol=s['name'],addend=rr['addend'],opaque_read_extent_closed=False))
        newnames=e.und()-set(original_names);need({addresses[n]for n in newnames}==set(points['new_module_unprovided_literal_addresses'])and len(newnames)==8,'Eight-actual-new-literal-UND-exactly-independent-consumer-obligations')
        return dict(passed=True,known_guard_bypass=[],allocation_sections=len(alloc),integrated_object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),source_proof_sha256=sha(self.read(self.workspace/SCOPE/'native/cfg-proof.json')),original_canonical_UND_retained=True,original_ROM_entry_or_ABI_proved=False,new_code_bytes=sum(map(len,rows.values())),instruction_starts=len(rows),conditional_graphs=len(cfg['graphs']),physical_sections=len(plan['sections']),direct_controls=direct,normal_PCREL_pairs=pairs,indirect_transfers=indirect,actual_old_code_stop_edges=oldstops,new_literal_carriers=0,opaque_literal_read_extents_closed=0,GP_relative_sites=gp,current_known_external_direct_entries=external_direct,current_known_external_linear_entries=linear,old_relative_targets_checked=len(self.expressions),known_selfPC_dispatch_edges_checked=31,known_linked_return_edges_checked=1,known_selfPC_and_linked_return_edges_checked=len(knownself),old_RO_point_references=existing_points,new_literal_UND=sorted(newnames),limits=['Only ordinary conditional machine context, no original C/ROM-entry ABI proof.','Open indirect domains, pointer/slot lifetime, aliases and interrupt ordering remain unknown.','Old RO point storage does not close resident read extent; eight new literal obligations stay genuine UND.'])

    def run(self):
        baseline=prepare(self.workspace)
        for x in baseline['inputs']:self.inputs[x['path']]=x
        proofseals=self.proofs();path=self.project/'build'/ROOT_ID/'verification.json';need(sha(self.read(path))==ROOT_SHA,'Final-current614-ROOT-receipt');self.chain(path);r=self.json(path)
        spec=self.json(self.project/'evidence/conditional-runtime-integration.json');oldspec=self.json(self.project/'evidence/conditional-dispatcher-integration.json');m=spec['modules'][-1]
        need(spec['modules'][:-1]==oldspec['modules']and[m[k]for k in('source_sha256','header_sha256','plan_sha256','cfg_sha256')]==PINS,'Every-old-module-identical-plus-only-four-pinned-new-inputs')
        plan=self.json(self.project/m['plan']);cfg=self.json(self.project/m['cfg_evidence'])
        for x in cfg['evidence_pins']:need(sha(self.read(x['path']))==x['sha256'],'Every-conditional-CFG-provenance-input')
        native=self.native(plan);previous_receipt=self.json(baseline['baseline_receipt']);oldalloc=previous_receipt['allocations'];alloc=r['allocations'];defs={x['name']:x for x in plan['defined_symbols']};added={x['name']:dict(x,flags=6)for x in plan['sections']}
        need(set(alloc)-set(oldalloc)==set(added)and all(alloc[n]==a for n,a in oldalloc.items()),'All600-old-allocation-records-unchanged-with-exact-new14')
        need(set(r['new_providers'])-set(previous_receipt['new_providers'])==set(defs)and all(r['new_providers'][n]==v for n,v in previous_receipt['new_providers'].items()),'All627-old-providers-plus-only-private31-new-NOTYPE')
        need(r['existing_code_views']==previous_receipt['existing_code_views']and r['existing_data_anchors']==previous_receipt['existing_data_anchors'],'Both-old-code-views-and-separate-data-anchor-unchanged')
        callback=self.json(self.project/'evidence/callback-bodies-integration.json');self.spec=callback;self.plan=plan;self.expressions=[];contracts=[]
        for module in callback['modules']:
            p=self.json(self.project/module['plan']);self.expressions+=p.get('relative32_expressions',[]);contracts+=p.get('fixed_layout_fallthrough_contracts',[])
        need(len(self.expressions)==534 and len(contracts)==6 and not plan['relative32_expressions']and not plan['fixed_layout_fallthrough_contracts'],'Old534-real-relative-expressions-and-six-layout-contracts-preserved')
        addresses=dict(spec['expected_undefined_symbols'])
        for key in('new_providers','existing_code_views','existing_data_anchors'):addresses.update({n:x['originalVA']for n,x in r[key].items()})
        delta=Counter((x['section'],x['offset'],x['type_number'],x['target_originalVA']+x['addend'])for x in plan['relocations']);analysis=previous.guard.domains.analyze(self.workspace);modes={};certs={}
        for mode in('c','cpp'):
            meta=r['modes'][mode];folder=path.parent/mode;e=self.elf(meta['integrated_object']);w=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(previous_receipt['modes'][mode]['integrated_object']);need(sha(e.raw)==meta['integrated_sha256']and sha(w.raw)==meta['numeric_witness_sha256'],'Final-current614-object-and-witness-pins')
            preserved=self.preserve_prior(before,e);intervals=self.allocations(e,alloc);self.allocations(w,alloc,True);self.providers(e,r['new_providers'],alloc);self.providers(w,r['new_providers'],alloc,True);self.relative(e,alloc,addresses);self.anchor(e);self.anchor(w,True);self.code_views(e,r['existing_code_views'],alloc,before);self.ram(e,meta['RAM_views'],alloc);self.fixed_layout(e,w,alloc,contracts)
            need(meta['RAM_views']==previous_receipt['modes'][mode]['RAM_views'],'No-new-RAM-view-or-lifetime-claim')
            old=self.canonical(before,alloc,addresses);now=self.canonical(e,alloc,addresses);need(not(old-now)and now-old==delta and sum(old.values())==6679 and sum(delta.values())==559,'Every-old6679-RELA-multiset-record-and-only-new559')
            for n in before.und():
                a,b=before.symbol(n),e.symbol(n);need((a['index'],a['type'],a['size'],a['binding'],a['other'],a['value'])==(b['index'],b['type'],b['size'],b['binding'],b['other'],b['value'])==(0,0,0,1,0,0),'Each-original23-canonical-UND-retains-entire-raw-identity')
            need(before.und()<=e.und()==set(spec['expected_undefined_symbols']),'Exact-original23-plus-eight-literal-UND-no-fake-code-closure')
            snapshot=self.control_snapshot(e,alloc,addresses,before);conditional=self.runtime(e,w,alloc,addresses,snapshot,plan,cfg,oldalloc);local,anchor=self.ingress(e,w,alloc,addresses,snapshot,analysis)
            for certificate in(local,anchor):
                certificate['new_conditional_open_indirect_sites']=[x for x in conditional['indirect_transfers']if x['kind']!='return-via-ra'];certificate['arbitrary_indirect_entry_excluded']=False
            certs[mode]=dict(conditional_runtime=conditional,current_anchor_ingress=anchor,local_read_domains=local)
            roles=Counter()
            for n in e.und():
                types={x['type']for x in e.relocations if x['symbol']['name']==n};need(types,'Every-named-UND-actually-referenced');d=bool(types&{16,17,44,45});roles['ROM'if n=='__tsl9v4160_rom_entry'else'mixed'if d and 23 in types else'direct_only'if d else'materialized_only']+=1
            need(roles==Counter(materialized_only=30,ROM=1),'Actual-final31-UND-reference-roles-not-prefix-guess')
            log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists()and {x.decode()for x in re.findall(rb'undefined symbol: (\w+)',log)}==e.und(),'Exact31-strict-fatal-no-output-ELF')
            global_rows=[s for s in e.symbols if s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2];local_rows=[s for s in e.symbols if not s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2];ind=Counter(x['kind']for x in snapshot['indirect_transfers'])
            modes[mode]=dict(object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),old_preservation=preserved,file_backed_sections=len(intervals),allocated_globals=len(global_rows),allocated_full_locals=len(local_rows),allocated_named_locals=sum(bool(s['name'])for s in local_rows),allocated_unnamed_SECTION_locals=sum(not s['name']and s['type']==3 for s in local_rows),old_semantic_RELA=sum(old.values()),new_semantic_RELA=sum(delta.values()),semantic_RELA=sum(now.values()),indirect_counts=dict(ind),undefined_roles=dict(roles),strict_no_ELF=True)
        need(modes['c']==modes['cpp']and certs['c']==certs['cpp'],'Both-language-actual-byte-metadata-and-all-three-certificates-identical')
        c=modes['c'];ind=c['indirect_counts'];counts=dict(allocation_sections=len(alloc),file_backed_sections=c['file_backed_sections'],code_bytes=sum(x['bytes']for x in alloc.values()if x['kind']=='code'),RO_bytes=sum(x['bytes']for x in alloc.values()if x['kind']=='RO'),allocated_global_symbols=c['allocated_globals'],allocated_local_symbols=c['allocated_full_locals'],allocated_named_local_symbols=c['allocated_named_locals'],allocated_unnamed_SECTION_symbols=c['allocated_unnamed_SECTION_locals'],old_semantic_relocations=c['old_semantic_RELA'],new_semantic_relocations=c['new_semantic_RELA'],semantic_relocations=c['semantic_RELA'],module_providers=len(r['new_providers']),existing_code_views=len(r['existing_code_views']),existing_data_anchors=len(r['existing_data_anchors']),data_anchor_storage_bytes=0,RAM_views=27,RAM_NOBITS_bytes=35160,relative32_expressions=len(self.expressions),known_local_computed_dispatch_sites=16,indirect_call_sites=ind['indirect-call'],indirect_tail_sites=ind['non-return-indirect-jump'],return_sites=ind['return-via-ra'],undefined_symbols=len(e.und()),undefined_roles=c['undefined_roles'],new_code_bytes=plan['code_bytes'],new_RO_bytes=0,new_module_providers=len(defs),new_FUNC_symbols=0,opaque_canonical_contracts_closed=0,native_actual_negative_cases=native['actual_negative_count'])
        docs=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/CONDITIONAL-RUNTIME.md']+[str(SCOPE/x).replace('\\','/')for x in('README.md','NEXT-WORK.md','native/README.md','literal-consumers/README.md','reconstruction-contract/README.md','flash-evidence/README.md')]
        docpins={n:sha(self.read(self.workspace/n))for n in docs};helperpins={n:sha(self.read(self.workspace/n))for n in('scripts/stage-v4160-conditional-runtime.py','scripts/deliver-v4160-conditional-runtime.py')}
        return dict(schema='ID2966-independent-conditional-runtime-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=ROOT_SHA,baseline_receipt=baseline['baseline_receipt'],baseline_receipt_sha256=baseline['baseline_receipt_sha256'],counts=counts,modes=modes,**certs['c'],sealed_source_proofs=proofseals,standalone_native_review=native,reviewed_document_hashes=docpins,reviewed_delivery_helper_hashes=helperpins,inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['Conditional original machine fragments only; no original ROM-entry or C/callback/IRQ ABI proof.','All23 original canonical UND identities remain real UND; eight new opaque literal obligations remain open.','Existing RO point identity reuse is not unknown resident read-extent closure.','Diagnostic numeric witnesses are not firmware; arbitrary indirect/context/alias/lifetime/physical memory/BOOT/ROM/OTA remain unproved.'],target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=W);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--prepare',action='store_true');g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
    need(a.workspace.is_absolute()and a.workspace.is_dir(),'Explicit-existing-workspace')
    if a.prepare:
        r=prepare(a.workspace.resolve());print(json.dumps(dict(baseline_verified=True,integration_passed=None,sealed=False,baseline_receipt=r['baseline_receipt'],baseline_receipt_sha256=r['baseline_receipt_sha256'],counts=r['baseline']['c'])));return
    if a.write:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-review-write')
    r=Audit(a.workspace.resolve()).run();raw=(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    if a.write:(HERE/'review.json').write_bytes(raw)
    else:
        need((HERE/'review.json').read_bytes()==raw,'Native-readonly-byte-exact-final-review');seal=json.loads((HERE/'final-audit.json').read_bytes());need(seal['passed']and seal['sealed']and seal['review_sha256']==sha(raw),'Final-review-seal')
        for x in seal['members']:
            b=(HERE/x['path']).read_bytes();need(len(b)==x['bytes']and sha(b)==x['sha256'],'Every-sealed-transitive-parser-helper')
    print(json.dumps(dict(passed=True,readonly_byte_exact=bool(a.check),receipt=r['receipt'],receipt_sha256=r['receipt_sha256'],review_sha256=sha(raw),counts=r['counts']),sort_keys=True))


if __name__=='__main__':
    try:main()
    except Exception as error:print(json.dumps(dict(passed=False,error_class=type(error).__name__,code=str(error))));raise SystemExit(1)
