"""Read-only actual source/compiler/receipt/member audit. No executable launch."""
import argparse,hashlib,importlib.util,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
BASE='apk-analysis/tsl9-v4160-system-clock-query-2026-10-21/composition/'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def need(v,m):
 if not v:raise AssertionError(m)
def members(directory,name,digest):
 p=directory/name;s=load(p);need(s['passed'] and sha(p)==digest,'exact proof seal')
 for row in s['members']:
  q=directory/row['path'];need(q.stat().st_size==row['bytes'] and sha(q)==row['sha256'],'sealed proof member '+row['path'])
 return sha(p)
def repository_path(name):
 s=str(name).replace('\\','/');hits=[s.find(x) for x in ['experiments/','apk-analysis/','exports/','scripts/'] if s.find(x)>=0]
 if hits:return ROOT/s[min(hits):]
 if s.endswith('/verify.sh'):return ROOT/'verify.sh'
 raise AssertionError('unrecognized portable input path')
def generate():
 reuse=members(HERE.parent/'reuse','seal.json','dad8b7b3efad8a2a983c8e602fde5ad29ac3bb6e19f5fc7b7e0c9373a80f9ae4')
 spec=importlib.util.spec_from_file_location('own_build_source',HERE/'build-host.py');build=importlib.util.module_from_spec(spec);spec.loader.exec_module(build)
 pins={};results={};inputs=None;superseded=[]
 for p in sorted((HERE/'b').glob('*/verification.json')):
  r=load(p);d=p.parent
  if any(sha(ROOT/name)!=digest for name,digest in r['source_sha256'].items()):
   superseded.append({'path':p.relative_to(HERE).as_posix(),'sha256':sha(p),'not_final_PASS':'pre-final source bytes; preserved history'});continue
  need(r['passed'] and r['schema']=='ID2966-RC-RI-ML-SF-host-composition-v1','actual host receipt')
  for key in ['physical','target_execution','native_UND_closed']:need(r[key] is False,'claim boundary')
  key=r['mode']+'/'+r['countercase'];need(key not in results,'one canonical receipt per language/case')
  exe=d/('host-composition.exe' if (d/'host-composition.exe').is_file() else 'host-composition');need(sha(exe)==r['executable_sha256'],'actual host executable')
  need((d/'compiler.log').is_file(),'actual compiler output')
  flags=r['compiler_flags']
  if Path(r['compiler']).name.lower() in ['cl','cl.exe']:need('/W4' in flags and '/WX' in flags and ('/std:c++17' if r['mode']=='cpp' else '/std:c11') in flags,'MSVC strict flags')
  else:need('-Werror' in flags and ('-std=c++17' if r['mode']=='cpp' else '-std=c11') in flags,'portable strict flags')
  for name,digest in r['source_sha256'].items():need(name not in pins or pins[name]==digest,'same frozen dependencies for eight builds');pins[name]=digest
  need(inputs is None or inputs==r['inputs'],'same three actual binary carriers');inputs=r['inputs']
  for row in inputs:
   q=ROOT/row['path'];need(q.stat().st_size==row['bytes'] and sha(q)==row['sha256'],'actual carrier bytes, no artifact fill')
  t=r['result'];log=(d/'test-result.log').read_text(encoding='utf8').strip()
  if r['countercase']=='none':
   need(t['passed'] and t['groups']==18 and t['assertions']==652914,'actual positive group/check result')
   need(t['actual_SF_bridge'] and t['strict_source_zero_SF'] and t['shared_RAM_CSR'],'true model composition markers')
   need(json.loads(log)==t,'actual positive stdout')
  else:
   need(t['rejected'] and t['actual_exit_code']==1,'actual compiled countercase failure')
   m=d/(r['countercase']+'.c');need(sha(m)==t['mutant_sha256'],'actual compiled mutant bytes')
   source=HERE/'test-composition.c' if r['countercase']=='stub-SF' else ROOT/'experiments/tsl9-v4160-system-clock-query/src/system_clock_query.c'
   expected,reason=build.mutate(r['countercase'],source.read_text(encoding='utf8'));need(m.read_text(encoding='utf8')==expected,'only declared compiled mutation')
   need(reason in log and log==t['rejection'].strip(),'specific actual semantic assertion gate')
  results[key]={'path':p.relative_to(HERE).as_posix(),'sha256':sha(p),'result':t}
 need(set(results)=={a+'/'+b for a in ['c','cpp'] for b in ['none','stub-SF','cached-clock','word-not-half']},'two positive and six actual negative runs')
 need(results['c/none']['result']==results['cpp/none']['result'],'exact C/C++ behavior counts')
 need(len(pins)==14,'all model headers/implementations/harness/backend source pins')
 formal=[];model=ROOT/'experiments/tsl9-v4160-system-clock-query'
 for row in load(HERE/'formal-inputs.json')['receipts']:
  p=ROOT/row['path'];need(sha(p)==row['sha256'],'final formal receipt pin');r=load(p)
  need(r['passed'] and r['schema']=='TSL9-portable-host-verification-v1' and r['model']=='system-clock-query' and r['source_proof_checked'],'formal portable source-gated current model')
  need(r['tests']=={'passed':True,'groups':7,'checks':1414},'formal tests')
  for k in ['original_executed','ISA_emulation','network','hardware','native_RV32_gate_checked']:need(r[k] is False,'formal evidence layer')
  for name,digest in r['source_sha256'].items():need(sha(model/name)==digest,'formal current model source')
  for name,digest in r['input_sha256'].items():
   q=repository_path(name);need(sha(q)==digest,'formal current proof/dependency input')
   if q.name=='final-audit.json':members(q.parent,q.name,digest)
  need(r['original_source']['target_bytes']==214 and r['original_source']['target_instructions']==69 and r['original_source']['raw_operand_mutation_rejections']==50,'complete new raw proof')
  exe=p.parent/str(r['executable']).replace('\\','/').split('/')[-1];need(sha(exe)==r['executable_sha256'],'formal actual executable')
  formal.append({'path':row['path'],'sha256':row['sha256'],'mode':r['mode']})
 need({x['mode'] for x in formal}=={'c','cpp'},'both final formal languages')
 failed=[]
 for p in sorted(HERE.rglob('configure.log')):
  need('Configuring incomplete' in p.read_text(encoding='utf8'),'CMake failure preserved truthfully');failed.append({'path':p.relative_to(HERE).as_posix(),'sha256':sha(p),'role':'historical compiler-identification failure; no model PASS or negative-test success'})
 for p in sorted(HERE.rglob('failure.json')):failed.append({'path':p.relative_to(HERE).as_posix(),'sha256':sha(p),'role':'failed attempt, not canonical PASS'})
 return {'schema':'ID2966-RC-RI-ML-SF-independent-composition-review-v1','passed':True,'blocking_findings':[],'reuse_seal_sha256':reuse,'source_sha256':pins,'inputs':inputs,'builds':results,'superseded_receipts':superseded,'formal_receipts':formal,'historical_failed_attempts':failed,
  'groups':['strict primary source0ML0SF','strict primary+tail0ML0SF','unknown MRETtarget0SF','wrong MRETtarget0SF','changed installedhelper0SF','actual default SFquery+derive from RC/RI/ML','middle9A42 mutatesGP/SP/clock/A0 with realSFderive','separate fresh RCC snapshots/PLLmultiplier17->18','fresh global replacement aftertable read','fresh GP replacement afterfirst globalwrite','queryHALT afterintermediatewrite','deriveTRANSFER afterbytebeforehalfword','SFbudget versus MLproviderstop','MLbudgetbeforeSFcall retainslinkRA','wrong SFprofile0effects','unknown branch afteroneMMIOread','wrong freshSFreturnrouteTRANSFER','unknown freshSFreturnrouteHALT'],
  'facts':{'strict_source':'Captured candidate primary stops6EAA4, primary+136Btail stops6EB2C. NoMRET/ML/SF; only a separate syntheticunknown word permits continuation. Originalcarrier unchanged.',
   'pipeline':'ActualRC+RI+resetbridge+ML+SF implementations share RAM/knownmask/CSR. ActualML9254/925C use sf_ml_init_call, not status stubs. Wholecall9A42/remaininginitializers/looptask remain explicit syntheticproviders.',
   'default':'SFquery writes32M thenfresh table/global reads; SFderive writes byte4 atGP+382 andhalf4000 atGP+380, preserving neighboringbytes. Main observerbudget remainsLIMIT after2loopiterations.',
   'middle':'Opaque9A42 changesGP to20005000/SP to2000FFD0/A0=7654 and120M clock plusfresh savedRAalias. RealSF1973C uses newGP+108, writes15 and15000; source9250 restoration routes from freshstack.',
   'fresh':'Distinct READ32 snapshots producePLL288M; liveREAD8 callback changesstoredclock to100 before1886C sofinalvalue followsfreshdata, notcachedbase. Anotherprovider changesGP after18850; later table/global/writes use currentGP.',
   'prefixes':'HALT1886C keepsintermediateglobalwrite; TRANSFER1975E keepsbyte but nothalfwrite. SFbudget2 returnsRI_LIMIT/SF_BUDGET through ML_PROVIDER_STOP, versus MLownbudget2/ML_BUDGET with0SF. Neither runsmain epilogue.',
   'routes':'EnvironmentchangesRA at18872; SF_RETURN usesfreshrawRA andnormalizedtarget, so ML propagatesknownwrongtargetasTRANSFER andunknownasHALT, not falseordinaryreturn.',
   'compiled_negatives':'SFscalarstub lacks actualeffects; cachemutant acknowledgesfreshreadbutoverwritesitwithearlierclock; widenedWRITE32corruptsneighborquotientbyte. Each is actuallycompiledandexits1 inbothlanguages; tool/configure failures are never counted.'},
  'limits':['Only own host programs execute; original/candidate firmware bytes are data, not executed/emulated instructions.','Reference candidate identity is not installedphysicalresident or MCU/crystal/IRQ/C ABI evidence.','MMIO/CSR/memory values, unknownword, environmentregisterchanges, wholecallees andlooptask are explicit syntheticproviderpremises.','Original native strictROMUND is unchanged. No nativeprovider/BIN/hardwareFlash/BLE/OTAreadiness is established.','Windows runtime claims follow actual receipts; portable Unix entry is not an unrecorded Unix execution claim.'],
  'host_composition':True,'target_execution':False,'ISA_emulation':False,'physical':False,'hardware':False,'network':False,'native_UND_closed':False,'OTA_ready':False}
def main():
 global ROOT
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--repo-root',type=Path);a=p.parse_args()
 if a.repo_root:ROOT=a.repo_root.resolve()
 r=generate()
 if a.check:
  need(load(HERE/'review.json')==r,'exact current report');s=load(HERE/'seal.json');need(s['passed'],'scope seal')
  need({x['path'] for x in s['members']}=={q.relative_to(HERE).as_posix() for q in HERE.rglob('*') if q.is_file() and q.name!='seal.json'},'exact scope members')
  for row in s['members']:
   q=HERE/row['path'];need(q.stat().st_size==row['bytes'] and sha(q)==row['sha256'],'sealedartifact')
 else:(HERE/'review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 t=r['builds']['c/none']['result'];print(json.dumps({'passed':True,'readonly':a.check,'modes':2,'groups':t['groups'],'assertions':t['assertions'],'actual_compiled_negatives':6,'target_execution':False,'physical':False}))
if __name__=='__main__':main()
