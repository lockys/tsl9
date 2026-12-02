"""Materialized-callback baseline only; no new integration verdict or seal."""
import argparse
import importlib.util
import json
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
loader=importlib.util.spec_from_file_location('materialized_callback_pure_helper',HERE/'baseline_helper.py')
helper=importlib.util.module_from_spec(loader);loader.loader.exec_module(helper)
need,sha=helper.need,helper.sha
PRIOR=Path('apk-analysis/tsl9-v4160-data-anchor-2026-10-20/integration-review')
BASELINE=Path('experiments/tsl9-v4160-startup/build/data-anchor-extension-62eb9a5b02134b3e98aed253d3c82cc6/verification.json')
BASELINE_SHA='7a679a95e4a07e12d3a72e1b1a363780801940d517c621774f843bd7eda3b4dc'
PRIOR_REVIEW_SHA='3f90cc59fd374734c1864a5fcad073b464202825bf6a71d59991ecf2c7946de7'
PRIOR_SEAL_SHA='64cabfadce09805e9409c190067e2d49a4b918433057539e9e3a2c5e46d2a14b'


class Preparation(helper.Review):
    def anchor(self,elf,linked=False):
        owner=elf.bysection['.rodata.tsl9v4160.readonly_view_1ab50'];frag=elf.bysection['.rodata.tsl9v4160.data_fragment_1ab59'];a=elf.symbol('__tsl9v4160_address_1ab58')
        need((a['index'],a['value'],a['type'],a['size'],a['binding'],a['other'])==(owner['index'],0x1ab58 if linked else 8,0,0,1,0),'Exact-separate-old-RO-section-end-NOTYPE0-anchor')
        need((owner['type'],owner['flags'],owner['size'])==(1,2,8) and sha(owner['data'])=='c2a92efc4e6f1e319b443361f44ca5c728dc937d8ebda2bb8cd141a7a9f6a770','Exact-old-eight-byte-RO-owner')
        need((frag['type'],frag['flags'],frag['size'],frag['align'])==(1,2,7,1) and sha(frag['data'])=='98f23e6f512b89f9be02a70581aff579a76ac9d9422e2ec397319e9ea096b185','Exact-observed-seven-byte-RO-fragment')
        if linked:need(owner['address']==0x1ab50 and frag['address']==0x1ab59 and not any(s['flags']&2 and s['address']<=0x1ab58<s['address']+s['size'] for s in elf.sections),'Anchor-placement-and-section-unallocated-byte0-no-unmapped-claim')

    def run(self):
        need(sha(self.read(HERE/'baseline_helper.py'))=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Pure-helper-exact-sealed-provenance')
        foundation=self.baseline_contract();folder=self.workspace/PRIOR
        need(sha(self.read(folder/'final-audit.json'))==PRIOR_SEAL_SHA,'Authority-latest-data-anchor-seal');seal=self.json(folder/'final-audit.json');need(seal['passed'] and seal['sealed'],'Latest-prior-terminal-seal')
        for m in seal['members']:
            raw=self.read(folder/m['path']);need(len(raw)==m['bytes'] and sha(raw)==m['sha256'],'Every-prior-review-and-transitive-helper-member')
        need(sha(self.read(folder/'review.json'))==PRIOR_REVIEW_SHA,'Authority-latest-review');review=self.json(folder/'review.json')
        path=self.workspace/BASELINE;need(sha(self.read(path))==BASELINE_SHA and review['receipt']==str(path) and review['receipt_sha256']==BASELINE_SHA,'Authority-flat-latest-receipt')
        self.chain(path);row=self.json(path);callback_spec=self.json(self.project/'evidence/callback-bodies-integration.json');self.spec=callback_spec;self.plan=self.json(self.project/callback_spec['modules'][-1]['plan'])
        need(sha(self.read(self.project/'verify-data-anchor-extension.py'))=='53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe','Frozen-reusable-anchor-engine')
        expressions=[];contracts=[]
        for m in callback_spec['modules']:
            p=self.json(self.project/m['plan']);expressions.extend(p.get('relative32_expressions',[]));contracts.extend(p.get('fixed_layout_fallthrough_contracts',[]))
        self.expressions=expressions;need(len(expressions)==534 and len(contracts)==6,'Complete-relative-and-adjacency-baseline')
        latest_spec=self.json(self.project/'evidence/data-anchor-integration.json');alloc=row['allocations'];addresses=dict(latest_spec['expected_undefined_symbols']);addresses.update({n:v['originalVA'] for n,v in row['new_providers'].items()});addresses.update({n:v['originalVA'] for n,v in row['existing_code_views'].items()});addresses.update({n:v['originalVA'] for n,v in row['existing_data_anchors'].items()})
        old=self.json(row['baseline_receipt']);modes={};objects={};counters={}
        for mode in('c','cpp'):
            meta=row['modes'][mode];elf=self.elf(meta['integrated_object']);witness=self.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(old['modes'][mode]['integrated_object'])
            need(sha(elf.raw)==meta['integrated_sha256']==review['modes'][mode]['object_sha256'] and sha(witness.raw)==meta['numeric_witness_sha256']==review['modes'][mode]['numeric_witness_sha256'],'Actual-authority-artifact-hashes')
            intervals=self.allocations(elf,alloc);self.allocations(witness,alloc,True);self.providers(elf,row['new_providers'],alloc);self.providers(witness,row['new_providers'],alloc,True);self.relative(elf,alloc,addresses);self.anchor(elf);self.anchor(witness,True)
            self.code_views(elf,row['existing_code_views'],alloc,before);self.code_views(witness,row['existing_code_views'],alloc,before,True);self.ram(elf,meta['RAM_views'],alloc);self.ram(witness,meta['RAM_views'],alloc,True);self.fixed_layout(elf,witness,alloc,contracts)
            identity=self.preserve_prior(before,elf);prior=self.canonical(before,alloc,addresses);now=self.canonical(elf,alloc,addresses);need(prior==now and sum(now.values())==6302,'Fresh-callback-plus-RO7-exact6302-semantic-Counter')
            snapshot=self.control_snapshot(elf,alloc,addresses,before);previous=self.control_snapshot(before,old['allocations'],addresses,before);need(snapshot==previous,'Prior-RO7-addition-left-all-code-and-control-ingress-identical')
            ind=Counter(j['kind'] for j in snapshot['indirect_transfers']);need(ind==Counter({'indirect-call':178,'non-return-indirect-jump':56,'return-via-ra':440}),'Actual178-call56-tail440-return-baseline')
            globals_=[s for s in elf.symbols if s['binding'] and s['index'] not in(0,helper.SHN_ABS) and elf.sections[s['index']]['flags']&2];locals_=[s for s in elf.symbols if not s['binding'] and s['index'] not in(0,helper.SHN_ABS) and elf.sections[s['index']]['flags']&2]
            need(len(alloc)==550 and len(globals_)==675 and len(locals_)==3493 and len(row['new_providers'])==540 and len(row['existing_code_views'])==2 and len(row['existing_data_anchors'])==1 and len(meta['RAM_views'])==27,'Actual-latest-allocation-symbol-view-counts')
            roles=Counter()
            for name in elf.und():
                ts={r['type'] for r in elf.relocations if r['symbol']['name']==name};need(ts,'Every-named-UND-used');d=bool(ts&{16,17,44,45});mat=23 in ts;roles['ROM' if name=='__tsl9v4160_rom_entry' else 'mixed' if d and mat else 'direct_only' if d else 'materialized_only']+=1
            need(elf.und()==set(latest_spec['expected_undefined_symbols']) and roles==Counter({'materialized_only':59,'ROM':1}),'Actual-sixty-remaining-UND-roles')
            modes[mode]=dict(object_sha256=sha(elf.raw),witness_sha256=sha(witness.raw),allocation_sections=len(alloc),file_backed_sections=len(intervals),semantic_RELA=sum(now.values()),code_bytes=sum(a['bytes'] for a in alloc.values() if a['kind']=='code'),RO_bytes=sum(a['bytes'] for a in alloc.values() if a['kind']=='RO'),allocated_globals=len(globals_),allocated_full_locals=len(locals_),allocated_named_locals=sum(bool(s['name']) for s in locals_),allocated_unnamed_SECTION_locals=sum(not s['name'] and s['type']==3 for s in locals_),module_providers=len(row['new_providers']),existing_code_views=len(row['existing_code_views']),existing_data_anchors=len(row['existing_data_anchors']),data_anchor_storage_bytes=0,RAM_views=len(meta['RAM_views']),RAM_NOBITS_bytes=35160,relative_words=len(expressions),fixed_adjacencies=len(contracts),finite_domains=16,indirect_counts=dict(ind),undefined_roles=dict(roles),prior_identity_preservation=identity)
            objects[mode]=elf;counters[mode]=now
        need(modes['c']==modes['cpp'],'Actual-latest-C-CPP-byte-and-metadata-equality')
        dpath=Path('C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-data-anchor-2026-10-20/destination-verification.json');need(sha(self.read(dpath))=='2c6ec16a725579558334fff2d829b80135d698b78e434eae6cc799283047066e' and self.json(dpath)['passed'],'Read-only-current-D-destination-report-pin')
        self.authoritative=dict(row=row,objects=objects,counters=counters,allocations=alloc,addresses=addresses,relative_expressions=expressions,contracts=contracts,callback_spec=callback_spec,snapshot=snapshot)
        return dict(schema='ID2966-materialized-callback-independent-baseline-preparation-v1',baseline_verified=True,integration_passed=None,sealed=False,receipt=str(path),receipt_sha256=BASELINE_SHA,prior_review_sha256=PRIOR_REVIEW_SHA,prior_seal_sha256=PRIOR_SEAL_SHA,modes=modes,reusable_engine_review=dict(frozen_sha256='53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe',newcode_module_gates='Original module byte/provider/control/own-HI-LOW/semanticCounter/relative gates remain available; true callable and ABI evidence is separate.',combined_anchor_ingress_not_covered_by_old_engine_proof=True,reason='anchor_validate_proof scans only its fresh callback baseline549; new_sections only participates in carrier/gap checks.',required_current_audit=['Scan all combined old/new raw code and actual control RELA for entry into1AB58 normalizer/guard/read region.','Check all combined actual canonical/same-numeric base references and own-HI/LOW anchors; reject unexplained new consumers or read domains.','Check old plus any new relative targets and all proved computed domains for bypass; unknown indirect entries remain explicit.','Rescan live-pointer continuation/call/tail paths if any new known caller/edge enters the consumer or sink chain.','Preserve anchor real oldRO8 end offset8/NOTYPE0/visibility, physical RO7 and section-unallocated byte0; do not claim gap unmapped.','New existing-code views need actual owner CFG in current module proof interface; inherited views are not a substitute.']),inputs=sorted(self.inputs.values(),key=lambda x:x['path']),target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=WORKSPACE);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write-baseline',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();need(a.workspace.is_absolute() and a.workspace.is_dir(),'Existing-explicit-workspace')
    if a.write_baseline:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-scope-write')
    report=Preparation(a.workspace.resolve()).run();data=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf-8');dest=HERE/'baseline-contract.json'
    if a.write_baseline:dest.write_bytes(data)
    else:need(dest.read_bytes()==data,'Readonly-byte-exact-baseline-preparation')
    print(json.dumps(dict(baseline_verified=True,integration_passed=None,sealed=False,readonly_byte_exact=bool(a.check),receipt=report['receipt'],receipt_sha256=report['receipt_sha256'],baseline_contract_sha256=sha(data),modes=report['modes']),sort_keys=True))


if __name__=='__main__':
    try:main()
    except Exception as e:print(json.dumps(dict(baseline_verified=False,integration_passed=None,error_class=type(e).__name__,code=str(e))));raise SystemExit(1)
