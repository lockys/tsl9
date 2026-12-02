import json, pathlib, subprocess, sys, hashlib, uuid, runpy, datetime
root=pathlib.Path(r'C:\Users\locky\AppData\Local\Temp\tsl9-residual-isolated-jmcwxtm0')
llvm=pathlib.Path.home()/'AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin'
m=json.loads((root/'src/source-manifest.json').read_bytes()); tag='independent-data-'+uuid.uuid4().hex
out=root/(tag+'.json'); rows=[]
for u in m['native_data_units']:
    script=root/u['verifier']; old=root/u['formal_receipts'][0]; folder=old.parent.parent/tag
    argv=[sys.executable,str(script),'--tool-dir',str(llvm),'--include-curated','--trial',tag]
    r=subprocess.run(argv,cwd=root,capture_output=True,text=True)
    row={'unit':u['name'],'command':argv,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'fresh_receipt':str(folder/'measurement.json')};rows.append(row)
    if r.returncode: break
    fresh=json.loads((folder/'measurement.json').read_bytes()); prior=json.loads(old.read_bytes())
    row['receipt_sha256']=hashlib.sha256((folder/'measurement.json').read_bytes()).hexdigest()
    row['historical_receipt_sha256']=hashlib.sha256(old.read_bytes()).hexdigest()
    row['variants_equal']=fresh['variants']==prior['variants']==['origin','curated']
    row['result_equal']=all(fresh['modes'][mode][variant]['result']==prior['modes'][mode][variant]['result'] for mode in ('c','cpp') for variant in ('origin','curated'))
    row['dependencies_equal']=all(fresh['modes'][mode][variant]['dependencies']==prior['modes'][mode][variant]['dependencies'] for mode in ('c','cpp') for variant in ('origin','curated'))
    rr=subprocess.run([sys.executable,str(script),'--tool-dir',str(llvm),'--replay',str(folder)],cwd=root,capture_output=True,text=True)
    row['replay']={'exit':rr.returncode,'stdout':rr.stdout,'stderr':rr.stderr}
    if rr.returncode or not row['result_equal'] or not row['dependencies_equal'] or not row['variants_equal']: break
    # Execute the exact second ELF reader comparison invoked by the aggregate proof.
    compare=runpy.run_path(str(root/'experiments/tsl9-remaining-record-dispatch/compare-readers-v1.py'))['audit']
    row['independent_readers_equal']=all(compare(folder/mode/variant/'unit.o')==compare(old.parent/mode/variant/'unit.o') for mode in ('c','cpp') for variant in ('origin','curated'))
    if not row['independent_readers_equal']:break
report={'tag':tag,'manifest_sha256':hashlib.sha256((root/'src/source-manifest.json').read_bytes()).hexdigest(),'rows':rows,'complete':len(rows)==8 and all(x.get('independent_readers_equal') and x.get('replay',{}).get('exit')==0 for x in rows)}
out.write_text(json.dumps(report,indent=2),encoding='utf-8');print(str(out));print(json.dumps({'complete':report['complete'],'units':len(rows),'last':rows[-1]['unit'],'exit':rows[-1]['exit'],'stderr':rows[-1]['stderr']}))
