"""Build/run own host composition with the portable compiler seam; no target execution."""
import argparse,hashlib,importlib.util,json,os,subprocess,sys,uuid
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
ACTIVE_BUILD=None
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
NAMES=[f'experiments/{part}/src/{name}.{ext}' for part,name in [('tsl9-v4160-reset-contract','reset_contract'),('tsl9-resident-entry-reference','resident_entry'),('tsl9-resident-entry-reference','reset_entry_bridge'),('tsl9-v4160-runtime-loop','runtime_loop'),('tsl9-v4160-system-clock-query','system_clock_query')] for ext in ['c','h']]
NAMES += ['apk-analysis/tsl9-v4160-system-clock-query-2026-10-21/composition/'+n for n in ['test-composition.c','build-host.py','verify.sh']]
NAMES += ['scripts/portable_verify.py']
INPUTS=[{'path':'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin','bytes':76800,'sha256':'0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'},
 {'path':'apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin','bytes':191078,'sha256':'133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'},
 {'path':'apk-analysis/tsl9-wch-resident-candidate-2026-10-21/carrier-dec2023/REFERENCE-CANDIDATE-ONLY-0006EAA4-0006EB2C.bin','bytes':136,'sha256':'7416a8d7c1d595a759e14b05918b732a9168c6003af658359d8c3f452840b450'}]
def need(v,m):
 if not v:raise AssertionError(m)
def mutate(kind,text):
 if kind=='stub-SF':
  needle='return sf_ml_init_call(&f.sf,m,q,out);';replacement='out->returned_to=q->continuation;return RI_RETURNED;';reason='f.sf_calls==2&&f.sf_effects==11&&f.sf_writes==4'
 elif kind=='cached-clock':
  needle='if(!store(m,0x18850,plus(m->r.gp,108),m->r.a[5],SF_WRITE32))return m->flow;'
  need(text.count(needle)==1,'cache capture site');text=text.replace(needle,'ri_value cached_clock=m->r.a[5];'+needle)
  needle='if(!load(m,0x1886c,m->r.a[5],&m->r.a[5],0))return m->flow;';replacement=needle+'m->r.a[5]=cached_clock;';reason='get(GP+108,4).value==wanted'
 else:
  need(kind=='word-not-half','known mutation');needle='0x1975e,plus(m->r.gp,380),m->r.a[5],SF_WRITE16';replacement='0x1975e,plus(m->r.gp,380),m->r.a[5],SF_WRITE32';reason='get(GP+382,1).value==4'
 need(text.count(needle)==1,'exact mutation site');return text.replace(needle,replacement),reason
def main():
 global ACTIVE_BUILD
 a=argparse.ArgumentParser();a.add_argument('--cpp',action='store_true');a.add_argument('--countercase',choices=['none','stub-SF','cached-clock','word-not-half'],default='none');p=a.parse_args()
 mode='cpp' if p.cpp else 'c';d=HERE/'b'/uuid.uuid4().hex[:8];d.mkdir(parents=True);ACTIVE_BUILD=d
 pins={n:sha(ROOT/n) for n in NAMES}
 spec=importlib.util.spec_from_file_location('local_portable_verifier',ROOT/'scripts/portable_verify.py');backend=importlib.util.module_from_spec(spec);spec.loader.exec_module(backend)
 compiler,environment,msvc=backend.compiler_for(mode)
 for row in INPUTS:need((ROOT/row['path']).stat().st_size==row['bytes'] and sha(ROOT/row['path'])==row['sha256'],'actual raw input')
 sf=ROOT/NAMES[8];test=HERE/'test-composition.c';mutant=None
 if p.countercase!='none':
  selected=test if p.countercase=='stub-SF' else sf;text,reason=mutate(p.countercase,selected.read_text(encoding='utf8'));mutant=d/(p.countercase+'.c');mutant.write_text(text,encoding='utf8')
  if p.countercase=='stub-SF':test=mutant
  else:sf=mutant
 sources=[ROOT/NAMES[i] for i in [0,2,4,6]]+[sf,test]
 includes=[ROOT/'experiments'/part/'src' for part in ['tsl9-v4160-reset-contract','tsl9-resident-entry-reference','tsl9-v4160-runtime-loop','tsl9-v4160-system-clock-query']]
 exe=d/('host-composition.exe' if os.name=='nt' else 'host-composition')
 if msvc:
  flags=['/nologo','/W4','/WX','/Od','/D_CRT_SECURE_NO_WARNINGS','/TP' if p.cpp else '/TC','/std:c++17' if p.cpp else '/std:c11','/Fo'+str(d)+os.sep]+['/I'+str(q) for q in includes]
  command=[compiler,*flags,*sources,'/Fe'+str(exe),'/link','/INCREMENTAL:NO']
 else:
  flags=['-x','c++' if p.cpp else 'c','-std=c++17' if p.cpp else '-std=c11','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-O0']+['-I'+str(q) for q in includes]
  command=[compiler,*flags,*sources,'-o',exe]
 backend.run(command,cwd=d,env=environment,log=d/'compiler.log')
 result=subprocess.run([str(exe)]+[str(ROOT/x['path']) for x in INPUTS],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=environment,timeout=180)
 (d/'test-result.log').write_text(result.stdout,encoding='utf8')
 if p.countercase=='none':need(result.returncode==0,'composition failed: '+str(d));t=json.loads(result.stdout);need(t['passed'],'host pass')
 else:
  need(result.returncode==1 and reason in result.stdout,'compiled countercase must hit actual gate: '+str(d));t={'rejected':True,'actual_exit_code':1,'mutation':p.countercase,'rejection':result.stdout.strip(),'mutant_sha256':sha(mutant)}
 for name,digest in pins.items():need(sha(ROOT/name)==digest,'source changed during build '+name)
 for row in INPUTS:need(sha(ROOT/row['path'])==row['sha256'],'raw input changed during build')
 receipt={'schema':'ID2966-RC-RI-ML-SF-host-composition-v1','passed':True,'mode':mode,'countercase':p.countercase,'source_sha256':pins,'inputs':INPUTS,'compiler':str(compiler),'compiler_sha256':sha(compiler),'compiler_flags':flags,'executable_sha256':sha(exe),'result':t,'target_execution':False,'physical':False,'native_UND_closed':False,'host_only':True}
 (d/'verification.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8');print(json.dumps(t));print('RECEIPT '+str(d/'verification.json'))
if __name__=='__main__':
 try:main()
 except Exception as error:
  if ACTIVE_BUILD:(ACTIVE_BUILD/'failure.json').write_text(json.dumps({'passed':False,'error_type':type(error).__name__,'error':str(error),'not_countercase_success':True})+'\n',encoding='utf8')
  raise
