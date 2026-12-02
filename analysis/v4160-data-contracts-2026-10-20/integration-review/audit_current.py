"""Independent actual data-contract integration audit; --check is strictly read-only."""
import argparse, importlib.util, json, re
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=importlib.util.spec_from_file_location('data_domain_preparation',HERE/'read_domains.py');domains=importlib.util.module_from_spec(s);s.loader.exec_module(domains)
base=domains.base;helper=base.helper;need,sha=base.need,base.sha
SCOPE=Path('apk-analysis/tsl9-v4160-data-contracts-2026-10-20')
ROOT_ID='data-anchor-extension-96064cc66aec4f5e9fc950f985ed0530';ROOT_SHA='fac5f7b420cf6666539a9c460affa20e48f7d01131634f4e4ac69331607db40b'
NATIVE_ID='07ffa5c434ce40fd9a1ef3e2306174da';NATIVE_SHA='f14e5ea533e528f16be1938e4da835ae7c86232cc7d23c6cd544ac9e61cbc59a'
PINS=['ebe1bf729c33e5ae118d0f4932c1e921c69bcdc1e169fef93f4a8c3d4503b38a','42d79f883cbbd6bcea034668a65b23dfcd5bd91348660d1706b370d654f19f4c','3dd37fed291cad91b299d548b8057fc187a4a7a409dd60a0c1202242ce985fa8','3960cb6999d27b57c852178adaf090122d99df125d4b6f164aaa482e1e179f01']
RAW_PROOF_SHA='02cfe1168354229678c1ed0b46eb0b7687719eb07429a307bc70153591d5fc7d'


class Audit(base.Preparation):
    def sealed_proofs(self):
        result={}
        for folder,seal_sha in [('read-domains','3e2e0f8e4e2b218c06ebf61bdc96297a869c661c40d2a584d7600891d0245675'),('resident-interface','87ac0e7664e62dfb32342a3fc6610646bb9de2782394043b116cd09ec63710c3'),('native','32ed45c29ec96708b83e3cb1bab97571e6143cd43a46775922e1d8863a8178de')]:
            p=self.workspace/SCOPE/folder;need(sha(self.read(p/'seal.json'))==seal_sha,'Final-producer-seal-pin-'+folder);seal=self.json(p/'seal.json');need(seal['passed']and(seal.get('sealed')or seal.get('scope_complete')),'Producer-terminal-scope-'+folder)
            members=seal.get('members',[])
            for x in members:
                raw=self.read(p/x['path']);need(len(raw)==x['bytes']and sha(raw)==x['sha256'],'All-sealed-producer-members-'+folder)
            for name,digest in seal.get('files',{}).items():need(sha(self.read(p/name))==digest,'All-sealed-producer-source-pins-'+folder)
            result[folder]=dict(seal_sha256=seal_sha,sealed_members=len(members)+len(seal.get('files',{})))
        proof=self.workspace/SCOPE/'read-domains/local-read-proof.json';need(sha(self.read(proof))==RAW_PROOF_SHA,'Final-raw-read-proof-pin');raw=self.json(proof)
        resident=self.json(self.workspace/SCOPE/'resident-interface/resident-review.json');need(not resident['original_resident_carrier_found']and not resident['actual_ROM_slot_values_proved']and not resident['ABI_replaced_with_candidate']and not resident['functions_retyped_or_providers_created'],'Resident-analysis-does-not-invent-carrier-ABI-or-provider')
        result['resident_limits']=dict(original_resident_carrier_found=False,actual_ROM_slot_values_proved=False,ABI_replaced=False,provider_created=False)
        return result,raw

    def plan_domains(self,plan):
        need(len(plan['sections'])==1 and (plan['sections'][0]['originalVA'],plan['sections'][0]['bytes'],plan['sections'][0]['kind'],plan['sections'][0]['alignment'])==(0x19ed8,432,'RO',1),'Exactly-one432-original-RO-fragment')
        need(plan['relocations']==[]and plan['expected_undefined_symbols']=={}and plan['relative32_expressions']==[]and plan['existing_code_views']==[]and plan['existing_data_anchors']==[],'No-dummy-relocations-dependencies-or-new-model-views')
        expected={0x19ed8:list(range(416)),0x1a018:list(range(16,112))};seen={}
        for x in plan['observed_readonly_domains']:
            need(x['originalVA']not in seen and x['read_width']==1 and x['read_PC']==0xcb32 and x['original_C_same_object_proved']is False,'One-exact-byte-domain-per-canonical-base');seen[x['originalVA']]=x['read_offsets']
        need(seen==expected,'Two-exact-first-read-offset-sets-not-unread-prefix')
        u=plan['physical_readonly_unions'];need(len(u)==1 and (u[0]['originalVA'],u[0]['end_exclusive'],u[0]['bytes'])==(0x19ed8,0x1a088,432)and u[0]['coverage']==[dict(section=plan['sections'][0]['name'],originalVA=0x19ed8,bytes=432,existing=False)]and u[0]['original_C_same_object_proved']is False,'Exact-observed-union-once-with-no-original-C-object-claim')
        need(plan['required_existing_readonly_storage']==[]and '__tsl9v4160_address_1a078'not in {x['name']for x in plan['defined_symbols']},'No-false-old-overlap-or-partial-third-provider')
        return seen

    def module_gate(self,e,plan):
        alloc={x['name']:dict(x,flags=2)for x in plan['sections']};defs={x['name']:x for x in plan['defined_symbols']};self.allocations(e,alloc);self.providers(e,defs,alloc)
        actual={s['name']for s in e.symbols if s['name']and s['binding']and s['index']!=0};need(actual==set(defs)and not e.und()and not e.relocations,'Exact-three-real-module-global-definitions-zero-UND-zero-RELA')
        for name in defs:need(e.symbol(name)['binding']==1 and e.symbol(name)['other']==0,'Every-carrier-and-view-default-raw-visibility')
        need(Counter(x['elf_type']for x in defs.values())==Counter({0:2,1:1}),'Two-canonical-NOTYPE0-and-one-OBJECT432-no-FUNC')

    def native_audit(self,plan):
        folder=self.workspace/SCOPE/'native';path=folder/'build'/NATIVE_ID/'verification.json';need(sha(self.read(path))==NATIVE_SHA,'Final-native-actual-receipt-pin');r=self.json(path)
        for name,digest in r['source_files'].items():need(sha(self.read(folder/name))==digest,'Frozen-native-source-and-script-pins')
        for name,digest in r['tools'].items():self.pin_file(name,digest)
        modes={}
        for mode in('c','cpp'):
            m=r['modes'][mode];e=self.elf(m['object']);need(sha(e.raw)==m['object_sha256'],'Native-module-actual-file-hash');self.module_gate(e,plan);partial=self.elf(m['partial']);w=self.elf(m['numeric_witness']);need(sha(partial.raw)==m['partial_sha256']and sha(w.raw)==m['numeric_witness_sha256'],'Native-partial-and-witness-actual-file-hashes');modes[mode]=dict(module_sha256=sha(e.raw),partial_sha256=sha(partial.raw),witness_sha256=sha(w.raw),standalone_UND=0)
        need(modes['c']==modes['cpp'],'Native-C-CPP-actual-object-partial-witness-equality')
        fixtures=[];groups=Counter()
        for x in r['actual_negative_fixtures']:
            raw=self.read(x['path']);need(len(raw)==x['bytes']and sha(raw)==x['sha256'],'Every-negative-path-hash-and-byte-count-readback');reason=None;kind=x['kind']
            try:
                if kind.startswith('raw_reader_'):
                    pc=x['PC'];width=4 if int.from_bytes(self.raw[pc-0x8000:pc-0x8000+2],'little')&3==3 else 2;need(raw[pc-0x8000:pc-0x8000+width]==self.raw[pc-0x8000:pc-0x8000+width],'Raw-guard-scale-or-width-field-mutation-rejected-without-outer-hash-gate')
                elif kind=='secondary_read_domain_wrongly_includes0_to15':self.plan_domains(json.loads(raw))
                else:self.module_gate(self.elf(x['path']),plan)
            except ValueError as error:reason=str(error)
            need(reason is not None,'Every-actual-countercase-independently-rejected')
            group='cpp'if kind.startswith('cpp-')else'c'if kind.startswith('c-')or x.get('source_language')=='C11'else'common';groups[group]+=1;fixtures.append(dict(kind=kind,path=x['path'],sha256=sha(raw),independent_rejection=reason))
        need(groups==Counter(c=16,cpp=15,common=6)and len(fixtures)==37,'Actual-thirtyseven-negatives-C16-CPP15-common6')
        return dict(receipt=str(path),receipt_sha256=NATIVE_SHA,modes=modes,negative_groups=dict(groups),actual_negative_count=len(fixtures),fixtures=fixtures,producer_executed=False)

    def ingress(self,e,w,alloc,addresses,snapshot,analysis):
        protected={x['PC']for x in analysis['critical_fields']};rows=snapshot['rows']
        for x in analysis['critical_fields']:need(rows[x['PC']].hex()==x['raw_hex'],'Current599-actual-critical-read-field-equals-independent-source')
        direct=[x for x in snapshot['direct_edges']if x['target']in protected and x['sourcePC']not in protected];need(not direct,'Current599-no-direct-local-read-guard-bypass');linear=[]
        for pc,raw in rows.items():
            if pc in protected or pc+len(raw)not in protected:continue
            word=int.from_bytes(raw,'little');d=helper.direct(pc,len(raw),word);j=helper.indirect(pc,len(raw),word);call=d and((len(raw)==4 and word&127==0x6f and(word>>7)&31!=0)or(len(raw)==2 and word&0xe003==0x2001))
            if(d is None and j is None)or(d and d[0]in(16,44))or call or(j and j['kind']=='indirect-call'):linear.append(dict(sourcePC=pc,target=pc+len(raw),raw_hex=raw.hex()))
        need(linear==[dict(sourcePC=0xcaf6,target=0xcafa,raw_hex='e38a07ea')],'Current599-only-normal-external-conditional-continuation')
        own=[]
        for r in e.relocations:
            target=self.normalize(e,r,alloc,addresses)
            if r['type']in(16,17,44,45)or target not in protected:continue
            need(r['type']==24 and target in(0xcb26,0xcc4a)and r['symbol']['index']not in(0,helper.SHN_ABS)and e.sections[r['symbol']['index']]['name']==r['section']and r['offset']==r['symbol']['value']+4,'Current599-interior-reference-only-own-LOW-anchor');own.append(dict(section=r['section'],offset=r['offset'],target=target,type=r['type']))
        need(len(own)==2 and not any(x['target_originalVA']+x['target_addend']in protected for x in self.expressions),'Current599-all534-relative-targets-and-two-own-anchors')
        postraw={0xcc38:'a301f400',0xcc3c:'a5b3',0xc9a4:'2285',0xc9a6:'ef602006',0x12a08:'7971',0x12a0a:'22d4',0x12a0c:'06d6',0x12a0e:'2a84',0x12a10:'ef50aff9',0x81aa:'03c5710a',0x81ae:'8280',0x12a14:'11e5',0x12a16:'03570400',0x12a20:'0145',0x12a22:'ef50cfff',0x821e:'93874105',0x8222:'9c43',0x8224:'03c74700'}
        need(all(rows[pc].hex()==raw for pc,raw in postraw.items()),'Secondary-base-a4-live-continuation-current-raw-path-complete-before-kill')
        for pc,rd,rs1,f3 in((0x81aa,10,3,4),(0x12a16,14,8,5),(0x8224,14,15,4)):
            word=int.from_bytes(rows[pc],'little');need(word&127==3 and(word>>7)&31==rd and(word>>15)&31==rs1 and(word>>12)&7==f3,'Raw-load-only-known-register-use-and-base-kill-not-ABI-clobber-assumption')
        need(helper.direct(0x12a10,4,int.from_bytes(rows[0x12a10],'little'))==(17,0x81aa)and helper.direct(0x12a14,2,int.from_bytes(rows[0x12a14],'little'))==(44,0x12a20)and helper.direct(0x12a22,4,int.from_bytes(rows[0x12a22],'little'))==(17,0x821e),'Known-branch-alternatives-each-kill-secondary-base-before-opaque-callee')
        oldcontract=self.json(self.workspace/'apk-analysis/tsl9-v4160-data-anchor-2026-10-20/consumer-proof/contract.json');selfedges=oldcontract['current_known_ingress']['self_PC_computed_edges'];need(len(selfedges)==32 and not any(x['target']in protected for x in selfedges),'Current599-32-known-self-PC-targets-avoid-normalizers')
        anchor_refs=[r for r in e.relocations if self.normalize(e,r,alloc,addresses)==0x1ab58];need(len(anchor_refs)==1 and anchor_refs[0]['type']==23 and alloc[anchor_refs[0]['section']]['originalVA']+anchor_refs[0]['offset']==0xf9fa,'Current599-base-HI-remains-one-atF9FA')
        oldguard={}
        for name,start,end in(('1AB58',0xf9ec,0xfa24),('10630',0x10630,0x1069e)):
            entry=[x for x in snapshot['direct_edges']if start<=x['target']<end and not start<=x['sourcePC']<end];need(all(x['target']==start for x in entry),'Current599-no-old-guard-direct-interior-bypass')
            fall=[]
            for pc,raw in rows.items():
                if not start<=pc<end and start<pc+len(raw)<end and helper.direct(pc,len(raw),int.from_bytes(raw,'little'))is None and helper.indirect(pc,len(raw),int.from_bytes(raw,'little'))is None:fall.append(pc)
            need(not fall and not any(start<x['target_originalVA']+x['target_addend']<end for x in self.expressions)and not any(start<x['target']<end for x in selfedges),'Current599-no-known-linear-relative-self-PC-old-guard-bypass')
            pointers=[];normal_entry_materializations=[]
            for r in e.relocations:
                target=self.normalize(e,r,alloc,addresses)
                if r['type']not in(16,17,44,45)and start<=target<end:
                    if target==start:
                        source=alloc[r['section']]['originalVA']+r['offset'];need((source,r['type'],target,r['symbol']['name'])==(0x107aa,23,0x10630,'__tsl9v4160_address_10630'),'Only-exact-retained-107AA-normal-entry-callback-HI-materialization');normal_entry_materializations.append(dict(sourcePC=source,type=r['type'],target=target));continue
                    need(r['type']in(24,25)and target in rows and int.from_bytes(rows[target],'little')&127==0x17,'Current599-old-guard-interior-reference-only-own-HI-anchor');pointers.append(dict(type=r['type'],target=target,section=r['section'],offset=r['offset']))
            oldguard[name]=dict(normal_entry=start,external_direct_entries=entry,normal_entry_materializations=normal_entry_materializations,own_LOW_anchors=pointers,known_guard_bypass=[])
        common=dict(passed=True,integrated_object_sha256=sha(e.raw),numeric_witness_sha256=sha(w.raw),allocation_sections=len(alloc),captured_code_sections=sum(x['kind']=='code'for x in alloc.values()),captured_instructions=len(rows),actual_RELA_count=len(e.relocations),known_relative_targets_checked=len(self.expressions),known_self_PC_edges_checked=len(selfedges),known_guard_bypass=[],limits=['Only current-known direct/linear/materialized/finite/self-PC edges are proved.','Arbitrary dynamic/opaque entries, raw unrecognized pointers, runtime mutation, physical aliases and IRQ/ABI remain unknown.'])
        local=dict(common,source_proof_sha256=RAW_PROOF_SHA,read_domains=analysis['read_domains'],physical_union=dict(originalVA=0x19ed8,end_exclusive=0x1a088,bytes=432,existing_bytes=0,new_bytes=432,canonical_offsets=[0,320],original_C_same_object_proved=False),external_direct_entries=direct,external_sequential_entries=linear,own_LOW_anchors=own,postread_secondary_base_liveness=dict(raw_fields=postraw,known_base_kill_PC=[0x12a16,0x8224],ABI_clobber_assumed=False))
        anchor=dict(common,actual_canonical_base_HI_refs=len(anchor_refs),actual_base_HI_PC=0xf9fa,old_guard_regions=oldguard)
        return local,anchor

    def run(self):
        baseline=super().run();proofseals,rawproof=self.sealed_proofs();analysis=domains.analyze(self.workspace);path=self.project/'build'/ROOT_ID/'verification.json';need(sha(self.read(path))==ROOT_SHA,'Final-ROOT-actual-receipt-pin');self.chain(path);r=self.json(path);spec=self.json(self.project/'evidence/data-contracts-integration.json');oldspec=self.json(self.project/'evidence/materialized-callbacks-integration.json');m=spec['modules'][-1]
        need(spec['modules'][:-1]==oldspec['modules']and [m[k]for k in('source_sha256','header_sha256','plan_sha256','cfg_sha256')]==PINS,'Only-one-new-module-and-four-immutable-source-pins')
        plan=self.json(self.project/m['plan']);cfg=self.json(self.project/m['cfg_evidence']);self.plan_domains(plan)
        for x in cfg['evidence_pins']:need(sha(self.read(x['path']))==x['sha256'],'Native-CFG-binds-frozen-raw-proof-and-checker')
        native=self.native_audit(plan);previous=self.json(self.workspace/base.RECEIPT);alloc=r['allocations'];added={x['name']:dict(x,flags=2)for x in plan['sections']};defs={x['name']:x for x in plan['defined_symbols']};need(set(alloc)-set(previous['allocations'])==set(added)and all(alloc[n]==x for n,x in previous['allocations'].items()),'All598-allocation-records-retained-plus-only-one432RO')
        need(all(r['new_providers'][n]==x for n,x in previous['new_providers'].items())and set(r['new_providers'])-set(previous['new_providers'])==set(defs)and r['existing_code_views']==previous['existing_code_views']and r['existing_data_anchors']==previous['existing_data_anchors'],'All623-providers-and-views-anchor-plus-exact-three-defined-roles')
        addresses=dict(spec['expected_undefined_symbols']);addresses.update({n:x['originalVA']for key in('new_providers','existing_code_views','existing_data_anchors')for n,x in r[key].items()});modes={};certs={};anchors={}
        for mode in('c','cpp'):
            meta=r['modes'][mode];folder=path.parent/mode;e=self.elf(meta['integrated_object']);w=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=self.current_objects[mode];need(sha(e.raw)==meta['integrated_sha256']and sha(w.raw)==meta['numeric_witness_sha256'],'Final-ROOT-artifact-readback-pins')
            identities=self.preserve_prior(before,e);intervals=self.allocations(e,alloc);self.allocations(w,alloc,True);self.providers(e,r['new_providers'],alloc);self.providers(w,r['new_providers'],alloc,True);self.relative(e,alloc,addresses);self.anchor(e);self.anchor(w,True);self.code_views(e,r['existing_code_views'],alloc,before);self.ram(e,meta['RAM_views'],alloc);need(meta['RAM_views']==previous['modes'][mode]['RAM_views'],'All27-RAM-views-unchanged')
            callback=self.json(self.project/'evidence/callback-bodies-integration.json');contracts=[]
            for oldmodule in callback['modules']:contracts+=self.json(self.project/oldmodule['plan']).get('fixed_layout_fallthrough_contracts',[])
            self.fixed_layout(e,w,alloc,contracts)
            oldcounter=self.canonical(before,alloc,addresses);now=self.canonical(e,alloc,addresses);need(now==oldcounter and sum(now.values())==6672,'Full6672-old-semantic-Counter-identical-zero-new-RELA')
            snapshot=self.control_snapshot(e,alloc,addresses,before);need(snapshot['rows']==self.snapshot['rows'],'All-current-code-instructions-unchanged-no-new-executable-storage');local,anchor=self.ingress(e,w,alloc,addresses,snapshot,analysis);certs[mode]=local;anchors[mode]=anchor
            for x in defs.values():
                s=e.symbol(x['name']);need(s['binding']==1 and s['other']==0,'Three-new-canonical-carrier-symbols-raw-bind-visibility')
            for name in e.und():
                oldsym=before.symbol(name);newsym=e.symbol(name);need((newsym['type'],newsym['size'],newsym['binding'],newsym['other'])==(oldsym['type'],oldsym['size'],oldsym['binding'],oldsym['other']),'Remaining-UND-type-size-binding-other-retained')
            need(e.und()==set(spec['expected_undefined_symbols'])and len(e.und())==len(set(spec['expected_undefined_symbols'].values()))==23 and '__tsl9v4160_address_1a078'in e.und(),'Exact23-frontier-retains-unavailable-third-domain')
            roles=Counter()
            for name in e.und():
                ts={x['type']for x in e.relocations if x['symbol']['name']==name};need(ts,'Every-UND-actually-used');d=bool(ts&{16,17,44,45});roles['ROM'if name=='__tsl9v4160_rom_entry'else'mixed'if d and 23 in ts else'direct_only'if d else'materialized_only']+=1
            need(roles==Counter(materialized_only=22,ROM=1),'Actual-final-reference-roles-not-prefix-guesses');log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists()and {n.decode()for n in re.findall(rb'undefined symbol: (\w+)',log)}==e.und(),'Exact23-strict-fatal-no-ELF')
            globals_=[s for s in e.symbols if s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2];locals_=[s for s in e.symbols if not s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2];ind=Counter(x['kind']for x in snapshot['indirect_transfers'])
            modes[mode]=dict(object_sha256=sha(e.raw),witness_sha256=sha(w.raw),old_identity_preservation=identities,allocation_sections=len(alloc),file_backed_sections=len(intervals),allocated_globals=len(globals_),allocated_full_locals=len(locals_),allocated_named_locals=sum(bool(s['name'])for s in locals_),allocated_unnamed_SECTION_locals=sum(not s['name']and s['type']==3 for s in locals_),semantic_RELA=sum(now.values()),old_semantic_RELA=sum(oldcounter.values()),new_semantic_RELA=0,indirect_counts=dict(ind),undefined_roles=dict(roles),strict_no_ELF=True)
        need(modes['c']==modes['cpp']and certs['c']==certs['cpp']and anchors['c']==anchors['cpp'],'C-CPP-full-artifact-metadata-and-ingress-equality');c=modes['c'];ind=c['indirect_counts']
        counts=dict(allocation_sections=len(alloc),file_backed_sections=c['file_backed_sections'],code_bytes=sum(x['bytes']for x in alloc.values()if x['kind']=='code'),RO_bytes=sum(x['bytes']for x in alloc.values()if x['kind']=='RO'),allocated_global_symbols=c['allocated_globals'],allocated_local_symbols=c['allocated_full_locals'],allocated_named_local_symbols=c['allocated_named_locals'],allocated_unnamed_SECTION_symbols=c['allocated_unnamed_SECTION_locals'],old_semantic_relocations=c['old_semantic_RELA'],new_semantic_relocations=0,semantic_relocations=c['semantic_RELA'],module_providers=len(r['new_providers']),existing_code_views=len(r['existing_code_views']),existing_data_anchors=len(r['existing_data_anchors']),data_anchor_storage_bytes=0,RAM_views=27,RAM_NOBITS_bytes=35160,relative32_expressions=len(self.expressions),known_local_computed_dispatch_sites=16,indirect_call_sites=ind['indirect-call'],indirect_tail_sites=ind['non-return-indirect-jump'],return_sites=ind['return-via-ra'],undefined_symbols=23,undefined_roles=c['undefined_roles'],new_code_bytes=0,new_RO_bytes=432,new_module_providers=3,native_actual_negative_cases=native['actual_negative_count'])
        docs=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/DATA-CONTRACTS.md']+[str(SCOPE/x).replace('\\','/')for x in('README.md','NEXT-WORK.md','native/README.md','read-domains/README.md','resident-interface/README.md')];docpins={n:sha(self.read(self.workspace/n))for n in docs};helperpins={n:sha(self.read(self.workspace/n))for n in('scripts/stage-v4160-data-contracts.py','scripts/deliver-v4160-data-contracts.py')}
        return dict(schema='ID2966-independent-data-contracts-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=ROOT_SHA,baseline_receipt=str(self.workspace/base.RECEIPT),baseline_receipt_sha256=base.RECEIPT_SHA,counts=counts,modes=modes,current_anchor_ingress=anchors['c'],local_read_domains=certs['c'],sealed_source_proofs=proofseals,standalone_native_review=native,reviewed_document_hashes=docpins,reviewed_delivery_helper_hashes=helperpins,inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['Two bounded normal-entry read domains are supplied; no original whole C object/ABI/physical memory claim.','1A078 remains unresolved despite16B incidental overlap;1024/512/4096-byte unavailable domains remain missing.','Resident candidates do not provide original resident bytes, ROM slot values or ABI.','Arbitrary dynamic/opaque inputs, aliases, IRQ, physical hardware and OTA remain unknown.'],target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workspace',type=Path,default=base.W);g=parser.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=parser.parse_args();need(a.workspace.is_absolute()and a.workspace.is_dir(),'Existing-explicit-workspace')
    if a.write:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-scope-write')
    r=Audit(a.workspace.resolve()).run();raw=(json.dumps(r,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    if a.write:(HERE/'review.json').write_bytes(raw)
    else:
        need((HERE/'review.json').read_bytes()==raw,'Native-readonly-byte-exact-final-review');seal=json.loads((HERE/'final-audit.json').read_bytes());need(seal['passed']and seal['sealed']and seal['review_sha256']==sha(raw),'Final-sealed-review-identity')
        for x in seal['members']:
            body=(HERE/x['path']).read_bytes();need(len(body)==x['bytes']and sha(body)==x['sha256'],'All-sealed-transitive-parser-members')
    print(json.dumps(dict(passed=True,readonly_byte_exact=bool(a.check),receipt=r['receipt'],receipt_sha256=ROOT_SHA,review_sha256=sha(raw),counts=r['counts']),sort_keys=True))

if __name__=='__main__':
    try:main()
    except Exception as error:print(json.dumps(dict(passed=False,error_class=type(error).__name__,code=str(error))));raise SystemExit(1)
