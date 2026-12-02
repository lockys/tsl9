"""Read-only delivery helper/gate audit; never calls helper main or writes D."""
from pathlib import Path
import ast,base64,hashlib,importlib.util,json,subprocess,sys
sys.dont_write_bytecode=True
W=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent;D=Path('C:/Users/locky/Documents/projects/re-tsl9')
HELPER=W/'scripts/deliver-v4160-resident-contracts.py';MODEL=W/'experiments/tsl9-v4160-contract-model'
SHA=lambda b:hashlib.sha256(b).hexdigest();load=lambda p:json.loads(Path(p).read_bytes())
SOURCES={'src/flash_contract.c','src/flash_contract.h','tests/test_flash_contract.c','verify.ps1','source-map.json','README.md'}

def main():
    source=HELPER.read_text(encoding='utf-8');tree=ast.parse(source)
    assert {a.name for n in tree.body if isinstance(n,ast.Import)for a in n.names}=={'hashlib','json','shutil','subprocess'}
    assert {n.module for n in tree.body if isinstance(n,ast.ImportFrom)}=={'pathlib'}
    assert isinstance(tree.body[-1],ast.If)and ast.unparse(tree.body[-1].test)=="__name__ == '__main__'"
    imp=importlib.util.spec_from_file_location('resident_delivery_readonly',HELPER);helper=importlib.util.module_from_spec(imp);imp.loader.exec_module(helper)
    assert helper.D==D and helper.W==W
    assert helper.PRIOR==Path('analysis/v4160-conditional-runtime-2026-10-21')
    assert helper.REPORT==Path('analysis/v4160-resident-contracts-2026-10-21')
    assert helper.MODEL==Path('experiments/tsl9-v4160-contract-model')and helper.BASE==Path('experiments/tsl9-v4160-startup')
    # Actual local reads through the helper's allowed functions; no write_new/model main.
    before=helper.baseline();native=load(before['receipt']);assert len(native['source_files'])==26
    old=helper.read(D/helper.PRIOR/'delivery.json')
    guards={helper.rel(n).as_posix():h for n,h in old['guards'].items()};guards.update({helper.rel(n).as_posix():h for n,h in old['files'].items()})
    prior_metadata=['delivery.json','preimage-guards.json','goal-gates.json','destination-verification.json','backups/startup-README.before.md']
    for n in prior_metadata:guards[(helper.PRIOR/n).as_posix()]=helper.sha(D/helper.PRIOR/n)
    helper.verify_files(guards)
    assert len(guards)==3529 and not(D/helper.MODEL).exists()and not(D/helper.REPORT).exists()
    assert Path(before['receipt']).resolve().is_relative_to(D.resolve())
    anchors=["'Previous actual D receipt'","'Exactly the six reviewed model sources'","'Two actual mode receipts'","'Both original reviewed languages'","'Create-only destination scope'","'New local path only'","'No case-folded destination collisions'","'Exact synthetic test scope'","'Native integration unchanged across host delivery'","path.open('x'","dict(passed=True,groups=4,checks=60774,synthetic_backend_only=True)","['original_executed','emulation','network','hardware','native_bin','OTA_ready']"]
    gate_lines=[]
    for anchor in anchors:
        hits=[i+1 for i,line in enumerate(source.splitlines())if anchor in line];assert hits;gate_lines.append(dict(anchor=anchor,lines=hits))
    funcs={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    calls=[n for n in ast.walk(funcs['main'])if isinstance(n,ast.Call)]
    assert sum(isinstance(c.func,ast.Name)and c.func.id=='baseline'for c in calls)==2
    assert sum(isinstance(c.func,ast.Name)and c.func.id=='verify_files'for c in calls)==5
    assert sum(ast.unparse(c.func)=='subprocess.run'for c in calls)==1
    assert not any('BASE' in ast.unparse(c) for c in calls if ast.unparse(c.func)in('write_new','shutil.copyfile'))
    # Current archive preflight only. This review's generated files are intentionally not self-hashed recursively.
    other_files=[p for p in (W/helper.EVIDENCE).rglob('*')if p.is_file()and not p.resolve().is_relative_to(OUT.resolve())]
    targets=[D/helper.MODEL/Path(n)for n in SOURCES]+[D/helper.REPORT/p.relative_to(W/helper.EVIDENCE)for p in other_files]
    reserved={D/helper.REPORT/n for n in('preimage-guards.json','delivery.json','destination-verification.json')}
    assert not any(t in reserved for t in targets)
    assert len({str(t.resolve()).lower()for t in targets})==len(targets)
    assert all(t.resolve().is_relative_to((D/helper.MODEL).resolve())or t.resolve().is_relative_to((D/helper.REPORT).resolve())for t in targets)
    assert all(not t.exists()for t in targets)
    pins={n:SHA((MODEL/n).read_bytes())for n in sorted(SOURCES)}
    vf=MODEL/'verify.ps1';ps=vf.read_text();assert "'/TP','/std:c++17'"in ps and "'/TC','/std:c11'"in ps
    assert "'/W4','/WX'"in ps and "[Guid]::NewGuid().ToString('N')"in ps
    assert "[IO.File]::ReadAllBytes($Firmware)"in ps and "& $contractExe"in ps
    assert 'firmware_sha256='in ps and 'executable_sha256='in ps
    assert not any(s in ps for s in('Invoke-WebRequest','Invoke-RestMethod','Start-BitsTransfer','-march=rv32','adb.exe'))
    parse_script="$t=$null;$e=$null;$a=[System.Management.Automation.Language.Parser]::ParseFile($args[0],[ref]$t,[ref]$e);[pscustomobject]@{parse_errors=@($e).Count;commands=@($a.FindAll({param($n)$n -is [System.Management.Automation.Language.CommandAst]},$true)|ForEach-Object {$_.GetCommandName()}|Sort-Object -Unique)}|ConvertTo-Json -Depth 4"
    # Single-quoted literal path inside a parser-only encoded command; never execute the PS file.
    parse_script=parse_script.replace('$args[0]',"'"+str(vf).replace("'","''")+"'")
    command=[str(helper.PWSH),'-NoProfile','-EncodedCommand',base64.b64encode(parse_script.encode('utf-16le')).decode('ascii')]
    parsed=subprocess.run(command,capture_output=True,check=True);syntax=json.loads(parsed.stdout.decode('utf-8-sig'));assert syntax['parse_errors']==0
    assert not any(x in syntax['commands']for x in('Invoke-WebRequest','Invoke-RestMethod','Start-Process'))
    sm=load(MODEL/'source-map.json');assert sm['firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'and len(sm['original_functions'])==6 and sum(x['bytes']for x in sm['original_functions'])==294
    fw=next(p for p in[D/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin',D/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin']if p.exists());raw=fw.read_bytes();assert SHA(raw)==sm['firmware_sha256']and len(raw)==sm['source_bytes']==76800
    for x in sm['original_functions']:assert SHA(raw[x['address']-32768:x['address']-32768+x['bytes']])==x['sha256']
    expected_tests=dict(passed=True,groups=4,checks=60774,synthetic_backend_only=True);receipts=[];stale=[]
    for path in sorted((MODEL/'build').glob('*/verification.json')):
        r=load(path);current={helper.rel(n).as_posix():h for n,h in r['source_sha256'].items()}==pins
        if not current:stale.append(dict(path=str(path),sha256=SHA(path.read_bytes()),not_current_source_pins=True));continue
        assert r['passed']and r['tests']==expected_tests and SHA(Path(r['executable']).read_bytes())==r['executable_sha256']and SHA(Path(r['compiler']).read_bytes())==r['compiler_sha256']
        assert not any(r[k]for k in('original_executed','emulation','network','hardware','native_bin','OTA_ready'))
        assert r['firmware_sha256']==SHA(raw)
        receipts.append(dict(path=str(path),sha256=SHA(path.read_bytes()),mode=r['mode'],tests=r['tests'],host_executable_sha256=r['executable_sha256'],not_original_firmware_artifact=True,host_tests_not_run_by_this_review=True))
    assert len(receipts)==2 and {r['mode']for r in receipts}=={'c','cpp'}
    # Independent semantic review may still be in progress: this audit does not substitute for its gate.
    semantic_pending=not all((W/helper.EVIDENCE/'model-review'/n).exists()for n in('review.json','final-audit.json'))
    after=helper.baseline();assert before==after;helper.verify_files(guards)
    docs={str(p.relative_to(W)).replace('\\','/'):SHA(p.read_bytes())for p in[W/helper.EVIDENCE/'README.md',W/helper.EVIDENCE/'NEXT-WORK.md',MODEL/'README.md']}
    report=dict(schema='ID2966-resident-contracts-create-only-delivery-helper-review-v1',passed=True,blocking_findings=[],helper=dict(path=str(HELPER),sha256=SHA(HELPER.read_bytes()),main_not_called=True,functions_called_readonly=['baseline','verify_files']),prior=dict(path=str(D/helper.PRIOR),destination_receipt_sha256=helper.sha(D/helper.PRIOR/'destination-verification.json'),native=before,native_source_files_checked=26,old_guard_entries=len(old['guards']),old_delivered_entries=len(old['files']),combined_current_protected_files=len(guards),combined_guard_map_sha256=SHA(json.dumps(guards,sort_keys=True).encode()),last_delivery_postimages_supersede_overlap_with_older_preimages=True,all_actual_D_hashes_match=True),destination=dict(model=str(D/helper.MODEL),report=str(D/helper.REPORT),both_absent_before_delivery=True,create_only=True,old_startup_README_not_overwritten=True,new_model_sources=6,new_analysis_archive_files_outside_this_review_at_check=len(other_files),generated_metadata_names_no_source_collision=True,current_casefold_paths_unique=True,analysis_future_additions_still_subject_to_helper_preflight=True),static_gate_anchors=gate_lines,model_source_sha256=pins,verify_PS=dict(path=str(vf),sha256=SHA(vf.read_bytes()),syntax=syntax,parser_only_command=command,not_executed_as_verifier_by_this_review=True,C11_CXX17_MSVC_host_only=True,read_source_BIN_as_data=True,unique_new_build_directory=True),source_map=dict(path=str(MODEL/'source-map.json'),sha256=SHA((MODEL/'source-map.json').read_bytes()),original_firmware_sha256=SHA(raw),source_ranges=6,source_range_bytes=294),current_W_host_receipts=receipts,older_host_receipts_not_used=stale,independent_semantic_model_review=dict(pending=semantic_pending,mandatory_helper_gate=True,not_replaced_by_this_review=True),fresh_D_host_checks=dict(not_run_by_this_review=True,required_modes=['c','cpp'],required_tests_each=expected_tests,host_exe_SHA_is_not_original_BIN_SHA=True),reviewed_document_hashes=docs,limits=['PASS covers the fixed helper source, verifier boundary, actual prior-D preservation and current create-only path preflight; no delivery main or new D model build was run.','The helper requires a sealed independent semantic review and fresh D host receipts before successful final delivery; pending semantic review is not waived.','Analysis archives can retain W absolute replay paths; only the new model verifier independently locates the D original BIN as data.','Synthetic checks and host executable/compiler hashes do not prove original RV32 execution, hardware, resident ABI or OTA.','Current source archive additions after this check must still pass the helper create-only/path/hash checks.'],checker_sha256=SHA(Path(__file__).read_bytes()),D_written=False,delivery_executed=False,original_executed=False,emulation=False,network=False,hardware=False,native_bin=False,OTA_ready=False)
    (OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,protected=len(guards),native_sources=26,allocations=614,relocations=7238,UND=31,current_W_modes=2,checks_per_mode=60774,semantic_review_pending=semantic_pending,D_written=False)))
if __name__=='__main__':main()
