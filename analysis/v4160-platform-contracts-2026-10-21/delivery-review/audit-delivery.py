"""Read-only platform delivery preflight review. Never calls delivery main/build/target."""
import argparse,ast,hashlib,importlib.util,json,runpy,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];SCOPE=HERE.parent
HELPER=W/'scripts/deliver-v4160-platform-contracts.py'
D=Path('C:/Users/locky/Documents/projects/re-tsl9')
READER=W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/integration-review/elf_review.py'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_bytes())
norm=lambda p:Path(str(p).replace('\\','/')).as_posix()

def need(c,s):
    if not c:raise ValueError(s)

def members(folder,terminal,ledger=None,irq=False):
    p=folder/terminal;seal=load(p);need(seal['passed'],'Source-terminal-PASS')
    if irq:
        need(seal['schema']=='ID2966-irq-memory-source-contract-seal-v1' and sha(p)=='a16e190226cac6538e28fd2fb2ccee93c403cd0048e0dffe8b615acce2811764','Exact-IRQ-terminal-no-invented-sealed-field');rows=[dict(path=n,**v)for n,v in seal['files'].items()]
    else:
        need(seal['sealed'],'Explicit-sealed-state');rows=seal['members'];rows=[dict(path=n,**v)for n,v in rows.items()]if isinstance(rows,dict)else rows
    need(bool(rows)and(ledger is None or ledger in {r['path']for r in rows}),'Main-ledger-actually-covered')
    paths={}
    for r in rows:
        q=(folder/norm(r['path'])).resolve();need(q.is_relative_to(folder.resolve())and q.stat().st_size==r['bytes']and sha(q)==r['sha256'],'Every-real-sealed-member');paths[q.relative_to(W).as_posix()]=sha(q)
    paths[p.relative_to(W).as_posix()]=sha(p)
    if ledger:
        for key in ['review_sha256','ledger_sha256','contract_sha256']:
            if key in seal:need(seal[key]==sha(folder/ledger),'Source-main-ledger-binding')
    return paths,dict(terminal=p.relative_to(W).as_posix(),sha256=sha(p),members=len(rows),producer_has_sealed_field='sealed'in seal,main_ledger=ledger)

def run():
    need(not Path.cwd().resolve().is_relative_to(W),'Run-preflight-from-non-W-working-directory')
    helper_hash=sha(HELPER);text=HELPER.read_text();tree=ast.parse(text)
    functions={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    def called(name):
        return {n.func.id if isinstance(n.func,ast.Name)else n.func.attr for n in ast.walk(functions[name])if isinstance(n,ast.Call)and isinstance(n.func,(ast.Name,ast.Attribute))}
    need({'sealed_sources','verify_native_baseline','reviewed_model','protected_files','verify_destination'}<=called('preflight'),'Preflight-runs-all-terminal-source-model-native-and-old-file-gates')
    need(not called('preflight')&{'write_new','copyfile','mkdir','main','run'},'Preflight-has-no-write-build-execution-call')
    need({'preflight','sealed_review','verify_native_baseline','sealed_sources','verify_destination','target_record'}<=called('main'),'Main-inherits-readonly-preflight-and-postverification')
    need('open(\'x\''in text and 'not q.exists()'in text and 'existing_files_modified=0'in text,'Create-only-metadata-and-copy-destinations')
    need('fresh_targets[mode][\'sha256\']==targets[mode][\'sha256\']'in text and "cwd=D/MODEL"in text,'Fresh-per-language-D-target-equals-reviewed-W-and-model-local-build')
    need('sha(wp)==r[\'numeric_witness_sha256\']==baseline[\'witness_sha256\']'in text,'Actual-old-native-witness-now-checked')
    guard=next(n for n in tree.body if isinstance(n,ast.If)and isinstance(n.test,ast.Compare)and any(isinstance(v,ast.Constant)and v.value=='__main__'for v in ast.walk(n.test)))
    need(len(guard.body)==1 and isinstance(guard.body[0],ast.Expr)and isinstance(guard.body[0].value,ast.Call)and guard.body[0].value.func.id=='main','Main-only-under-name-guard')
    modeldir=W/'experiments/tsl9-v4160-clock-contract';docs={'apk-analysis/tsl9-v4160-platform-contracts-2026-10-21/README.md':sha(SCOPE/'README.md'),'experiments/tsl9-v4160-startup/README.md':sha(W/'experiments/tsl9-v4160-startup/README.md')}
    evidence={}
    for name,terminal,ledger in [('provider-carriers','final-audit.json','provider-carriers.json'),('rom-abi','seal.json','ledger.json'),('irq-memory','seal.json','contract.json')]:
        need(sum((SCOPE/name/n).exists()for n in('seal.json','final-audit.json'))==1,'Exactly-one-source-terminal')
        pins,e=members(SCOPE/name,terminal,ledger,name=='irq-memory');docs.update(pins);evidence[name]=e
    pins,modelseal=members(SCOPE/'clock-model-review','final-audit.json','review.json');docs.update(pins)
    need(sha(SCOPE/'clock-model-review/review.json')=='116ca1a4263c7e04b2257cb2d5b31e21993500802d5b8fd9c6ac7b5627b8ce33' and sha(SCOPE/'clock-model-review/final-audit.json')=='55993f995bca30a920dc81ca168ee3b432af684636ec3c201f3ddbd9d44f3511','Independent-clock-model-final-pins')
    docs['apk-analysis/tsl9-v4160-platform-contracts-2026-10-21/canonical-obligations.json']=sha(SCOPE/'canonical-obligations.json')
    docs['experiments/tsl9-v4160-startup/verify.py']=sha(W/'experiments/tsl9-v4160-startup/verify.py')
    ns=runpy.run_path(str(HELPER),run_name='independent_readonly_platform_delivery')
    need(ns['W']==W and ns['D']==D and ns['MODEL']==Path('experiments/tsl9-v4160-clock-contract')and ns['REPORT']==Path('analysis/v4160-platform-contracts-2026-10-21'),'Exact-source-and-new-destination-roots')
    model,targets,guards=ns['preflight']()
    need(sha(HELPER)==helper_hash,'Helper-byte-exact-through-preflight')
    prior=D/'analysis/v4160-residual-image-2026-10-21';old=load(prior/'delivery.json');want={norm(n):h for n,h in old['guards'].items()};want.update({norm(n):h for n,h in old['files'].items()})
    want.update({('analysis/v4160-residual-image-2026-10-21/'+n):sha(prior/n)for n in('delivery.json','preimage-guards.json','destination-verification.json')})
    need(guards==want and len(guards)==4456,'Exact-prior-guard-files-union-plus-three-metadata-no-dropped-file')
    need(not(D/ns['MODEL']).exists()and not(D/ns['REPORT']).exists(),'Both-destinations-new-no-existing-D-update')
    expected={'README.md','source-map.json','src/clock_contract.c','src/clock_contract.h','tests/test_clock_contract.c','verify.ps1'}
    need({norm(n)for n in model['model_source_sha256']}==expected,'Six-known-model-files-only')
    for n,digest in model['model_source_sha256'].items():
        q=modeldir/norm(n);need(q.is_relative_to(modeldir)and sha(q)==digest,'Actual-reviewed-source-only');dest=D/ns['MODEL']/norm(n);need(dest.is_relative_to(D/ns['MODEL'])and not dest.exists(),'Each-model-file-stays-in-new-model-folder')
    need(sha(READER)=='a839df729fc5ee2eed347a85ae9acf4ddf6ca9c01431d3ce0e3a614e4d54e21e','Independent-ELF-parser-pin')
    spec=importlib.util.spec_from_file_location('clock_delivery_independent_ELF',READER);lib=importlib.util.module_from_spec(spec);spec.loader.exec_module(lib)
    target_rows={};receipts=[]
    for item in model['receipts']:
        p=ns['local'](item['path']);r=load(p);need(sha(p)==item['sha256'],'Actual-reviewed-host-receipt');mode=r['mode'];e=lib.ELF32(r['target_object'])
        need(e.kind==1 and int.from_bytes(e.raw[18:20],'little')==243 and e.raw[4:6]==b'\x01\x01' and not e.und(),'Actual-independent-RV32-ET-REL-no-named-UND')
        exports={s['name']:s for s in e.symbols if s['name']and s['binding']and s['index']!=0}
        need(set(exports)=={'vc_init','vc_clock'}and all(s['type']==2 and s['size']>0 and s['index']not in(0,lib.SHN_ABS)and e.sections[s['index']]['flags']&4 for s in exports.values()),'Own-two-real-FUNC-exports-including-no-extra-weak-API')
        need(sha(Path(r['target_object']))==r['target_object_sha256']==targets[mode]['sha256'],'Actual-per-language-compiled-target-identity')
        need(r['tests']==dict(passed=True,groups=7,checks=36602,synthetic_backend_only=True),'Actual-host-check-scope')
        target_rows[mode]=dict(sha256=sha(Path(r['target_object'])),ET_REL=True,machine=243,undefined_symbols=[],own_exports=sorted(exports),target_executed=False,original_clock_ABI_proved=False,indirect_backend_required=True)
        receipts.append(dict(mode=mode,path=str(p),sha256=sha(p),executable_sha256=r['executable_sha256'],tests=r['tests']))
    need(set(target_rows)=={'c','cpp'}and target_rows['c']['sha256']!=target_rows['cpp']['sha256'],'Per-language-target-equality-does-not-claim-cross-language-object-equality')
    final=load(prior/'destination-verification.json');native=load(Path(final['fresh_native_receipt']));native_rows={}
    need(sha(prior/'destination-verification.json')=='564200247f8fbd45e527747b3f06eb1b73ac187829932b2628ecbae68941e4c9'and sha(Path(final['fresh_native_receipt']))==final['fresh_native_receipt_sha256'],'Actual-prior-D-receipts')
    for mode,row in native['modes'].items():
        p=Path(row['integrated_object']);e=lib.ELF32(p);w=Path(final['fresh_native_receipt']).parent/mode/'ADDRESS-WITNESS-ONLY.elf'
        need(sha(p)==row['integrated_sha256']==final['merged_sha256']and sha(w)==row['numeric_witness_sha256']==final['witness_sha256'],'Independent-actual-old-D-object-and-witness')
        need(len(e.und())==31 and e.und()==set(row['undefined_symbols'])and len(e.relocations)==8107 and len(native['allocations'])==640,'Actual-native-frontier-not-reduced-by-own-model-object')
        native_rows[mode]=dict(object_sha256=sha(p),witness_sha256=sha(w),allocation_sections=640,semantic_RELA=8107,UND=31)
    pending=[dict(x,status='resolved_in_reviewed_helper')for x in load(HERE/'preparation.json')['initial_gate_findings']]
    return dict(schema='ID2966-platform-create-only-delivery-review-v1',passed=True,blocking_findings=[],delivery_helper_sha256=helper_hash,reviewed_document_hashes=docs,resolved_findings=pending,source_proof_seals=evidence,clock_model_review=modelseal,readonly_preflight=dict(passed=True,working_directory=str(Path.cwd().resolve()),non_W_cwd=True,protected_files=4456,exact_union_plus_three_metadata=True,all_guard_hashes_matched=True,new_model_absent=True,new_report_absent=True,main_called=False,D_modified=False),native_baseline=dict(final_receipt_sha256=sha(prior/'destination-verification.json'),modes=native_rows,recompiled=False),model_source_sha256=model['model_source_sha256'],reviewed_host_receipts=receipts,freestanding_objects=target_rows,C_CPP_target_objects_byte_equal=False,static_main_contract=dict(create_only=True,existing_D_files_updated=0,new_model_and_report_only=True,fresh_D_host_each=dict(groups=7,checks=36602,synthetic_backend_only=True),fresh_D_same_language_target_hash_must_equal_W=True,own_API_no_original_ABI=True,pre_and_post_native_and_source_proof_checks=True),independent_reader_sha256=sha(READER),limits=['Delivery main and fresh D host/cross compile have NOT run in this review; destination result must come from later actual delivery.','Host EXE/hash and compile-only RV32 objects are distinct artifacts; no original BIN or clock ABI equivalence is proved.','Source ledgers and candidate headers do not prove physical ROM/IRQ/memory/hardware/OTA applicability.','This review is tied to the current W source and D baseline paths; the model verify.ps1 itself resolves its local repo original BIN.'],compiler_run=False,host_EXE_run=False,target_executed=False,original_executed=False,emulation=False,network=False,hardware=False,D_modified=False,native_BIN=False,target_ready=False,ota_verified=False)

def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();need(a.write!=a.check,'Choose-mode')
    if a.write:need(not(HERE/'final-audit.json').exists(),'No-writes-to-sealed-review')
    r=run();b=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode()
    if a.write:(HERE/'review.json').write_bytes(b)
    else:
        need((HERE/'review.json').read_bytes()==b,'Readonly-byte-exact-review')
        if(HERE/'final-audit.json').exists():
            s=load(HERE/'final-audit.json');need(s['passed']and s['sealed']and s['review_sha256']==hashlib.sha256(b).hexdigest(),'Final-seal-review-binding')
            for x in s['members']:
                q=(HERE/x['path']).resolve();need(q.is_relative_to(HERE)and q.stat().st_size==x['bytes']and sha(q)==x['sha256'],'Readonly-sealed-member-readback')
    print(json.dumps(dict(passed=True,readonly_byte_exact=a.check,review_sha256=hashlib.sha256(b).hexdigest(),delivery_helper_sha256=r['delivery_helper_sha256'],protected_files=r['readonly_preflight']['protected_files'],D_modified=False,main_called=False)))
if __name__=='__main__':main()
