"""Bounded read-only verification jobs; prints JSON and never writes files."""
import concurrent.futures,hashlib,json,pathlib,subprocess,sys,time
HERE=pathlib.Path(__file__).resolve().parent
JOBS=[('events/audit.py',['--verify']),('config-report/audit.py',['--verify']),('consumer-deps/audit.py',['--verify']),('action-closure/audit.py',['--verify']),('action-closure/supplemental-audit.py',[]),('closure-pass2/audit.py',['--verify']),('closure-pass2/resolution-audit.py',[]),('closure-pass3/audit.py',['--verify']),('closure-pass4/audit.py',['--verify']),('closure-pass4/resolution-audit.py',[]),('closure-pass5/audit.py',['--verify']),('closure-pass6/audit.py',['--verify']),('closure-pass6/resolution-audit.py',[]),('closure-pass7/audit.py',['--verify']),('closure-pass7/table-audit.py',[]),('closure-pass8/audit.py',['--verify']),('../twenty-first-round/consumers/audit.py',['--verify']),('../twenty-first-round/verify.py',['--manifest']),('../twentieth-round/verify.py',['--manifest-only'])]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
JOBS.extend([('closure-pass9/audit.py',['--verify']),('closure-pass10/audit.py',['--verify'])])
def run(job):
 name,flags=job;p=HERE/name
 before={str(q):sha(q)for q in p.parent.rglob('*')if q.is_file()and '__pycache__'not in q.parts}
 start=time.monotonic()
 try:
  r=subprocess.run([sys.executable,'-X','utf8','-B',str(p),*flags],capture_output=True,text=True,encoding='utf-8',timeout=900)
  d=json.loads(r.stdout);good=d.get('passed',d.get('pass',d.get('ok',str(d.get('status','')).lower()=='pass')))
  readonly=all(q.exists()and sha(q)==h for qname,h in before.items()for q in [pathlib.Path(qname)])
  return dict(file=name,arguments=flags,passed=r.returncode==0 and good is True and readonly,exit_code=r.returncode,readonly=readonly,elapsed_seconds=round(time.monotonic()-start,2),stdout_sha256=hashlib.sha256(r.stdout.encode()).hexdigest(),summary={k:v for k,v in d.items()if isinstance(v,(bool,int,str))or k in('counts','unresolved_indirect_sites','unresolved_sites')},stderr_tail=r.stderr[-1500:]if r.returncode else '')
 except Exception as e:return dict(file=name,passed=False,error=str(e),exit_code=r.returncode if 'r'in locals()else None,stderr_tail=r.stderr[-1800:]if 'r'in locals()else '')
if __name__=='__main__':
 selected=[j for j in JOBS if j[0]=='action-closure/audit.py'or(j[0].startswith('closure-pass')and j[0].endswith('/audit.py'))]if '--closure'in sys.argv else JOBS
 with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:reports=list(ex.map(run,selected))
 print(json.dumps(dict(schema='R22-readonly-child-verification-v1',passed=all(x['passed']for x in reports),jobs=reports,job_count=len(reports),network=False,original_executed=False,emulated=False,hardware=False),separators=(',',':')))
 sys.exit(0 if all(x['passed']for x in reports)else 1)
