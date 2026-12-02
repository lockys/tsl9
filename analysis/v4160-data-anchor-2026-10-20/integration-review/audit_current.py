"""Independent data-anchor ELF/raw audit. --check is read-only and byte-exact."""
import argparse
import ast
import importlib.util
import json
import re
import struct
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent

def local_module(name,filename):
    spec=importlib.util.spec_from_file_location(name,HERE/filename);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

prep=local_module('anchor_review_preparation','inspect.py')
consumer=local_module('anchor_review_consumer','consumer_review.py')
need,sha=prep.need,prep.sha
SCOPE=Path('apk-analysis/tsl9-v4160-data-anchor-2026-10-20')
ANCHOR='__tsl9v4160_address_1ab58'
OWNER='.rodata.tsl9v4160.readonly_view_1ab50'
FRAGMENT='.rodata.tsl9v4160.data_fragment_1ab59'
OBJECT='__tsl9v4160_observed_fragment_1ab59'
ENTRY_SHA='53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe'
PINS=['92d6d3c50c9fe2861d6b1d8d951c30e251d968e691caf6cbd353eeb71994e04c','73dbbb0c895647d856dc1ec17dcf5c9e3180e167119316c7aefa465e428eee1a','61bc898c161be16b6b85a1b71c24a38f6d5c1b5d4e4a01c313842e3c77640da6','bf267f9cba5521af7c245ec130f8845afb5c087f0ca15d80d80a1e44f580ddc4']
ROOT_ID='data-anchor-extension-62eb9a5b02134b3e98aed253d3c82cc6'
ROOT_SHA='7a679a95e4a07e12d3a72e1b1a363780801940d517c621774f843bd7eda3b4dc'
NATIVE_ID='ed5c9ae777274367a21290f257f8085e'
NATIVE_SHA='d16b79f588d0f1ad7335760e8b765805a21cf64401ed96d2a0f19ed44101f1f7'


class Audit(prep.Preparation):
    def engine_audit(self):
        old=ast.parse(self.read(self.project/'verify-table-extension.py').decode());raw=self.read(self.project/'verify-data-anchor-extension.py');need(sha(raw)==ENTRY_SHA,'Final-entry-source-pin');new=ast.parse(raw.decode())
        def norm(node):
            tree=ast.parse(ast.unparse(node))
            for n in ast.walk(tree):
                if isinstance(n,ast.Constant) and n.value in ('ID2966-native-table-extension-spec-v1','ID2966-native-data-anchor-extension-spec-v1'):n.value='EXPLICIT_REVIEWED_SCHEMA_CHANGE'
            return ast.dump(tree,include_attributes=False)
        def guards(t):return Counter(norm(n) for n in ast.walk(t) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='need')
        a,b=guards(old),guards(new);need(sum(a.values())==92 and not(a-b),'All-original92-need-guards-preserved-only-schema-literal-normalized')
        def nested(t):return {n.name:n for n in next(n for n in t.body if isinstance(n,ast.FunctionDef) and n.name=='main').body if isinstance(n,ast.FunctionDef)}
        x,y=nested(old),nested(new);unchanged=[k for k,v in x.items() if k in y and norm(v)==norm(y[k])];need(len(unchanged)==8,'Eight-complete-old-nested-helpers-unchanged')
        pos=0
        for statement in x['inspect_module'].body:
            while pos<len(y['inspect_module'].body) and norm(statement)!=norm(y['inspect_module'].body[pos]):pos+=1
            need(pos<len(y['inspect_module'].body),'Complete-original-inspect-module-statement-subsequence');pos+=1
        return dict(parent_sha256='20241839b9a419514087efa2d41d3786190d6b5b9356a92570bfe85c0567aabd',entry_sha256=sha(raw),original_need_guards=sum(a.values()),current_need_guards=sum(b.values()),unchanged_nested_helpers=unchanged,whole_old_inspect_module_sequence_preserved=True,producer_or_compiler_executed=False)

    def plan_gate(self,plan):
        need(len(plan['sections'])==len(plan['defined_symbols'])==len(plan['existing_data_anchors'])==1,'Exactly-one-new-RO-and-one-separate-anchor')
        s=plan['sections'][0];d=plan['defined_symbols'][0];a=plan['existing_data_anchors'][0]
        need((s['name'],s['originalVA'],s['bytes'],s['kind'],s['alignment'])==(FRAGMENT,0x1ab59,7,'RO',1),'Exact-observed7B-carrier-no-byte0')
        need((d['name'],d['section'],d['originalVA'],d['elf_type'],d['size'])==(OBJECT,FRAGMENT,0x1ab59,1,7),'Only-new-OBJECT7-provider')
        need((a['name'],a['section'],a['originalVA'],a['offset'],a['elf_type'],a['size'],a['bind'],a['visibility'])==(ANCHOR,OWNER,0x1ab58,8,0,0,1,0),'Independent-typed-anchor-at-old-RO-end')
        need(not plan['relocations'] and not plan['expected_undefined_symbols'] and not plan['relative32_expressions'] and not plan['existing_code_views'],'No-dummy-RELA-UND-table-or-codeview')

    def module_gate(self,elf,plan):
        self.plan_gate(plan);a={FRAGMENT:dict(plan['sections'][0],flags=2)};self.allocations(elf,a);self.providers(elf,{OBJECT:plan['defined_symbols'][0]},a)
        need(elf.kind==1 and not elf.relocations and not elf.und(),'Actual-dependency-free-seven-byte-object')
        defs=[s for s in elf.symbols if s['name'] and s['binding'] and s['index']!=0]
        need(len(defs)==1 and defs[0]['name']==OBJECT and defs[0]['binding']==1 and defs[0]['other']==0 and elf.bysection[FRAGMENT]['align']==1,'No-hidden-anchor-ABS-or-provider-in-module')

    def anchor_gate(self,elf,linked=False):
        owner=elf.bysection[OWNER];frag=elf.bysection[FRAGMENT];sym=elf.symbol(ANCHOR)
        need((sym['index'],sym['type'],sym['size'],sym['value'],sym['binding'],sym['other'])==(owner['index'],0,0,0x1ab58 if linked else 8,1,0),'Real-old-section-end-GLOBAL-NOTYPE0-default-visibility-never-ABS')
        need((owner['type'],owner['flags'],owner['size'])==(1,2,8) and sha(owner['data'])=='c2a92efc4e6f1e319b443361f44ca5c728dc937d8ebda2bb8cd141a7a9f6a770','Exact-original-old-RO8-owner')
        need((frag['type'],frag['flags'],frag['size'],frag['align'])==(1,2,7,1) and sha(frag['data'])=='98f23e6f512b89f9be02a70581aff579a76ac9d9422e2ec397319e9ea096b185','Exact-observed-seven-byte-fragment')
        obj=elf.symbol(OBJECT)
        need((obj['index'],obj['type'],obj['size'],obj['value'],obj['binding'],obj['other'])==(frag['index'],1,7,0x1ab59 if linked else 0,1,0),'Actual-observed-OBJECT7-global-default-visibility-in-own-carrier')
        for name,t,z in [('__tsl9v4160_readonly_view_1ab50',1,8),('__tsl9v4160_address_1ab50',0,0)]:
            s=elf.symbol(name);need((s['index'],s['type'],s['size'],s['value'],s['binding'],s['other'])==(owner['index'],t,z,0x1ab50 if linked else 0,1,0),'Original-owner-OBJECT-and-address-view-remain-exact')
        if linked:
            need(owner['address']==0x1ab50 and frag['address']==0x1ab59,'Exact-original-numeric-witness-placement')
            need(not any(s['flags']&2 and s['address']<=0x1ab58<s['address']+s['size'] for s in elf.sections),'No-allocated-witness-section-for-base-byte0')

    def proof_gate(self,candidate,good):
        fields=('local_consumer','actual_canonical_references','all_actual_numeric_base_references','current_known_ingress','data_anchor_contract','observed_fragment','pointer_liveness_sinks')
        need(all(candidate[k]==good[k] for k in fields),'Consumer-ledger-CFG-domain-guard-ingress-and-sink-fields-match-independently-checked-evidence')

    def native_audit(self,plan,proof):
        base=self.workspace/SCOPE/'native';path=base/'build'/NATIVE_ID/'verification.json';need(sha(self.read(path))==NATIVE_SHA,'Final-native-receipt-pin');row=self.json(path)
        for n,d in row['source_files'].items():need(sha(self.read(self.workspace/SCOPE/Path(n)))==d,'Every-final-native-input-pin')
        for n,d in row['tools'].items():self.pin_file(n,d)
        modes={};fixtures=[]
        for mode in('c','cpp'):
            m=row['modes'][mode];unit=self.elf(m['object']);partial=self.elf(m['partial_object']);witness=self.elf(m['numeric_witness'])
            need(sha(unit.raw)==m['object_sha256'] and sha(partial.raw)==m['partial_sha256'] and sha(witness.raw)==m['numeric_witness_sha256'],'Reopened-native-actual-artifact-hashes')
            self.module_gate(unit,plan);self.anchor_gate(partial);self.anchor_gate(witness,True)
            for record in m['actual_anchor_countercases']:
                bad=self.elf(record['path']);need(sha(bad.raw)==record['sha256'],'Actual-typed-anchor-negative-hash');reason=None
                try:self.anchor_gate(bad,record['linked'])
                except ValueError as e:reason=str(e)
                need(reason is not None,'Every-actual-anchor-negative-independently-rejected')
                for field,target in [('original_symbol',witness if record['linked'] else partial),('mutated_symbol',bad)]:
                    for k,v in record[field].items():need(target.symbol(ANCHOR)['binding' if k=='bind' else k]==v,'Actual-anchor-negative-symbol-metadata-exact')
                if record['kind']=='wrong_visibility':
                    original=witness if record['linked'] else partial;s=original.symbol(ANCHOR);expected=bytearray(original.raw);expected[s['record_offset']+13]=2;need(bad.raw==expected,'Visibility-only-real-SYMTAB-mutation')
                fixtures.append(dict(path=record['path'],sha256=sha(bad.raw),kind=record['kind'],linked=record['linked'],independent_rejection=reason))
            log=self.read(path.parent/mode/'strict-still-incomplete.log');need(not(path.parent/mode/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==set(m['remaining_UND']),'Native-partial-strict-exact60-missing-no-ELF')
            modes[mode]=dict(object_sha256=sha(unit.raw),partial_sha256=sha(partial.raw),numeric_witness_sha256=sha(witness.raw),module_RELA=len(unit.relocations),module_UND=len(unit.und()),anchor_negative_cases=len(m['actual_anchor_countercases']),strict_no_ELF=True)
        goodbase=self.elf(self.baseline['modes']['c']['integrated_object']);basecounter=self.canonical(goodbase,self.baseline['allocations'],self.addresses)
        for record in row['proof_and_module_countercases']:
            path_=Path(record['path']);raw=self.read(path_);need(len(raw)==record['bytes'] and sha(raw)==record['sha256'],'Actual-proof-module-negative-file-and-hash');reason=None;kind=record['kind']
            try:
                if path_.suffix=='.json':
                    candidate=json.loads(raw)
                    if '-wrong-fragment-position-' in kind:self.plan_gate(candidate)
                    else:self.proof_gate(candidate,proof)
                elif path_.suffix=='.raw-diagnostic':
                    rows={pc:raw[pc-0x8000:pc-0x8000+len(data)] for pc,data in self.base_snapshot['rows'].items()};consumer.predicate(rows)
                elif kind in('missing_HI_RELA','known_control_RELA_bypass'):
                    bad=self.elf(path_);need(self.canonical(bad,self.baseline['allocations'],self.addresses)==basecounter,'Exact-old-consumer-HI-and-raw-direct-semantic-RELA-Counter')
                elif '-actual-fragment-position-' in kind:self.anchor_gate(self.elf(path_),True)
                else:self.module_gate(self.elf(path_),plan)
            except (ValueError,KeyError) as e:reason=str(e)
            need(reason is not None,'Every-actual-proof-module-negative-independently-rejected')
            fixtures.append(dict(path=str(path_),sha256=sha(raw),kind=kind,independent_rejection=reason))
        need(len(fixtures)==47 and modes['c']==modes['cpp'],'Exactly47-final-actual-negatives-and-C-CPP-equality')
        return dict(receipt=str(path),receipt_sha256=NATIVE_SHA,modes=modes,actual_negative_count=len(fixtures),fixtures=fixtures,producer_or_compiler_executed=False)

    def run(self):
        preparation=super().run();consumer_precheck=consumer.run(self.workspace)
        self.baseline=self.json(self.workspace/prep.BASELINE);baseline_spec=self.json(self.project/'evidence/callback-bodies-integration.json');self.spec=baseline_spec;self.plan=self.json(self.project/baseline_spec['modules'][-1]['plan'])
        self.addresses=dict(baseline_spec['expected_undefined_symbols']);self.addresses.update({n:p['originalVA'] for n,p in self.baseline['new_providers'].items()});self.addresses.update({n:p['originalVA'] for n,p in self.baseline['existing_code_views'].items()})
        baseline_c=self.elf(self.baseline['modes']['c']['integrated_object']);self.base_snapshot=self.control_snapshot(baseline_c,self.baseline['allocations'],self.addresses,self.retained['objects']['c'])
        path=self.project/'build'/ROOT_ID/'verification.json';need(sha(self.read(path))==ROOT_SHA,'Final-ROOT-fresh-receipt-pin');self.chain(path);row=self.json(path);spec=self.json(self.project/'evidence/data-anchor-integration.json')
        need((spec['schema'],spec['baseline_entry'],spec['baseline_spec'],spec['baseline_schema'])==('ID2966-native-data-anchor-extension-spec-v1','verify-table-extension.py','evidence/callback-bodies-integration.json','ID2966-native-table-extension-v1'),'New-entry-complete-fresh-callback-baseline-interface')
        need(len(spec['modules'])==1 and len(spec['required_providers'])==1 and set(spec['required_inherited_providers'])==set(self.baseline['new_providers']) and set(spec['required_inherited_code_views'])==set(self.baseline['existing_code_views']),'New1-versus-inherited539-providers-and2-codeviews-separate')
        need(spec['expected_relative32_expression_count']==0 and spec['expected_inherited_relative32_expression_count']==534 and not spec['required_code_views'],'New0-versus-inherited534-relative-expressions')
        fresh=self.json(row['baseline_receipt']);need(sha(self.read(row['baseline_receipt']))==row['baseline_receipt_sha256'] and fresh['allocations']==self.baseline['allocations'],'Fresh-replayed-complete-callback-baseline')
        for mode in('c','cpp'):need(fresh['modes'][mode]['integrated_sha256']==self.baseline['modes'][mode]['integrated_sha256'],'Fresh-baseline-byte-identical-to-authoritative-baseline')
        engine=self.engine_audit();m=spec['modules'][0];need([m[k] for k in('source_sha256','header_sha256','plan_sha256','cfg_sha256')]==PINS,'Final-four-native-core-pins')
        for k,d in [('source','source_sha256'),('header','header_sha256'),('plan','plan_sha256'),('cfg_evidence','cfg_sha256')]:need(sha(self.read(self.project/m[k]))==m[d],'Staged-final-core-hashes')
        plan=self.json(self.project/m['plan']);proof=self.json(self.project/m['cfg_evidence']);original=self.json(self.workspace/SCOPE/'consumer-proof/contract.json');need(all(proof[k]==v for k,v in original.items()),'Module-CFG-preserves-complete-sealed-consumer-contract')
        native=self.native_audit(plan,proof);alloc=row['allocations'];providers=row['new_providers'];views=row['existing_code_views'];anchors=row['existing_data_anchors']
        need({n:a for n,a in alloc.items() if n!=FRAGMENT}==self.baseline['allocations'] and set(alloc)-set(self.baseline['allocations'])=={FRAGMENT},'Only-new-seven-byte-physical-allocation')
        need(set(providers)-set(self.baseline['new_providers'])=={OBJECT} and all(providers[n]==a for n,a in self.baseline['new_providers'].items()),'All539-module-provider-identities-and-only-one-new-OBJECT')
        need(views==self.baseline['existing_code_views'] and set(anchors)=={ANCHOR} and ANCHOR not in providers and ANCHOR not in views,'Separate-existing-data-anchor-not-physical-provider-or-codeview')
        need(row['new_module_provider_count']==1 and row['inherited_module_provider_count']==539 and row['new_relative32_expression_count']==0 and row['inherited_relative32_expression_count']==row['relative32_expression_count']==534,'Report-new-inherited-composite-counts-consistent')
        need(len(spec['expected_undefined_symbols'])==len(set(spec['expected_undefined_symbols'].values()))==60,'Sixty-remaining-UND-identities-and-distinct-addresses')
        modes={}
        for mode in('c','cpp'):
            meta=row['modes'][mode];folder=path.parent/mode;elf=self.elf(meta['integrated_object']);witness=self.elf(folder/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(self.baseline['modes'][mode]['integrated_object'])
            need(sha(elf.raw)==meta['integrated_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256'],'Final-ROOT-actual-object-and-witness-hashes')
            preserved=self.preserve_prior(before,elf)
            for s in before.sections:
                if s['flags']&2:need(elf.bysection[s['name']]['align']==s['align'],'All-old-allocation-alignments-preserved')
            intervals=self.allocations(elf,alloc);self.allocations(witness,alloc,True);self.providers(elf,providers,alloc);self.providers(witness,providers,alloc,True);relative=self.relative(elf,alloc,self.addresses)
            need(len(relative)==534,'All534-pairs-have-exact-one-ADD-SUB-initial0-true-code-and-owner-table-providers')
            self.code_views(elf,views,alloc,before);self.code_views(witness,views,alloc,before,True);self.ram(elf,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True);need(meta['RAM_views']==self.baseline['modes'][mode]['RAM_views'],'Every27-RAM-view-retained')
            self.fixed_layout(elf,witness,alloc,self.retained['fixed_layout_contracts']);self.anchor_gate(elf);self.anchor_gate(witness,True)
            old=self.canonical(before,alloc,self.addresses);now=self.canonical(elf,alloc,self.addresses);need(old==now and sum(old.values())==6302,'Every-old6302-semantic-RELA-exact-multiset-no-new-records')
            snapshot=self.control_snapshot(elf,alloc,self.addresses,before);need(snapshot==self.base_snapshot,'All-current-code-and-known-raw-control-ingress-identical')
            hi=[r for r in elf.relocations if self.normalize(elf,r,alloc,self.addresses)==0x1ab58];need(len(hi)==1 and hi[0]['symbol']['name']==ANCHOR and hi[0]['symbol']['index']==elf.bysection[OWNER]['index'] and hi[0]['type']==23,'Actual-existing-HI-now-resolves-section-end-anchor-with-original-semantics')
            need(elf.und()==set(spec['expected_undefined_symbols'])==before.und()-{ANCHOR},'Exactly-one-original-UND-resolved-no-obligation-loss')
            roles=Counter()
            for n in elf.und():
                types={r['type'] for r in elf.relocations if r['symbol']['name']==n};need(types,'Each-named-remaining-UND-used');d=bool(types&{16,17,44,45});mat=23 in types;roles['ROM' if n=='__tsl9v4160_rom_entry' else 'mixed' if d and mat else 'direct_only' if d else 'materialized_only']+=1
            need(roles==Counter({'materialized_only':59,'ROM':1}),'Actual60-UND-use-roles')
            log=self.read(folder/'strict-final-link.log');need(not(folder/'strict-incomplete.elf').exists() and {n.decode() for n in re.findall(rb'undefined symbol: (\w+)',log)}==elf.und(),'Actual-strict-exact60-missing-and-no-ELF')
            root_negatives=[]
            for rec in meta['data_anchor_actual_countercases']:
                bad=self.elf(rec['path']);need(sha(bad.raw)==rec['sha256'],'ROOT-actual-anchor-negative-hash');reason=None
                try:self.anchor_gate(bad,rec['linked'])
                except ValueError as e:reason=str(e)
                need(reason is not None,'ROOT-actual-typed-anchor-negative-rejected');root_negatives.append(dict(kind=rec['kind'],path=rec['path'],sha256=sha(bad.raw),independent_rejection=reason))
            bad=self.elf(folder/'COUNTERCASE-ABS-provider.o');reason=None
            try:self.providers(bad,providers,alloc)
            except ValueError as e:reason=str(e)
            need(reason is not None and bad.symbol(OBJECT)['index']==prep.helper.SHN_ABS,'Actual-new-OBJECT-ABS-countercase-rejected')
            global_=[s for s in elf.symbols if s['binding'] and s['index'] not in(0,prep.helper.SHN_ABS) and elf.sections[s['index']]['flags']&2];local_=[s for s in elf.symbols if not s['binding'] and s['index'] not in(0,prep.helper.SHN_ABS) and elf.sections[s['index']]['flags']&2]
            ind=Counter(x['kind'] for x in snapshot['indirect_transfers']);padding=[];phoff=struct.unpack_from('<I',witness.raw,28)[0];phsize,phcount=struct.unpack_from('<HH',witness.raw,42)
            for i in range(phcount):
                typ,offset,va,pa,filesz,memsz,flags,alignment=struct.unpack_from('<8I',witness.raw,phoff+i*phsize)
                if typ==1 and va<=0x1ab58<va+filesz:padding.append(dict(segment=i,contains_gap_as_file_padding=True,padding_byte=witness.raw[offset+0x1ab58-va],original_firmware_value_claim=False))
            modes[mode]=dict(object_sha256=sha(elf.raw),numeric_witness_sha256=sha(witness.raw),old_preservation=preserved,old_semantic_RELA=sum(old.values()),new_semantic_RELA=sum((now-old).values()),total_semantic_RELA=sum(now.values()),allocations=len(alloc),file_backed_sections=len(intervals),code_bytes=sum(a['bytes'] for a in alloc.values() if a['kind']=='code'),RO_bytes=sum(a['bytes'] for a in alloc.values() if a['kind']=='RO'),allocated_globals=len(global_),allocated_full_locals=len(local_),allocated_named_locals=sum(bool(s['name']) for s in local_),allocated_unnamed_SECTION_locals=sum(not s['name'] and s['type']==3 for s in local_),relative_word_count=len(relative),relative_operand_records_checked=len(relative)*2,indirect_counts=dict(ind),undefined_roles=dict(roles),strict_no_ELF=True,anchor_actual_symbol={k:elf.symbol(ANCHOR)[k] for k in('name','value','type','size','binding','other')},base_byte0_allocated=False,base_byte0_LOAD_file_padding=padding,ROOT_negative_cases=root_negatives,ROOT_OBJECT_ABS_negative_sha256=sha(bad.raw),ROOT_OBJECT_ABS_negative_rejection=reason)
        comparable=lambda x:{k:v for k,v in x.items() if k not in('ROOT_negative_cases',)}
        need(comparable(modes['c'])==comparable(modes['cpp']),'C-CPP-final-artifacts-and-all-metadata-equal')
        c=modes['c'];ind=c['indirect_counts'];counts=dict(allocation_sections=c['allocations'],file_backed_sections=c['file_backed_sections'],code_bytes=c['code_bytes'],RO_bytes=c['RO_bytes'],allocated_file_bytes=c['code_bytes']+c['RO_bytes'],old_semantic_relocations=c['old_semantic_RELA'],new_semantic_relocations=c['new_semantic_RELA'],semantic_relocations=c['total_semantic_RELA'],allocated_global_symbols=c['allocated_globals'],allocated_local_symbols=c['allocated_full_locals'],allocated_named_local_symbols=c['allocated_named_locals'],allocated_unnamed_SECTION_symbols=c['allocated_unnamed_SECTION_locals'],new_module_providers=1,inherited_module_providers=539,module_providers=len(providers),existing_code_views=len(views),existing_data_anchors=len(anchors),data_anchor_storage_bytes=0,RAM_views=27,RAM_NOBITS_bytes=35160,new_relative32_expressions=0,inherited_relative32_expressions=534,relative32_expressions=534,indirect_call_sites=ind['indirect-call'],indirect_tail_sites=ind['non-return-indirect-jump'],return_sites=ind['return-via-ra'],known_local_computed_dispatch_sites=16,known_relative_dispatch_sites=14,self_PC_dispatch_sites=2,undefined_symbols=len(spec['expected_undefined_symbols']),undefined_roles=c['undefined_roles'],new_code_bytes=0,new_RO_bytes=7,native_actual_negative_cases=native['actual_negative_count'])
        docs=['experiments/tsl9-v4160-startup/README.md','experiments/tsl9-v4160-startup/DATA-ANCHOR.md']+[str(SCOPE/x).replace('\\','/') for x in('README.md','REPLAY-NOTES.md','NEXT-WORK.md','native/README.md','engine/README.md','consumer-proof/README.md')]
        document_hashes={p:sha(self.read(self.workspace/p)) for p in docs};need(len(document_hashes)==8,'All-eight-frozen-documents-reviewed')
        helper_hashes={p:sha(self.read(self.workspace/p)) for p in ('scripts/stage-v4160-data-anchor.py','scripts/deliver-v4160-data-anchor.py')}
        producer_seals={}
        for directory,digest in [('native','2bfc6174bd79d2805e83d0c5b164bfde92b3ccbe8e7682de2f8d14b37d8439e4'),('engine','fd2200c474a4d4ac614ecdb9e4fd2f44c129aa4ff81a506b68de82bbfc191dbb')]:
            base=self.workspace/SCOPE/directory;sealpath=base/'seal.json';sealraw=self.read(sealpath);need(sha(sealraw)==digest,'Final-producer-seal-identity');s=json.loads(sealraw);need(s['schema']=='ID2966-data-anchor-scope-seal-v1' and s['passed'] and s['scope_complete'],'Explicit-files-and-scope-complete-producer-seal-schema')
            for filename,filehash in s['files'].items():
                data=self.read(base/filename);need(sha(data)==filehash,'Every-frozen-producer-seal-file')
            producer_seals[directory]=dict(path=str(sealpath),sha256=sha(sealraw))
        return dict(schema='ID2966-independent-data-anchor-integration-review-v1',passed=True,blocking_findings=[],receipt=str(path),receipt_sha256=ROOT_SHA,counts=counts,modes=modes,baseline_receipt=str(self.workspace/prep.BASELINE),baseline_receipt_sha256=prep.BASELINE_SHA,fresh_callback_baseline_receipt=row['baseline_receipt'],fresh_callback_baseline_receipt_sha256=row['baseline_receipt_sha256'],engine_AST_review=engine,consumer_independent_precheck=consumer_precheck,standalone_native_review=native,reviewed_document_hashes=document_hashes,reviewed_delivery_helper_hashes=helper_hashes,producer_seals=producer_seals,inputs=sorted(self.inputs.values(),key=lambda x:x['path']),limits=['One-past numeric address anchor only; no original C shared-object provenance or allocated byte0.','Unallocated section gap may be present in ELF LOAD/file padding; no physical-unmapped claim.','Only represented current known ingress and finite domains; arbitrary dynamic callers, alias/IRQ/ROM/hardware/OTA remain unproved.','No producer/compiler/linker/target/emulator/network/hardware operation was performed by this reviewer.'],target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=prep.WORKSPACE);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();need(a.workspace.is_absolute() and a.workspace.is_dir(),'Existing-explicit-workspace')
    if a.write:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-scope-write')
    report=Audit(a.workspace.resolve()).run();raw=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
    if a.write:(HERE/'review.json').write_bytes(raw)
    else:
        need((HERE/'review.json').read_bytes()==raw,'Native-readonly-byte-exact-final-review')
        need((HERE/'final-audit.json').exists(),'Final-readonly-replay-requires-seal')
        seal=json.loads((HERE/'final-audit.json').read_bytes());need(seal['passed'] and seal['sealed'] and seal['review_sha256']==sha(raw),'Sealed-review-identity')
        for m in seal['members']:
            data=(HERE/m['path']).read_bytes();need(len(data)==m['bytes'] and sha(data)==m['sha256'],'All-sealed-transitive-checker-helper-members')
    print(json.dumps(dict(passed=True,readonly_byte_exact=bool(a.check),receipt=report['receipt'],receipt_sha256=report['receipt_sha256'],review_sha256=sha(raw),counts=report['counts']),sort_keys=True))


if __name__=='__main__':
    try:main()
    except Exception as e:print(json.dumps(dict(passed=False,error_class=type(e).__name__,code=str(e))));raise SystemExit(1)
