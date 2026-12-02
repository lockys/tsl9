"""Independent data-anchor baseline preparation. --check never writes."""
import argparse
import importlib.util
import json
import struct
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
loader=importlib.util.spec_from_file_location('data_anchor_baseline_helpers',HERE/'baseline_helper.py')
helper=importlib.util.module_from_spec(loader)
loader.loader.exec_module(helper)
need,sha=helper.need,helper.sha
SCOPE=Path('apk-analysis/tsl9-v4160-data-anchor-2026-10-20')
PRIOR=Path('apk-analysis/tsl9-v4160-callback-bodies-2026-10-20/integration-review')
PRIOR_REVIEW_SHA='282ea15f7d998939da3bdf08117b4126dcdaddb6107a4f2f051d0c963e54b9a5'
PRIOR_SEAL_SHA='cd3c544cbff27bd4f99824d468b5e9b30c74257b31bb4d9e5ab0ce86e4db52c3'
BASELINE=Path('experiments/tsl9-v4160-startup/build/table-extension-c0d5de329b174882b7261bdce816e4ab/verification.json')
BASELINE_SHA='d4317cde86dbfcb0d5d0822119c7a9d5d9767af9789e0559fe26e89396fb22e8'


class Preparation(helper.Review):
    def run(self):
        need(sha(self.read(HERE/'baseline_helper.py'))=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Copied-pure-helper-provenance')
        # Recompute the previous residual-stage foundation, including prior raw
        # reset exceptions, original source bytes, finite-domain pins and layout.
        foundation=self.baseline_contract(); old=self.retained
        folder=self.workspace/PRIOR
        need(sha(self.read(folder/'final-audit.json'))==PRIOR_SEAL_SHA,'Authority-callback-seal')
        seal=self.json(folder/'final-audit.json');need(seal['passed'] and seal['sealed'],'Authority-prior-terminal-state')
        for m in seal['members']:
            raw=self.read(folder/m['path']);need(len(raw)==m['bytes'] and sha(raw)==m['sha256'],'Every-prior-sealed-checker-helper-report-member')
        need(sha(self.read(folder/'review.json'))==PRIOR_REVIEW_SHA,'Authority-callback-review')
        report=self.json(folder/'review.json');need(report['passed'] and not report['blocking_findings'],'Authority-prior-review-passed')
        path=self.workspace/BASELINE;need(sha(self.read(path))==BASELINE_SHA and report['receipt']==str(path) and report['receipt_sha256']==BASELINE_SHA,'Authority-flat-baseline-receipt')
        self.chain(path);row=self.json(path);_,self.spec=self.spec_for(row);self.plan=self.json(self.project/self.spec['modules'][-1]['plan'])
        need(sha(self.read(self.project/'verify-table-extension.py'))=='20241839b9a419514087efa2d41d3786190d6b5b9356a92570bfe85c0567aabd','Frozen-old-table-entry-unchanged')
        expressions=[];contracts=[]
        for module in self.spec['modules']:
            plan=self.json(self.project/module['plan']);expressions.extend(plan.get('relative32_expressions',[]));contracts.extend(plan.get('fixed_layout_fallthrough_contracts',[]))
        need(expressions==old['relative_expressions'] and len(expressions)==534 and contracts==old['fixed_layout_contracts'] and len(contracts)==6,'All534-relative-and6-adjacency-identities-retained')
        self.expressions=expressions;alloc=row['allocations'];providers=row['new_providers'];views=row['existing_code_views']
        addresses=dict(self.spec['expected_undefined_symbols']);addresses.update({n:p['originalVA'] for n,p in providers.items()});addresses.update({n:p['originalVA'] for n,p in views.items()});addresses.update(old['addresses'])
        delta=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend']) for r in self.plan['relocations']);need(sum(delta.values())==44,'Callback-added-semantic-RELA-derived-from-plan')
        modes={}
        for mode in('c','cpp'):
            meta=row['modes'][mode];elf=self.elf(meta['integrated_object']);witness=self.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf')
            need(sha(elf.raw)==meta['integrated_sha256']==report['modes'][mode]['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256']==report['modes'][mode]['numeric_witness_sha256'],'Actual-baseline-artifact-hashes-crosschecked-sealed-review')
            preserved=self.preserve_candidate(mode,elf,witness,alloc,addresses,providers,views,expressions,delta)
            intervals=self.allocations(elf,alloc);self.allocations(witness,alloc,True);self.providers(elf,providers,alloc);self.providers(witness,providers,alloc,True);self.relative(elf,alloc,addresses)
            self.code_views(elf,views,alloc,old['objects'][mode]);self.code_views(witness,views,alloc,old['objects'][mode],True);self.ram(elf,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True)
            snapshot=self.control_snapshot(elf,alloc,addresses,old['objects'][mode]);ind=Counter(j['kind'] for j in snapshot['indirect_transfers']);now=self.canonical(elf,alloc,addresses)
            need(sum(now.values())==6302 and ind==Counter({'indirect-call':178,'non-return-indirect-jump':56,'return-via-ra':440}),'Fresh-baseline-actual-RELA-and-indirect-inventory')
            globals_=[s for s in elf.symbols if s['binding'] and s['index'] not in(0,helper.SHN_ABS) and elf.sections[s['index']]['flags']&2]
            locals_=[s for s in elf.symbols if not s['binding'] and s['index'] not in(0,helper.SHN_ABS) and elf.sections[s['index']]['flags']&2]
            roles=Counter()
            for name in elf.und():
                types={r['type'] for r in elf.relocations if r['symbol']['name']==name};need(types,'Each-baseline-named-UND-actually-used');d=bool(types&{16,17,44,45});m=23 in types
                roles['ROM' if name=='__tsl9v4160_rom_entry' else 'mixed' if d and m else 'direct_only' if d else 'materialized_only']+=1
            need(roles==Counter({'materialized_only':60,'ROM':1}),'Actual61-UND-use-roles')
            anchor=elf.symbol('__tsl9v4160_address_1ab58');need((anchor['index'],anchor['type'],anchor['size'],anchor['value'])==(0,0,0,0),'Baseline-1AB58-still-canonical-UND-NOTYPE0')
            carrier_name='.rodata.tsl9v4160.readonly_view_1ab50';carrier=elf.bysection[carrier_name];c=alloc[carrier_name]
            need(c['originalVA']==0x1ab50 and c['bytes']==8 and c['kind']=='RO' and carrier['flags']==2 and carrier['type']==1 and sha(carrier['data'])=='c2a92efc4e6f1e319b443361f44ca5c728dc937d8ebda2bb8cd141a7a9f6a770','Actual-old-RO8B-one-past-anchor-owner')
            need(not any(a['kind']!='RAM' and a['originalVA']<=0x1ab58<a['originalVA']+a['bytes'] for a in alloc.values()),'No-current-allocated-section-owns-anchor-byte')
            need(len(alloc)==549 and len(globals_)==673 and len(locals_)==3491 and len(providers)==539 and len(views)==2 and len(meta['RAM_views'])==27,'Actual-authoritative-storage-global-local-view-counts')
            modes[mode]=dict(object_sha256=sha(elf.raw),witness_sha256=sha(witness.raw),allocations=len(alloc),file_backed_sections=len(intervals),code_bytes=sum(a['bytes'] for a in alloc.values() if a['kind']=='code'),RO_bytes=sum(a['bytes'] for a in alloc.values() if a['kind']=='RO'),semantic_RELA=sum(now.values()),globals=len(globals_),full_locals=len(locals_),named_locals=sum(bool(s['name']) for s in locals_),unnamed_SECTION_locals=sum(not s['name'] and s['type']==3 for s in locals_),module_providers=len(providers),existing_code_views=len(views),RAM_views=len(meta['RAM_views']),RAM_NOBITS_bytes=35160,relative_words=len(expressions),fixed_adjacencies=len(contracts),finite_domains=16,indirect_counts=dict(ind),undefined_roles=dict(roles),anchor_current_role='UND NOTYPE,size0',old8B_carrier=dict(section=carrier_name,start=0x1ab50,end_exclusive=0x1ab58,bytes=8,flags=2,type=1,sha256=sha(carrier['data'])),prior_preservation=preserved)
        need(modes['c']==modes['cpp'],'Baseline-C-CPP-bytes-and-metadata-identical')
        dpath=Path('C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-callback-bodies-2026-10-20/destination-verification.json')
        need(sha(self.read(dpath))=='1d2c69a5d567e8247760cc21894bd77b63b8eb361487d9d0fb9af0a2dad9e2e6' and self.json(dpath)['passed'],'Existing-D-delivery-report-readonly-pin')
        return dict(schema='ID2966-data-anchor-independent-baseline-preparation-v1',status='baseline_verified_pending_new_data_anchor_inputs',baseline_verified=True,integration_passed=None,sealed=False,receipt=str(path),receipt_sha256=BASELINE_SHA,prior_review_sha256=PRIOR_REVIEW_SHA,prior_seal_sha256=PRIOR_SEAL_SHA,modes=modes,model_review=self.model_review(),preserved_current_ingress_certificate=report['callback_source_evidence'],preserved_finite_literal_contract=foundation['modes']['c']['prior_finite_and_literal_ingress_contract_sha256'],inputs=sorted(self.inputs.values(),key=lambda x:x['path']),target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)

    def model_review(self):
        return dict(status='conditional_design_requirements_not_integration_approval',proposed_anchor=dict(name='__tsl9v4160_address_1ab58',namespace='existing_data_anchors',section='.rodata.tsl9v4160.readonly_view_1ab50',section_offset=8,originalVA=0x1ab58,elf_type=0,size=0,bind=1,other=0,adds_physical_storage=False,counts_as_module_provider=False,counts_as_existing_code_view=False),proposed_observed_carrier=dict(start=0x1ab59,end_exclusive=0x1ab60,bytes=7,OBJECT_only=True,relocations=0,standalone_UND=0),unallocated_byte=dict(start=0x1ab58,end_exclusive=0x1ab59,section_byte_absent=True,hardware_unmapped_or_no_LOAD_padding_proved=False),required_positive_gates=['Separate new engine entry; old table verifier/source/spec/seals remain hash-identical.','Anchor owner must be the exact old readonly8B carrier, real section index, value8==size; linked value must be1AB58. NOTYPE,size0,GLOBAL/default visibility; no ABS/code-view/whole-object shortcut.','Only one new readonly7B capture at1AB59..1AB60; no byte0 allocation, bridging union, synthetic zero, duplicate owner or hidden storage.','Keep every old allocation/type/flags/bytes, every global/local bind/type/other/value/size multiset, full semantic Counter,534 expressions,27 RAMviews,2 codeviews and6 adjacency contracts.','Independently prove all actual known1AB58 references and source read offsets+1..7, byte widths, guard/order and current direct/computed ingress. Unknown alias/runtime-indirect entries remain explicit limits.','Native module must contain genuine7B OBJECT only, no dummy relocation/UND/anchor-generated bytes. Canonical anchor is linker-defined old-section-end address, separately counted.','Every old1AB58 relocation must retain original S+A and actual instruction fields after section-relative resolution. Do not count fewer UND as semantic proof.','Reopen actual ELF negative fixtures through the same positive gate; require strict remaining UND fatal and no strict ELF, C/C++ equality and original numeric witness equality.'],required_negative_gates=['Anchor ABS, wrong real section, wrong offset including7/9, FUNC/OBJECT type promotion, nonzero size, wrong binding/visibility.','Allocate byte0 or extra gap/duplicate storage; shift7B carrier, change any captured byte/flags/extent, dummyRELA or fakeUND.','Change actual load width, domain to0/8, guard/order or introduce known bypass; missing/wrong original relocation/anchor references must fail.','All prior existing-code-view/RAM/relative32 multiplicity and ABS-provider rejection gates remain enforced.'],proofs_pending=['New engine exact source hash and typed schema.','Fresh independently sealed current consumer/reference/ingress/read-domain proof.','Frozen7B native source/plan/CFG, actual artifacts and actual negative fixtures.','Final ROOT actual receipt, full preservation checks and frozen documents.'],nonclaims=['No shared original C object or pointer-provenance/ABI assertion.','A size-zero section-end anchor does not prove byte0 exists, is mapped, readable or physically absent.','ELF LOAD/file alignment padding can contain zero at the gap; no unallocated-file/hardware-unmapped claim.','No target execution, ROM/IRQ/RAM/stack/hardware/OTA readiness or BIN generation.'])


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=WORKSPACE);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write-baseline',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args()
    need(a.workspace.is_absolute() and a.workspace.is_dir(),'Explicit-existing-workspace')
    if a.write_baseline:need(not(HERE/'final-audit.json').exists(),'Refuse-write-after-seal')
    report=Preparation(a.workspace.resolve()).run();data=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8');path=HERE/'baseline-contract.json'
    if a.write_baseline:path.write_bytes(data)
    else:need(path.read_bytes()==data,'Native-readonly-byte-exact-baseline-replay')
    print(json.dumps(dict(baseline_verified=True,integration_passed=None,sealed=False,readonly_byte_exact=bool(a.check),receipt=report['receipt'],receipt_sha256=report['receipt_sha256'],baseline_contract_sha256=sha(data),modes=report['modes']),sort_keys=True))


if __name__=='__main__':
    try:main()
    except Exception as error:
        print(json.dumps(dict(baseline_verified=False,integration_passed=None,error_class=type(error).__name__,code=str(error))));raise SystemExit(1)
