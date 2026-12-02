"""Read-only replay of actual host builds/dependencies/member bytes. No execution."""
import argparse,hashlib,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
STEM='apk-analysis/tsl9-v4160-runtime-loop-2026-10-21/composition-v2/'
ML='experiments/tsl9-v4160-runtime-loop/src/'
def need(v,m):
 if not v:raise AssertionError(m)
def seal(directory,name,digest):
 p=directory/name;s=load(p);need(s['passed'] and sha(p)==digest,'immutable proof seal')
 for row in s['members']:
  q=directory/row['path'];need(q.stat().st_size==row['bytes'] and sha(q)==row['sha256'],'immutable proof member '+row['path'])
 return sha(p)
def mutation(kind,original):
 if kind=='bypass-admission':
  needle='if(!resident||resident->profile!=RI_DEC2023_133D3705||resident->flow!=RI_TRANSFER||resident->boundary!=RI_MRET_BOUNDARY||equal(resident->return_target,word(0x9008))!=1)return stop(m,ML_BINDING,0x9008);'
  replacement='/* MUTANT: missing MRET admission */';reason='q->address.value==RAM+0xfffc&&q->data.value==0x6debe'
 elif kind=='cached-RAM0':
  needle='if(!load(m,0x8198,m->r.s[2],&m->r.a[5],0))return m->flow;'
  replacement='if(m->iterations==0&&!load(m,0x8198,m->r.s[2],&m->r.a[5],0))return m->flow;'
  reason='q->target.value==(f.polls==1?0x200007d0u:(f.mutate_live?0x20000880u:0x20000800u))'
 else:
  need(kind=='suffix-after-limit','declared compiled mutation');needle='return ml_loop_8180(m);'
  replacement='(void)ml_loop_8180(m);m->flow=RI_RETURNED;m->budget+=8;return ml_main_suffix_9012(m);';reason='q->pc==0x906e'
 need(original.count(needle)==1,'exact single mutation site')
 return original.replace(needle,replacement).rstrip(),reason
def generate():
 reuse=seal(HERE.parent/'reuse','seal.json','5a765d05f4a889185b997bdf5fd5259eacd95cf06f8a891a19daa9dc4627f8e5')
 prior=ROOT/'apk-analysis/tsl9-resident-entry-reference-2026-10-21/composition'
 old=seal(prior,'seal.json','29bba7e98367deb369c18f987490ec30a7776976a9498595daf41634bb1bfb4d')
 need(sha(ROOT/(ML+'runtime_loop.c'))=='2a9ac6aeea404fd92850abb32b1d7905ba115bbcae8e969f5181b256f679bd62' and sha(ROOT/(ML+'runtime_loop.h'))=='eb966393a754f38ba073149c83f4c5e809715d2377baae62114a07ad56f87066','final frozen ML source API')
 historical=seal(HERE.parent/'composition','seal.json','cb65367eb2bb80dd40ea06e1d2dad0c21a70af091c7a23d13a96cb4d63f99618')
 results={};pins={};inputs=None;superseded=[];current={STEM+n:sha(HERE/n) for n in ['test-composition.c','verify.ps1']}
 for p in sorted((HERE/'build').glob('*/verification.json')):
  r=load(p);d=p.parent
  if any(r['source_sha256'].get(n)!=v for n,v in current.items()) or r['source_sha256'].get(ML+'runtime_loop.c')!=sha(ROOT/(ML+'runtime_loop.c')):
   superseded.append({'path':p.relative_to(HERE).as_posix(),'sha256':sha(p),'role':'preserved pre-final harness/runner or parent source build; not final canonical receipt'});continue
  need(r['passed'] and r['schema']=='ID2966-RC-RI-ML-independent-host-composition-v1','actual receipt schema/pass')
  for n in ['target_execution','physical','native_UND_closed']:need(r[n] is False,'execution/claim limits')
  need(r['nested_dispatch_synthetic_policy'] is True,'dispatcher host-policy premise explicit')
  key=r['mode']+'/'+r['countercase'];need(key not in results,'one canonical receipt per mode/case')
  need(sha(d/'host-composition.exe')==r['executable_sha256'] and (d/'compiler.log').is_file(),'actual compile/executable')
  for name,digest in r['source_sha256'].items():
   need(sha(ROOT/name)==digest,'actual linked source/header/harness '+name);need(name not in pins or pins[name]==digest,'all eight builds share exact dependency bytes');pins[name]=digest
  need(inputs is None or inputs==r['inputs'],'same three actual input carriers');inputs=r['inputs']
  for row in inputs:
   q=ROOT/row['path'];need(q.stat().st_size==row['bytes'] and sha(q)==row['sha256'],'actual raw input bytes')
  t=r['result'];log=(d/'test-result.log').read_text(encoding='utf-8-sig').strip()
  if r['countercase']=='none':
   need(t['passed'] and t['groups']==21 and t['assertions']==725870,'canonical actual positive counts')
   need(t['strict_source_no_main'] and t['shared_RAM_CSR'] and t['nested_dispatch_synthetic_policy'],'declared composition semantics')
   need(t['target_execution'] is False and t['physical'] is False and json.loads(log)==t,'actual positive stdout')
  else:
   need(t['rejected'] and t['actual_exit_code']==1,'actual compiled mutant exited1')
   q=d/(r['countercase']+'.c');need(sha(q)==t['mutant_sha256'],'actual compiled mutation hash')
   expected,reason=mutation(r['countercase'],(ROOT/(ML+'runtime_loop.c')).read_text(encoding='utf-8-sig'))
   need(q.read_text(encoding='utf-8-sig').rstrip()==expected,'only declared mutation')
   need(log==t['rejection'].strip() and reason in log,'specific actual assertion gate reached')
  results[key]={'receipt':p.relative_to(HERE).as_posix(),'sha256':sha(p),'result':t}
 need(set(results)=={a+'/'+b for a in ['c','cpp'] for b in ['none','bypass-admission','cached-RAM0','suffix-after-limit']},'two canonical positives/six actual compiled countercases')
 need(len(pins)==10,'complete actual dependency pins')
 formal=[];model=ROOT/'experiments/tsl9-v4160-runtime-loop'
 for rel in ['build/cea2d1d0ccfa4f71a4ef4f6cedc0e0f9-c/verification.json','build/413bb34dca364321b16a78a2b7a02b83-cpp/verification.json']:
  p=model/rel;r=load(p);need(r['passed'] and r['tests']=={'passed':True,'groups':6,'checks':1431},'formal parent tests')
  for key in ['original_executed','ISA_emulation','network','hardware']:need(r[key] is False,'formal limits')
  need(len(r['source_sha256'])==7 and len(r['input_sha256'])==8,'formal source/input cardinality')
  for name,digest in r['source_sha256'].items():need(sha(model/name)==digest,'formal seven frozen model source bytes')
  for name,digest in r['input_sha256'].items():
   normalized=name.replace('\\','/');indices=[normalized.find(x) for x in ['apk-analysis/','exports/','experiments/'] if normalized.find(x)>=0];need(indices,'portable formal source path')
   q=ROOT/normalized[min(indices):];need(sha(q)==digest,'formal exact eight source inputs')
   if q.name=='final-audit.json':seal(q.parent,q.name,digest)
  ep=r['executable'].replace('\\','/').split('/')[-1];need(sha(p.parent/ep)==r['executable_sha256'],'formal actual host executable')
  formal.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
 return {'schema':'ID2966-RC-RI-ML-independent-composition-review-v1','passed':True,'blocking_findings':[],
  'reuse_seal_sha256':reuse,'prior_RI_composition_seal_sha256':old,'historical_pre_fix_composition_seal_sha256':historical,'historical_pre_fix_PASS_not_current_gate_proof':True,'source_sha256':pins,'inputs':inputs,'builds':results,'superseded_attempts':superseded,'formal_parent_receipts':formal,
  'link_sources':['experiments/tsl9-v4160-reset-contract/src/reset_contract.c','experiments/tsl9-resident-entry-reference/src/resident_entry.c','experiments/tsl9-resident-entry-reference/src/reset_entry_bridge.c',ML+'runtime_loop.c',STEM+'test-composition.c'],
  'groups':['strictmain-only stops6EAA4 then ML0effects','strictmain+tail stops6EB2C then ML0effects','wrongMLprofile0effects','wrongRIprofile0effects','unknownfreshMRETtarget0effects','wrongfreshMRETtarget0effects','RIproviderTRANSFER withoutMRET0effects','changedRAMcopyhelper binding0MLeffects','unknownRAMcopyhelper binding0MLeffects','actualRI conditionalMRET to main/init/two loopcycles observerLIMIT','initializercall3HALT','initializercall3TRANSFER','ordinarycallee missingreturned_toHALT','ordinarycallee wrongreturned_toTRANSFER','freshunknownRAM0 refusesindirectcall','transitivecallee liveGP/SP/A3 andsavedRAalias','transitivecallee liveS0/S1/S2 changes andfreshRAM4','MLbudget1 retainsframeprefix,noepilogue','syntheticresidenttaskpolicy invokes actualMLdispatcher,callbackreturns','same nestedcallbackHALT prefix','same nestedcallbackTRANSFER prefix'],
  'facts':{'strict_sources':{'primary_only_missing_read':0x6eaa4,'primary_plus_tail_missing_read':0x6eb2c,'RI_zero_words':0,'MRET_calls':0,'ML_effects':0,'missing_artifact_modified_or_filled':False},
   'conditional_pipeline':{'premise':'separate synthetic provider returns an unknown-mask word at6EB2C; never artifact repair','RC':'actual original initializer128+BSS and CSRbank operations, syntheticCLOCK then actualri_reset_handoff','RI':'12seed words/2957firstcopy/35secondcopy/456zero,three realRAMhelperBINDs,total48byte attestation, freshCSR-MRET known9008','ML':'ml_main_from_resident copies available liveRI GP/SP/RA/A0/A1/A2/A4/A5 knowledge; modeledA3/A6/A7 remain caller snapshots','main_init':'fresh mainRA6DEBE savedFFFC;14ordinary initcalls and realtypedtail17BF6 delegated to declared synthetic callees','loop_observation':'budget32,2completed iterations,21wholecalls,2MMIO requests;SP2000FFE0,frameRA9012 atFFEC;no9012suffixor9018return','fresh_pointer':'loop first RAM0 target200007D0; explicit call81A2 provider changes slot to20000801;next normalizedtarget20000800'},
   'frame_mutation':'callee9254 changes liveGP to20005000,SP to2000FFD0,A3 and writes new savedRA slotFFDC=900F. Later9288 freshly reloads it,tail returnsnormalized900E;loop SP becomes2000FFD0. No implicit calleepreservation assumed.',
   'live_loop_registers':'firstpollcallee mutatesS0=BBBB,S1=40003004,S2=20000004. Both subsequent stores use liveaddress/data and next loop reads RAM4 target20000881→20000880.',
   'nested_dispatch':'Explicit synthetic whole-resident-task provider atloop819C selects actualml_dispatch_901a in a separate shared-memory model. Task/event snapshots are synthetic and this selection is not established originalRAM0 semantics. Mode0 reads/clears sharedslot before1056E conditionalcallback;actualdispatchframe restores liveouterstack. CallbackHALT/TRANSFER preventsdispatcherreturn,MMIOanditerationcommit.',
   'countercases':'Actual compiled C/C++ missing-MRET-admission mutants fail main900A frame gate under strictcarrier. CachedRAM0 mutants fail secondpolltarget. Suffix-after-limit mutants forcibly increasebudget/resetflow and fail forbidden9018RETURN. Compiler failures are not rejection evidence.'},
  'limits':['Only own host C/C++ models execute. All original BIN/candidate bytes are read as data, never instructions. No targetexecution/emulation or physicalI/O.',
   'Resident is selected publicDec2023V1.31reference, not actual installedROM identity. Fullstrictcapturedsource cannot enterML.',
   'Synthetic CLOCK, whole initializer/tail callees, RAM0task and dispatchercallback providers are conditional assumptions. Source bodies of all those delegated callees are not executed.',
   'SharedRAM/MMIO/CSRknownmask and RETURN/MRET callback contracts do not prove memorycapacity, privilege, IRQ/C ABI, instructionvisibility or physicaltiming.',
   'The nested dispatcher policy demonstrates actual modelcomposition only; unknown resident scheduler/registrylifetime/writers remain open.',
   'No native storage or ROMprovider is supplied. NativeROMUND remains unresolved; noBIN/Flash/BLE/OTA readiness.'],
  'unknown_partial_tail_sets_do_not_prove_control_identity':True,'tail_normal_continuation_requires_full_known_equality':True,
  'synthetic_host_composition':True,'nested_dispatch_is_explicit_synthetic_policy':True,'physical':False,'physical_ABI_proved':False,'native_UND_closed':False,'target_execution':False,'ISA_emulation':False,'network':False,'hardware':False,'OTA_ready':False}
def main():
 global ROOT
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--repo-root',type=Path);a=p.parse_args()
 if a.repo_root:ROOT=a.repo_root.resolve()
 r=generate()
 if a.check:
  need(load(HERE/'review.json')==r,'exact current review replay');s=load(HERE/'seal.json');need(s['passed'],'scope sealpassed')
  need({x['path'] for x in s['members']}=={q.relative_to(HERE).as_posix() for q in HERE.rglob('*') if q.is_file() and q.name!='seal.json'},'exact member set')
  for x in s['members']:
   q=HERE/x['path'];need(q.stat().st_size==x['bytes'] and sha(q)==x['sha256'],'sealed bytes')
 else:(HERE/'review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'passed':True,'readonly':a.check,'modes':2,'groups_per_mode':21,'assertions_per_mode':725870,'compiled_countercases':6,'dependency_pins':10,'target_execution':False,'physical':False}))
if __name__=='__main__':main()
