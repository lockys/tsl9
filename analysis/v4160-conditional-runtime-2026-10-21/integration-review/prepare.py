"""Conditional-dispatcher baseline preparation only, no integration verdict."""
import argparse, importlib.util, json
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
s=importlib.util.spec_from_file_location('conditional_baseline_ELF',HERE/'elf_review.py');helper=importlib.util.module_from_spec(s);s.loader.exec_module(helper)
need,sha=helper.need,helper.sha
PRIOR=Path('apk-analysis/tsl9-v4160-data-contracts-2026-10-20/integration-review')
RECEIPT_SHA='fac5f7b420cf6666539a9c460affa20e48f7d01131634f4e4ac69331607db40b'


def prepare(workspace):
    p=helper.Review(workspace);need(sha(p.read(HERE/'elf_review.py'))=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Pure-sealed-parser-copy')
    folder=workspace/PRIOR;need(sha(p.read(folder/'review.json'))=='1ed499219e06294bb5aa62896b0a3b7fbc65ac3f76205caf61c3aaf9c32fc5fc'and sha(p.read(folder/'final-audit.json'))=='3498f63c857d7cee34526dad241e30a2628ab1e620058bf12560d549b7da42e3','Latest599-review-and-seal')
    prior=p.json(folder/'review.json');seal=p.json(folder/'final-audit.json');need(seal['passed']and seal['sealed'],'Prior-terminal-seal')
    for x in seal['members']:
        raw=p.read(folder/x['path']);need(len(raw)==x['bytes']and sha(raw)==x['sha256'],'Every-prior-sealed-review-member')
    path=Path(prior['receipt']);need(sha(p.read(path))==prior['receipt_sha256']==RECEIPT_SHA,'Actual599-receipt-authority');r=p.json(path);alloc=r['allocations'];spec=p.json(p.project/'evidence/data-contracts-integration.json');addr=dict(spec['expected_undefined_symbols'])
    for key in('new_providers','existing_code_views','existing_data_anchors'):addr.update({n:x['originalVA']for n,x in r[key].items()})
    modes={}
    for mode in('c','cpp'):
        meta=r['modes'][mode];e=p.elf(meta['integrated_object']);w=p.elf(path.parent/mode/'ADDRESS-WITNESS-ONLY.elf');need(sha(e.raw)==meta['integrated_sha256']==prior['modes'][mode]['object_sha256']and sha(w.raw)==meta['numeric_witness_sha256']==prior['modes'][mode]['witness_sha256'],'Actual599-object-witness-pins')
        storage=[]
        for name,a in alloc.items():
            sec=e.bysection[name];need((sec['size'],sec['flags'])==(a['bytes'],a['flags']),'Baseline-section-size-flags');storage.append((name,sec['type'],sec['flags'],sec['align'],sec['size'],sha(sec['data'])))
        def symbols(binding):
            return Counter((e.sections[x['index']]['name'],x['name'],x['type'],x['binding'],x['other'],x['size'],x['value'])for x in e.symbols if bool(x['binding'])==binding and x['index']not in(0,helper.SHN_ABS)and e.sections[x['index']]['flags']&2)
        global_rows=symbols(True);local_rows=symbols(False);sem=p.canonical(e,alloc,addr);ind=Counter();instruction_count=0
        for name,a in alloc.items():
            if a['kind']!='code':continue
            data=e.bysection[name]['data'];need(data==p.raw[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']],'Every-old-code-byte-source-exact');offset=0
            while offset<len(data):
                width=4 if int.from_bytes(data[offset:offset+2],'little')&3==3 else 2;need(offset+width<=len(data),'No-truncated-old-instruction');j=helper.indirect(a['originalVA']+offset,width,int.from_bytes(data[offset:offset+width],'little'))
                if j:ind[j['kind']]+=1
                instruction_count+=1;offset+=width
        for key in('current_anchor_ingress','local_read_domains'):
            cert=prior[key];need(cert['passed']and cert['known_guard_bypass']==[]and cert['allocation_sections']==599 and cert['integrated_object_sha256']==sha(e.raw)and cert['numeric_witness_sha256']==sha(w.raw),'Prior-full-ingress-certificate-bound-to-identical-baseline-artifact')
        need(e.und()==set(spec['expected_undefined_symbols'])and len(e.und())==23 and sum(sem.values())==6672,'Exact599-baseline-frontier-and-semantic-count')
        for name in e.und():
            x=e.symbol(name);need((x['type'],x['size'],x['binding'],x['other'],x['value'])==(0,0,1,0,0),'Every-original-UND-metadata-preserved-for-future-comparison')
        digest=lambda c:sha(json.dumps(sorted([list(k)+[v]for k,v in c.items()]),separators=(',',':')).encode())
        modes[mode]=dict(object_sha256=sha(e.raw),witness_sha256=sha(w.raw),allocation_sections=len(alloc),file_backed_sections=sum(a['kind']!='RAM'for a in alloc.values()),code_bytes=sum(a['bytes']for a in alloc.values()if a['kind']=='code'),RO_bytes=sum(a['bytes']for a in alloc.values()if a['kind']=='RO'),storage_metadata_sha256=sha(json.dumps(sorted(storage),separators=(',',':')).encode()),allocated_global_symbols=sum(global_rows.values()),global_identity_multiset_sha256=digest(global_rows),allocated_full_local_symbols=sum(local_rows.values()),allocated_named_locals=sum(v for k,v in local_rows.items()if k[1]),allocated_unnamed_SECTION_locals=sum(v for k,v in local_rows.items()if not k[1]and k[2]==3),local_identity_multiset_sha256=digest(local_rows),semantic_RELA=sum(sem.values()),semantic_multiset_sha256=digest(sem),module_providers=len(r['new_providers']),existing_code_views=len(r['existing_code_views']),existing_data_anchors=len(r['existing_data_anchors']),RAM_views=len(meta['RAM_views']),relative_expressions=r['relative32_expression_count'],instruction_count=instruction_count,indirect_counts=dict(ind),true_named_UND=len(e.und()))
    need(modes['c']==modes['cpp'],'Both-language-baseline-bytes-and-all-derived-metadata-match')
    dp=Path('C:/Users/locky/Documents/projects/re-tsl9/analysis/v4160-data-contracts-2026-10-20/destination-verification.json');need(sha(p.read(dp))=='9d06bb1c915c1cb2a22c25ef8692e0b25c52045acfedebb3e78c21e510afed14'and p.json(dp)['passed'],'Immutable-prior-D-destination-not-live-README')
    contract=workspace/'apk-analysis/tsl9-v4160-opaque-contracts-2026-10-21/reconstruction-contract/contract.json';need(sha(p.read(contract))=='bf93ac827853815d7ad1cf272ef84799b14fb3fd5ab50f12cf1383353870bf74','New-independent-reconstruction-contract')
    helpers={name:sha(p.read(workspace/name))for name in('scripts/stage-v4160-conditional-dispatcher.py','scripts/deliver-v4160-conditional-dispatcher.py')}
    return dict(schema='ID2966-conditional-dispatcher-independent-baseline-preparation-v1',baseline_verified=True,integration_passed=None,sealed=False,receipt=str(path),receipt_sha256=RECEIPT_SHA,modes=modes,reconstruction_contract_sha256=sha(p.read(contract)),reviewed_helper_preparation=helpers,helper_observations=['Frozen engine already supports a separate NOTYPE0 executable-storage identity.','Stage preserves original23unknown names and admits only one96B code section/privateNOTYPE0; canonical901A is not remapped by numericVA.','Delivery requires current600 three certificates bound to actualobject/witness and correct sourceproof pins, plus oldguards/readmebackup/freshDbyteequality.'],final_requirements=['Recompute allold599storage/flags/types/bytes,global/localbinding/visibility/value/size multisets and6672semanticCounter against actualcurrentartifact.','Validate new96B rawCFG/7RELA/oneRAM-HI-ownLOW pair/oneNOTYPE0 label and allactual negative artifacts.','Assert all23canonicalUND names stay exactUND despite901A sharing helperVA; rejectextraaliases/ABS/FUNCpromotion.','Rescan current600 direct/linear/materialized/relative/selfPC ingress for1AB58/10630/localdomains andconditionalentry.','Record added9058 indirectcall/unknownslotwriters honestly; do not claim originalROMentry orABI closure.'],inputs=sorted(p.inputs.values(),key=lambda x:x['path']),target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,ota_verified=False,target_ready=False)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--workspace',type=Path,default=W);g=parser.add_mutually_exclusive_group(required=True);g.add_argument('--write-baseline',action='store_true');g.add_argument('--check',action='store_true');args=parser.parse_args();need(args.workspace.is_absolute()and args.workspace.is_dir(),'Existing-explicit-workspace')
    if args.write_baseline:need(not(HERE/'final-audit.json').exists(),'Refuse-sealed-review-write')
    r=prepare(args.workspace.resolve());raw=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode();path=HERE/'baseline-contract.json'
    if args.write_baseline:path.write_bytes(raw)
    else:need(path.read_bytes()==raw,'Readonly-byte-exact-baseline-preparation')
    print(json.dumps(dict(baseline_verified=True,integration_passed=None,sealed=False,readonly_byte_exact=bool(args.check),baseline_sha256=sha(raw),counts=r['modes']['c']),sort_keys=True))

if __name__=='__main__':
    try:main()
    except Exception as error:print(json.dumps(dict(baseline_verified=False,integration_passed=None,error_class=type(error).__name__,code=str(error))));raise SystemExit(1)
