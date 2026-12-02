"""Bounded actual baseline and read-domain preparation; never produces firmware."""
import argparse, importlib.util, json
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent
loader=importlib.util.spec_from_file_location('data_contract_pure_ELF',HERE/'elf_review.py');helper=importlib.util.module_from_spec(loader);loader.loader.exec_module(helper)
need,sha=helper.need,helper.sha
W=HERE.parents[2]
PRIOR=Path('apk-analysis/tsl9-v4160-materialized-callbacks-2026-10-20/integration-review')
RECEIPT=Path('experiments/tsl9-v4160-startup/build/data-anchor-extension-de76ad7bf40a4255b34fffe96032ec85/verification.json')
RECEIPT_SHA='acb8df0bcef0e3d104c9c2b79735811d664fa6a8c44d0e7742b23127f77c8865'
REVIEW_SHA='e4f58e896e204d0b0cb740666a61cde19b928a81079c593bf73d49df16ae62f7'
SEAL_SHA='ddc1c8eef7ae90aca3f8aadcc20700e874ae8a8eb5aeebe51d7cec5282520713'


class Preparation(helper.Review):
    def anchor(self,e,linked=False):
        sec=e.bysection['.rodata.tsl9v4160.readonly_view_1ab50'];frag=e.bysection['.rodata.tsl9v4160.data_fragment_1ab59'];s=e.symbol('__tsl9v4160_address_1ab58')
        need((s['index'],s['type'],s['size'],s['value'],s['binding'],s['other'])==(sec['index'],0,0,0x1ab58 if linked else 8,1,0),'Typed-zero-storage-anchor-stays-exact-old-RO-end')
        need((sec['type'],sec['flags'],sec['size'])==(1,2,8)and sha(sec['data'])=='c2a92efc4e6f1e319b443361f44ca5c728dc937d8ebda2bb8cd141a7a9f6a770','Original-RO8-owner-unchanged')
        need((frag['type'],frag['flags'],frag['size'],frag['align'])==(1,2,7,1)and sha(frag['data'])=='98f23e6f512b89f9be02a70581aff579a76ac9d9422e2ec397319e9ea096b185','Separate-original-RO7-unchanged')
        if linked:need(sec['address']==0x1ab50 and frag['address']==0x1ab59 and not any(x['flags']&2 and x['address']<=0x1ab58<x['address']+x['size']for x in e.sections),'No-byte0-section-no-physical-unmapped-claim')

    def run(self):
        need(sha(self.read(HERE/'elf_review.py'))=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Exact-sealed-pure-parser-copy')
        folder=self.workspace/PRIOR;need(sha(self.read(folder/'review.json'))==REVIEW_SHA and sha(self.read(folder/'final-audit.json'))==SEAL_SHA,'Authoritative-prior-review-and-seal')
        prior=self.json(folder/'review.json');seal=self.json(folder/'final-audit.json');need(seal['passed']and seal['sealed']and seal['review_sha256']==REVIEW_SHA,'Prior-terminal-seal')
        for m in seal['members']:
            raw=self.read(folder/m['path']);need(len(raw)==m['bytes']and sha(raw)==m['sha256'],'All-prior-sealed-members-immutable')
        path=self.workspace/RECEIPT;need(sha(self.read(path))==RECEIPT_SHA and prior['receipt']==str(path) and prior['receipt_sha256']==RECEIPT_SHA,'Latest-actual-receipt')
        self.chain(path);row=self.json(path);spec=self.json(self.project/'evidence/materialized-callbacks-integration.json');callback=self.json(self.project/'evidence/callback-bodies-integration.json');self.spec=callback;self.plan=self.json(self.project/spec['modules'][-1]['plan'])
        need(sha(self.read(self.project/'verify-data-anchor-extension.py'))=='53e98521e679f5e2db9c687932f52e95787ebeafbeb8f019c8aa4efcc0954cbe','Frozen-engine-kept')
        self.expressions=[];contracts=[]
        for m in callback['modules']+spec['modules']:
            p=self.json(self.project/m['plan']);self.expressions+=p.get('relative32_expressions',[]);contracts+=p.get('fixed_layout_fallthrough_contracts',[])
        need(len(self.expressions)==534 and len(contracts)==6,'Complete-inherited-relative-and-adjacency-contracts')
        alloc=row['allocations'];addresses=dict(spec['expected_undefined_symbols'])
        for key in('new_providers','existing_code_views','existing_data_anchors'):addresses.update({n:x['originalVA']for n,x in row[key].items()})
        old=self.json(row['baseline_receipt']);modes={};snapshots={};objects={}
        for mode in('c','cpp'):
            meta=row['modes'][mode];e=self.elf(meta['integrated_object']);w=self.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf');before=self.elf(old['modes'][mode]['integrated_object'])
            need(sha(e.raw)==meta['integrated_sha256']==prior['modes'][mode]['object_sha256'] and sha(w.raw)==meta['numeric_witness_sha256']==prior['modes'][mode]['numeric_witness_sha256'],'Same-authoritative-actual-bytes-not-version-label')
            intervals=self.allocations(e,alloc);self.allocations(w,alloc,True);self.providers(e,row['new_providers'],alloc);self.providers(w,row['new_providers'],alloc,True);self.relative(e,alloc,addresses);self.anchor(e);self.anchor(w,True);self.code_views(e,row['existing_code_views'],alloc,before);self.ram(e,meta['RAM_views'],alloc);self.fixed_layout(e,w,alloc,contracts)
            identity=self.preserve_prior(e,e);counter=self.canonical(e,alloc,addresses);snapshot=self.control_snapshot(e,alloc,addresses,before);ind=Counter(x['kind']for x in snapshot['indirect_transfers'])
            need(sum(counter.values())==6672 and ind==Counter({'indirect-call':178,'non-return-indirect-jump':56,'return-via-ra':475}),'Current6672-reference-and-raw-control-baseline')
            globals_=[s for s in e.symbols if s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2];locals_=[s for s in e.symbols if not s['binding']and s['index']not in(0,helper.SHN_ABS)and e.sections[s['index']]['flags']&2]
            roles=Counter()
            for n in e.und():
                ts={r['type']for r in e.relocations if r['symbol']['name']==n};need(ts,'Every-current-UND-has-actual-reference');d=bool(ts&{16,17,44,45});roles['ROM'if n=='__tsl9v4160_rom_entry'else'mixed'if d and 23 in ts else'direct_only'if d else'materialized_only']+=1
            need(len(alloc)==598 and len(globals_)==758 and len(locals_)==3740 and roles==Counter(materialized_only=24,ROM=1),'Actual-baseline-storage-symbol-counts-and-UND-roles')
            anchorrefs=[r for r in e.relocations if self.normalize(e,r,alloc,addresses)==0x1ab58];need(len(anchorrefs)==1 and anchorrefs[0]['type']==23 and alloc[anchorrefs[0]['section']]['originalVA']+anchorrefs[0]['offset']==0xf9fa,'Anchor-current-base-HI-still-one')
            guards={}
            for name,start,end in(('1AB58',0xf9ec,0xfa24),('10630',0x10630,0x1069e)):
                incoming=[x for x in snapshot['direct_edges']if start<=x['target']<end and not start<=x['sourcePC']<end];need(all(x['target']==start for x in incoming),'No-known-direct-interior-bypass-'+name)
                need(not any(start<x['target_originalVA']+x['target_addend']<end for x in self.expressions),'No-known-relative-interior-bypass-'+name)
                guards[name]=dict(normal_entry=start,end_exclusive=end,external_direct_entries=incoming,known_guard_bypass=[])
            cert=prior['current_anchor_ingress'];need(cert['passed']and cert['known_guard_bypass']==[]and cert['actual_canonical_base_HI_refs']==1 and cert['integrated_object_sha256']==sha(e.raw),'Full-current-prior-ingress-certificate-bound-to-same-actual-object')
            for part in prior['consumer_and_readonly_evidence']['readonly_domain']['coverage']:
                sec=e.bysection[part['section']];need(sec['size']==part['bytes']and sec['data']==self.raw[part['originalVA']-0x8000:part['originalVA']-0x8000+part['bytes']],'Literal274-union-every-byte-still-current')
            modes[mode]=dict(object_sha256=sha(e.raw),witness_sha256=sha(w.raw),allocation_sections=len(alloc),file_backed_sections=len(intervals),code_bytes=sum(a['bytes']for a in alloc.values()if a['kind']=='code'),RO_bytes=sum(a['bytes']for a in alloc.values()if a['kind']=='RO'),semantic_RELA=sum(counter.values()),semantic_Counter_sha256=sha(json.dumps(sorted([list(k)+[v]for k,v in counter.items()]),separators=(',',':')).encode()),allocated_globals=len(globals_),allocated_full_locals=len(locals_),allocated_named_locals=sum(bool(s['name'])for s in locals_),allocated_unnamed_SECTION_locals=sum(not s['name']and s['type']==3 for s in locals_),indirect_counts=dict(ind),undefined_roles=dict(roles),module_providers=len(row['new_providers']),code_views=len(row['existing_code_views']),data_anchors=len(row['existing_data_anchors']),RAM_views=len(meta['RAM_views']),relative_words=len(self.expressions),finite_domains=16,fixed_adjacencies=len(contracts),full_symbol_identity_preparation=identity,old_guards=guards)
            snapshots[mode]=snapshot;objects[mode]=e
        need(modes['c']==modes['cpp'],'Current-C-CPP-full-bytes-and-metadata-equality')
        dpath=Path('C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-materialized-callbacks-2026-10-20/destination-verification.json');need(sha(self.read(dpath))=='2fe53bca35934d2265597a3abf94f9672816d4ce082f9d27f97a323a3fc08f0d','Latest-D-destination-pin');d=self.json(dpath);need(d['passed']and d['D_merged_and_witness_match_independently_reviewed_stage'],'Actual-D-delivery-reported-equality')
        dreceipt=Path(d['fresh_receipt']);need(sha(self.read(dreceipt))==d['fresh_receipt_sha256'],'D-fresh-receipt-pin');dr=self.json(dreceipt)
        for mode in('c','cpp'):
            need(sha(self.elf(dr['modes'][mode]['integrated_object']).raw)==modes[mode]['object_sha256'] and sha(self.elf(dreceipt.parent/mode/'ADDRESS-WITNESS-ONLY.elf').raw)==modes[mode]['witness_sha256'],'Fresh-D-actual-bytes-equal-reviewed-W')
        self.snapshot=snapshots['c'];self.current_objects=objects;self.current_allocations=alloc;self.addresses=addresses
        return dict(schema='ID2966-independent-data-contracts-baseline-preparation-v1',baseline_verified=True,integration_passed=None,sealed=False,receipt=str(path),receipt_sha256=RECEIPT_SHA,prior_review_sha256=REVIEW_SHA,prior_seal_sha256=SEAL_SHA,modes=modes,D_destination_sha256=sha(self.read(dpath)),D_actual_bytes_rechecked=True,current_old_guard_evidence='Prior full combined ingress certificate is sealed and bound to these same actual object bytes; direct/relative entry and all union bytes also rescanned here.',required_future_audit=['Preserve full prior allocations/flags/type/bytes and all global/local binding/type/other/size/offset multisets.','Preserve full6672 semantic Counter,534 relative expressions and actual operand section providers,2codeviews,1typedanchor,27RAMviews and6adjacencies.','For any new code/RO/ref/case, rescan combined current1AB58/10630 known direct/linear/materialized/relative/self-PC ingress; oldcertificate cannot cover newartifacts.','Require raw consumer/guard/readwidth/domain evidence for newdata; model finite read union separately from original C object extent and physical mapping.'],inputs=sorted(self.inputs.values(),key=lambda x:x['path']),target_ready=False,native_BIN=False,ota_verified=False,target_executed=False,emulation=False,network=False,hardware=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,default=W);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--write-baseline',action='store_true');g.add_argument('--check',action='store_true');a=p.parse_args();need(a.workspace.is_absolute()and a.workspace.is_dir(),'Existing-explicit-workspace')
    if a.write_baseline:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-scope-write')
    report=Preparation(a.workspace.resolve()).run();raw=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode();dest=HERE/'baseline-contract.json'
    if a.write_baseline:dest.write_bytes(raw)
    else:need(dest.read_bytes()==raw,'Readonly-byte-exact-baseline-contract')
    print(json.dumps(dict(baseline_verified=True,integration_passed=None,sealed=False,readonly_byte_exact=bool(a.check),baseline_sha256=sha(raw),counts=report['modes']['c']),sort_keys=True))

if __name__=='__main__':
    try:main()
    except Exception as e:print(json.dumps(dict(baseline_verified=False,integration_passed=None,error_class=type(e).__name__,code=str(e))));raise SystemExit(1)
