"""R20 read-only static evidence and unchanged-model audit. Never run target bytes."""
import argparse,hashlib,json,pathlib,re,subprocess,sys
from urllib.parse import unquote
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
DEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
errors=[];checks=0
def check(value,label):
 global checks
 checks+=1
 if not value:errors.append(label)
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--preflight',action='store_true')
 parser.add_argument('--manifest-only',action='store_true')
 args=parser.parse_args();status=read(HERE/'model-status.json');counts={}
 binpath=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
 canonpath=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
 check(sha(binpath)==status['target']=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc','fixed Runtime')
 check(sha(canonpath)==status['canonical']=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8','fixed canonical')
 frozen=0
 for ref in status['prior_manifests']:
  path=ROOT/ref['file'];check(sha(path)==ref['sha256'],'prior manifest '+ref['file'])
  for item in read(path)['manifest']:
   p=ROOT/item['file'];check(sha(p)==item['sha256'],'prior frozen '+item['file']);frozen+=1
 counts['frozen_prior_files']=frozen
 ledger=read(HERE.parent/'nineteenth-round/integration/source-identities.json')
 files={p.relative_to(ROOT).as_posix() for p in (ROOT/'experiments/tsl9-contract-model').rglob('*') if p.is_file() and 'build' not in p.parts and p.suffix in ('.c','.h','.ps1')}
 check(files=={x['file'] for x in ledger['files']},'unchanged model inventory')
 for x in ledger['files']:
  check(sha(ROOT/x['file'])==x['current_sha256'],'staging model '+x['file'])
  check(sha(DEST/x['file'])==x['current_sha256'],'program model '+x['file'])
 counts['unchanged_model_inputs']=len(files)
 check(len(files)==87 and read(HERE/'progress.json')['model_source_round']==19,'program remains R19')
 check(sha(DEST/'export-manifest.json')==status['program_manifest_sha256'],'unchanged program manifest')
 check(sha(DEST/'verification-local.json')==status['program_receipt_sha256'],'unchanged prior host receipt')
 export=read(DEST/'export-manifest.json')
 for item in export['files']:
  p=DEST/item['file'];check(p.stat().st_size==item['bytes'] and sha(p)==item['sha256'],'program file '+item['file'])
 counts['unchanged_program_files']=len(export['files'])
 canonical=read(canonpath);byva={r['addr']:r for r in canonical};raw=binpath.read_bytes()
 census=read(HERE/'caller-evidence.json')
 selected=[r['addr'] for r in canonical if r.get('jump')==0x17048 and r['type'] in ('call','jmp')]
 check(selected==[s['callsite'] for s in census['windows']] and len(selected)==11,'bounded decoded reference census')
 check(len(canonical)==census['search']['rows']==27783,'canonical search boundary')
 check(sha(pathlib.Path(census['tool']['path']))==census['tool']['sha256'],'r2 identity')
 rows=0
 for span in census['windows']:
  cursor=span['lo']
  for r in span['records']:
   va=r['va'];cursor+=r['size'];c=byva[va];rows+=1
   check(va==cursor-r['size'],'caller sequential')
   check(raw[va-0x8000:cursor-0x8000].hex()==r['bytes'],'caller original bytes')
   check((c['size'],c['bytes'],c['opcode'])==(r['size'],r['bytes'],r['opcode']),'caller canonical')
  check(cursor==span['hi_exclusive'],'caller exact window')
 check(rows==88,'88 caller rows')
 counts['caller_rows']=rows
 native_rows=0;full=0;fullrows=0;windows=0
 for name in ('evidence-core.json','evidence-helpers.json','evidence-windows.json'):
  evidence=read(HERE/'native-core'/name)
  for scope in evidence['scopes']:
   start=int(scope['start_va'],16);end=int(scope['end_va_exclusive'],16);cursor=start
   if scope['coverage_kind']=='full_function':full+=1;fullrows+=len(scope['instructions'])
   else:windows+=1
   for r in scope['instructions']:
    va=int(r['va'],16);c=byva[va]
    check(va==cursor,'body sequential');cursor+=r['size'];native_rows+=1
    check(raw[va-0x8000:cursor-0x8000].hex()==r['bytes'],'body original bytes')
    check((c['size'],c['bytes'],c['opcode'])==(r['size'],r['bytes'],r['opcode']),'body canonical')
   check(cursor==end,'body exact end')
 check((full,fullrows,windows,native_rows)==(16,482,2,501),'separate body/window counts')
 counts.update(full_functions=full,full_body_rows=fullrows,selected_windows=windows,native_rows=native_rows)
 render=subprocess.run([sys.executable,'-B',str(HERE/'render-assembly.py')],capture_output=True,text=True,encoding='utf-8',timeout=30)
 check(render.returncode==0,'read-only asm render')
 rendered=json.loads(render.stdout)
 check(rendered['text'].rstrip()==(HERE/'DISASSEMBLY.asm.txt').read_text(encoding='utf-8-sig').rstrip(),'exact human-readable assembly')
 check(sum(rendered['counts'].values())==589,'589 displayed rows including repeated contexts')
 comparison=read(HERE/'independent-review/comparison.json')
 check(comparison['pass'] is True and comparison['candidate_reports_read_after_freeze'] is True,'independent frozen-first review')
 check(comparison['native_candidate_rows_compared_to_canonical']==501 and comparison['native_candidate_rows_with_independent_fresh_overlap']==500,'independent overlap scope')
 children=[]
 if not args.manifest_only:
  calls=[('native-core/audit.py',['--verify']),('apk-map/audit.py',['verify']),('independent-review/verify_independent.py',['--verify']),('independent-review/compare_candidates.py',['--verify'])]
  for name,extra in calls:
   p=HERE/name;before=sha(p)
   identities={f.relative_to(HERE).as_posix():sha(f) for f in HERE.rglob('*') if f.is_file() and f.suffix in ('.json','.md','.py','.txt') and '__pycache__' not in f.parts}
   run=subprocess.run([sys.executable,'-B',str(p)]+extra,capture_output=True,text=True,encoding='utf-8',timeout=90)
   check(run.returncode==0,'child '+name)
   check(sha(p)==before,'child source stable '+name)
   for f,h in identities.items():check(sha(HERE/f)==h,'read-only child '+name+' '+f)
   try:
    report=json.loads(run.stdout);good=report.get('pass',report.get('passed',report.get('ok',False)));check(good is True,'child reports pass '+name)
    summary={k:v for k,v in report.items() if isinstance(v,(int,bool)) or k=='checks'}
   except ValueError:
    check(False,'child JSON '+name);summary={'error_tail':run.stderr[-1000:]}
   children.append(dict(file=name,arguments=extra,sha256=before,exit_code=run.returncode,stdout_sha256=hashlib.sha256(run.stdout.encode('utf-8')).hexdigest(),summary=summary))
  current=subprocess.run([sys.executable,'-B',str(HERE/'capture-callers.py')],capture_output=True,text=True,encoding='utf-8',timeout=60)
  check(current.returncode==0 and json.loads(current.stdout)==census,'fresh caller recapture')
 counts['child_audits']=len(children)
 links=0
 for p in HERE.rglob('*.md'):
  for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)',p.read_text(encoding='utf-8-sig')):
   link=link.strip().strip('<>')
   if re.match(r'^(https?:|mailto:|#|app:|codex:)',link):continue
   name=re.sub(r':[0-9]+$','',unquote(link.split('#',1)[0]))
   if name:
    q=pathlib.Path(name);q=q if q.is_absolute() else p.parent/q
    check(q.exists(),'local link '+str(p.relative_to(HERE))+' '+name);links+=1
 counts['local_links']=links
 for p in HERE.rglob('*.json'):read(p)
 if not args.preflight:
  audit=read(HERE/'delivery-audit.json')
  actual={p.relative_to(ROOT).as_posix() for p in HERE.rglob('*') if p.is_file() and p!=HERE/'delivery-audit.json' and '__pycache__' not in p.parts and 'build' not in p.parts}
  check(actual=={x['file'] for x in audit['manifest']},'delivery inventory')
  for x in audit['manifest']:
   p=ROOT/x['file'];check(p.stat().st_size==x['bytes'] and sha(p)==x['sha256'],'delivery '+x['file'])
  prior=read(HERE.parent/'nineteenth-round/delivery-audit.json')
  old={x['file']:x['sha256'] for x in prior['mutable_documents']}
  for x in audit['mutable_documents']:
   check(sha(ROOT/x['file'])==x['sha256'] and old[x['file']]==x['prior_sha256'],'mutable index '+x['file'])
  counts['delivery_files']=len(actual)
 progress=read(HERE/'progress.json')
 check(progress['complete_reverse_engineering'] is False and progress['model_changed'] is False and progress['tests_rerun'] is False,'bounded static-only scope')
 counts['checks']=checks
 print(json.dumps(dict(kind='R20 read-only static evidence/unchanged program audit',passed=not errors,errors=errors,counts=counts,children=children,audit_source_sha256=sha(pathlib.Path(__file__)),preflight=args.preflight,manifest_only=args.manifest_only,tests_rerun=False,original_executed=False,emulated=False,network=False,hardware=False)))
 return 0 if not errors else 1
if __name__=='__main__':
 try:sys.exit(main())
 except Exception as exc:
  print(json.dumps(dict(passed=False,error=type(exc).__name__+': '+str(exc))));sys.exit(2)
