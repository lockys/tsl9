"""Create-only local clock C/C++ delivery; preserve all prior native artifacts."""
from pathlib import Path
import hashlib,json,runpy,shutil,subprocess,sys

W=Path(__file__).resolve().parents[1]
D=Path(r'C:\Users\locky\Documents\projects\re-tsl9')
ROOT=Path('experiments/tsl9-v4160-startup')
MODEL=Path('experiments/tsl9-v4160-clock-contract')
SCOPE=Path('apk-analysis/tsl9-v4160-platform-contracts-2026-10-21')
REPORT=Path('analysis/v4160-platform-contracts-2026-10-21')
PRIOR=Path('analysis/v4160-residual-image-2026-10-21')
PWSH=Path(r'C:\Users\locky\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_bytes())
rel=lambda n:Path(str(n).replace('\\','/'))
local=lambda p:Path(p) if Path(p).is_absolute() else W/rel(p)


def need(ok,message):
    if not ok:raise AssertionError(message)


def sealed_review(folder):
    review=read(folder/'review.json');seal=read(folder/'final-audit.json')
    need(review['passed'] and not review['blocking_findings'] and seal['passed'] and seal['sealed'] and seal['review_sha256']==sha(folder/'review.json'),'Independent sealed PASS')
    for row in seal['members']:
        p=(folder/rel(row['path'])).resolve()
        need(p.is_relative_to(folder.resolve()) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'Sealed member')
    return review


def target_record(receipt):
    p=Path(receipt['target_object']);need(sha(p)==receipt['target_object_sha256'],'Actual target object')
    ELF=runpy.run_path(str(W/ROOT/'verify.py'))['ELF'];e=ELF(p)
    need(e.raw[:6]==b'\x7fELF\x01\x01' and int.from_bytes(e.raw[18:20],'little')==243 and e.kind==1,'RV32 ET_REL, not a firmware executable')
    und=sorted(s['name'] for s in e.symbols if s['name'] and s['index']==0)
    need(not und,'No silently added libc/runtime provider')
    exports={s['name']:s for s in e.symbols if s['name'] and s['bind']==1 and s['index']!=0}
    need(set(exports)=={'vc_init','vc_clock'} and all(s['type']==2 and s['size']>0 and s['index']!=0xfff1 and e.sections[s['index']]['flags']&4 for s in exports.values()),'Actual own API code, no ABS/fake providers')
    return dict(path=str(p),sha256=sha(p),ELF_type='ET_REL',machine='RISCV32',undefined_symbols=und,own_API_only=True,original_clock_ABI_proved=False,indirect_backend_required=True)


def sealed_sources():
    proofs={}
    for name,ledger in [('provider-carriers','provider-carriers.json'),('rom-abi','ledger.json'),('irq-memory','contract.json')]:
        folder=W/SCOPE/name
        candidates=[folder/n for n in ['final-audit.json','seal.json'] if (folder/n).exists()]
        need(len(candidates)==1,'One explicit terminal source-proof seal: '+name)
        seal_path=candidates[0];seal=read(seal_path)
        need(seal['passed'] and read(folder/ledger)['passed'],'Source proof PASS')
        if name=='irq-memory':
            # This producer's terminal format has no `sealed` field. Bind its
            # exact completed seal rather than inventing a default true flag.
            need(seal['schema']=='ID2966-irq-memory-source-contract-seal-v1' and sha(seal_path)=='a16e190226cac6538e28fd2fb2ccee93c403cd0048e0dffe8b615acce2811764','Exact completed IRQ seal identity')
            members=seal['files']
        else:
            need(seal['sealed'],'Explicit sealed source proof')
            members=seal['members']
        rows=[dict(path=n,**v) for n,v in members.items()] if isinstance(members,dict) else members
        need(bool(rows) and ledger in {r['path'] for r in rows},'Main source ledger covered by seal')
        for row in rows:
            p=(folder/rel(row['path'])).resolve()
            need(p.is_relative_to(folder.resolve()) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'Source-proof member drift')
        for key in ['review_sha256','ledger_sha256','contract_sha256']:
            if key in seal:need(seal[key]==sha(folder/ledger),'Main ledger seal pin')
        proofs[name]=dict(seal_sha256=sha(seal_path),ledger_sha256=sha(folder/ledger),sealed_members=len(rows))
    return proofs


def verify_native_baseline():
    final=D/PRIOR/'destination-verification.json'
    need(sha(final)=='564200247f8fbd45e527747b3f06eb1b73ac187829932b2628ecbae68941e4c9','Actual prior D final receipt')
    baseline=read(final);p=Path(baseline['fresh_native_receipt'])
    need(p.resolve().is_relative_to(D.resolve()) and sha(p)==baseline['fresh_native_receipt_sha256'],'Actual native receipt')
    native=read(p);ELF=runpy.run_path(str(W/ROOT/'verify.py'))['ELF']
    for mode in ['c','cpp']:
        r=native['modes'][mode];objp=Path(r['integrated_object']);wp=p.parent/mode/'ADDRESS-WITNESS-ONLY.elf'
        need(sha(objp)==r['integrated_sha256']==baseline['merged_sha256'] and sha(wp)==r['numeric_witness_sha256']==baseline['witness_sha256'],'Both actual native object and numeric witness')
        obj=ELF(objp);und={s['name'] for s in obj.symbols if s['name'] and s['index']==0}
        need(und==set(r['undefined_symbols']) and len(und)==31 and r['strict_rejected'],'31 actual original native UND remain open')
        need(len(obj.relocations)==8107 and len(native['allocations'])==640 and (r['code_bytes'],r['RO_bytes'])==(70764,3708),'Unchanged native scope')
    return baseline


def reviewed_model():
    model=sealed_review(W/SCOPE/'clock-model-review')
    need(len(model['model_source_sha256'])==6 and len(model['receipts'])==2,'Six model files/two actual receipts')
    pins={rel(n).as_posix():h for n,h in model['model_source_sha256'].items()}
    for n,h in pins.items():need(sha(W/MODEL/n)==h,'Reviewed current model source')
    modes=set();targets={}
    for row in model['receipts']:
        p=local(row['path']);r=read(p);modes.add(r['mode'])
        need(sha(p)==row['sha256'] and r['passed'] and r['tests']==dict(passed=True,groups=7,checks=36602,synthetic_backend_only=True),'Actual reviewed host result')
        need({rel(n).as_posix():h for n,h in r['source_sha256'].items()}==pins and sha(Path(r['executable']))==r['executable_sha256'],'Host/source pins')
        need(not any(r[k] for k in ['target_executed','original_executed','emulation','network','hardware','native_bin','OTA_ready']),'No target execution')
        targets[r['mode']]=target_record(r)
    need(modes=={'c','cpp'},'Both languages')
    return model,targets


def protected_files():
    final=D/PRIOR/'destination-verification.json'
    need(sha(final)=='564200247f8fbd45e527747b3f06eb1b73ac187829932b2628ecbae68941e4c9' and read(final)['passed'],'Latest verified D baseline')
    old=read(D/PRIOR/'delivery.json');guards={rel(n).as_posix():h for n,h in old['guards'].items()}
    guards.update({rel(n).as_posix():h for n,h in old['files'].items()})
    for n in ['delivery.json','preimage-guards.json','destination-verification.json']:guards[(PRIOR/n).as_posix()]=sha(D/PRIOR/n)
    return guards


def verify_destination(rows):
    for n,h in rows.items():
        p=(D/rel(n)).resolve();need(p.is_relative_to(D.resolve()) and sha(p)==h,'Protected/copied destination drift: '+n)


def write_new(p,data):
    need(p.resolve().is_relative_to(D.resolve()) and not p.exists(),'Create-only metadata')
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf-8',newline='\n') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
    need(read(p)==data,'Metadata readback')


def preflight():
    sealed_sources();verify_native_baseline()
    model,targets=reviewed_model();guards=protected_files();verify_destination(guards)
    need(not (D/REPORT).exists() and not (D/MODEL).exists(),'Create-only new model/report')
    return model,targets,guards


def main():
    model,targets,guards=preflight();delivery_review=sealed_review(W/SCOPE/'delivery-review')
    need(delivery_review['delivery_helper_sha256']==sha(Path(__file__)),'Reviewed exact delivery helper')
    for n,h in delivery_review['reviewed_document_hashes'].items():need(sha(W/rel(n))==h,'Reviewed document hash')
    pairs=[(W/MODEL/rel(n),D/MODEL/rel(n)) for n in model['model_source_sha256']]
    pairs += [(p,D/REPORT/p.relative_to(W/SCOPE)) for p in sorted((W/SCOPE).rglob('*')) if p.is_file()]
    pairs.append((Path(__file__),D/REPORT/'delivery-tools'/Path(__file__).name))
    need(len({str(q).lower() for _,q in pairs})==len(pairs),'No case-folded collision')
    for _,q in pairs:need(q.resolve().is_relative_to(D.resolve()) and not q.exists(),'Never overwrite an existing file')
    write_new(D/REPORT/'preimage-guards.json',guards);files={}
    for p,q in pairs:
        q.parent.mkdir(parents=True,exist_ok=True);need(not q.exists(),'Still create-only');shutil.copyfile(p,q)
        need(sha(p)==sha(q),'Copied file readback');files[q.relative_to(D).as_posix()]=sha(q)
    verify_destination(guards);verify_destination(files)
    write_new(D/REPORT/'delivery.json',dict(passed=True,guards=guards,files=files,existing_files_modified=0,model_review_sha256=sha(W/SCOPE/'clock-model-review/review.json'),delivery_review_sha256=sha(W/SCOPE/'delivery-review/review.json'),native_bin=False,OTA_ready=False))
    host={};fresh_targets={}
    for mode in ['c','cpp']:
        command=[str(PWSH),'-NoProfile','-File',str(D/MODEL/'verify.ps1')]+(['-Cpp'] if mode=='cpp' else [])
        result=subprocess.run(command,cwd=D/MODEL,capture_output=True,timeout=180)
        need(result.returncode==0,'Fresh D clock tests: '+result.stderr.decode('utf-8','replace')[-1200:])
        rows=[json.loads(s[len('CLOCK_RESULT '):]) for s in result.stdout.decode('utf-8','replace').splitlines() if s.startswith('CLOCK_RESULT ')]
        need(len(rows)==1,'One actual host result');r=rows[0];p=Path(r['executable']).parent/'verification.json'
        need(read(p)==r and r['passed'] and r['mode']==mode and r['tests']==dict(passed=True,groups=7,checks=36602,synthetic_backend_only=True),'Fresh D actual scope')
        need({rel(n).as_posix():h for n,h in r['source_sha256'].items()}=={rel(n).as_posix():h for n,h in model['model_source_sha256'].items()},'Fresh reviewed source pins')
        need(sha(Path(r['executable']))==r['executable_sha256'] and sha(Path(r['compiler']))==r['compiler_sha256'],'Actual D host/compiler')
        need(not any(r[k] for k in ['target_executed','original_executed','emulation','network','hardware','native_bin','OTA_ready']),'Host only; target only compiled')
        fresh_targets[mode]=target_record(r);need(fresh_targets[mode]['sha256']==targets[mode]['sha256'],'D target object equals same-language reviewed W object')
        host[mode]=dict(path=str(p),sha256=sha(p),executable_sha256=r['executable_sha256'],tests=r['tests'])
    baseline=verify_native_baseline();proofs=sealed_sources()
    verify_destination(guards);verify_destination(files)
    final=dict(passed=True,protected_files=len(guards),delivered_files=len(files),protected_unchanged=True,existing_files_modified=0,host_verification=host,freestanding_objects=fresh_targets,unchanged_native_receipt=baseline['fresh_native_receipt'],unchanged_native_receipt_sha256=baseline['fresh_native_receipt_sha256'],unchanged_native_UND=31,source_proofs=proofs,target_original_ABI_proved=False,source_clock_bytes=234,source_instructions=93,original_executed=False,target_executed=False,emulation=False,network=False,hardware=False,native_bin=False,OTA_ready=False)
    p=D/REPORT/'destination-verification.json';write_new(p,final)
    print(json.dumps(dict(passed=True,report=str(p),sha256=sha(p),protected=len(guards),delivered=len(files),existing_files_modified=0,native_bin=False,OTA_ready=False)))


if __name__=='__main__':main()
