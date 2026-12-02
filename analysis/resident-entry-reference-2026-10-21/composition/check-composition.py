"""Portable read-only source/member/receipt replay; never runs host or target code."""
import argparse, hashlib, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def need(v,m):
 if not v:raise AssertionError(m)
def members(directory,name):
 s=load(directory/name);need(s['passed'],'source seal passed')
 for row in s['members']:
  p=directory/row['path'];need(p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'source seal member '+row['path'])
 return sha(directory/name)
def generate():
 source_seal=members(HERE.parent/'source','final-audit.json')
 need(source_seal=='7fec6af377afd6669105b142d1c0f852025d6c82ad85e2743f77f4865b1295f7','frozen primary source proof')
 reuse_seal=members(HERE.parent/'reuse','seal.json')
 runner='apk-analysis/tsl9-resident-entry-reference-2026-10-21/composition/verify.ps1'
 current_runner=sha(HERE/'verify.ps1');current_harness=sha(HERE/'test-composition.c');results={};pins={};inputs=None;superseded=[]
 for p in sorted((HERE/'build').glob('*/verification.json')):
  r=load(p);d=p.parent
  if r['source_sha256'].get(runner)!=current_runner or r['source_sha256'].get(runner.replace('verify.ps1','test-composition.c'))!=current_harness:
   superseded.append({'path':p.relative_to(HERE).as_posix(),'sha256':sha(p),'role':'superseded runner expectation or prior suite before explicit outer-budget case; not a canonical fresh receipt'})
   continue
  need(r['schema']=='ID2966-reset-V131-RI-RP-host-composition-v1' and r['passed'],'receipt schema/pass')
  for field in ['target_execution','physical','native_UND_closed']:need(r[field] is False,'boundary flags')
  key=r['mode']+'/'+r['countercase'];need(key not in results,'one canonical receipt per mode/case')
  need(sha(d/'host-composition.exe')==r['executable_sha256'],'actual host executable')
  need((d/'compiler.log').is_file(),'actual compiler log')
  for name,digest in r['source_sha256'].items():
   need(sha(ROOT/name)==digest,'actual current dependency '+name)
   need(name not in pins or pins[name]==digest,'six builds use exact same parent/dependencies/harness');pins[name]=digest
  need(inputs is None or inputs==r['inputs'],'same three actual binary sources');inputs=r['inputs']
  for row in r['inputs']:
   q=ROOT/row['path'];need(q.stat().st_size==row['bytes'] and sha(q)==row['sha256'],'actual binary bytes, not ledger substitute')
  t=r['result'];log=(d/'test-result.log').read_text(encoding='utf-8-sig').strip()
  if r['countercase']=='none':
   need(t['passed'] and t['groups']==17 and t['assertions']==480259,'actual positive groups/checks')
   need(t['strict_missing_word_halts'] and t['synthetic_missing_word_separate'] and t['RP_installed_body_bytes']==58,'exact composition claims')
   need(json.loads(log)==t,'positive result equals actual stdout')
  else:
   mutation=r['countercase'];need(mutation in ['skip-missing-read','early-mret'],'declared mutation')
   need(t['rejected'] and t['actual_exit_code']==1,'actual compiled countercase exited1')
   mutant=d/(mutation+'.c');need(sha(mutant)==t['mutant_sha256'],'actual compiled mutant bytes')
   original=(ROOT/'experiments/tsl9-resident-entry-reference/src/resident_entry.c').read_text(encoding='utf-8-sig')
   if mutation=='skip-missing-read':
    needle='while(m->a1.value<=m->a2.value){'
    replacement=needle+'if(m->stage==RI_COPY2&&m->a0.value==0x6eb2c){m->a1.value+=4;m->a0.value+=4;continue;}'
    reason='f.unknown_word_stores==1&&rget(q->address.value,4).known==0'
   else:
    needle='if(!initialize(m))return m->flow;';replacement='(void)initialize(m);'
    reason='f.entry.gp.value==GP&&f.entry.sp.value==RAM+0x10000&&f.entry.ra.value==0x6debe'
   need(original.count(needle)==1,'unique actual mutation source')
   need(mutant.read_text(encoding='utf-8-sig').rstrip()==original.replace(needle,replacement).rstrip(),'only the declared compiled mutation')
   need(reason in t['rejection'] and log==t['rejection'].strip(),'specific earlier gate actually reached')
  results[key]={'receipt':p.relative_to(HERE).as_posix(),'sha256':sha(p),'result':t}
 need(set(results)=={a+'/'+b for a in ['c','cpp'] for b in ['none','skip-missing-read','early-mret']},'two positive/four actual compiled negative receipts')
 need(len(pins)==12,'complete actual link/header/harness pins')
 for d in sorted((HERE/'build').iterdir()):
  if d.is_dir() and not (d/'verification.json').is_file():
   need((d/'host-composition.exe').is_file() and (d/'test-result.log').is_file(),'preserved initial attempt actually compiled')
   superseded.append({'path':d.relative_to(HERE).as_posix(),'role':'initial runner expected outer HALT; actual earlier missing-write or MRET-frame rejection preserved','console_sha256':sha(d/'test-result.log')})
 formal=[];model=ROOT/'experiments/tsl9-resident-entry-reference'
 for rel in ['build/02bb1be407f3416a8320718a636ccdfa-c/verification.json','build/9cfab02bec7d4419b6267ea7624b0650-cpp/verification.json']:
  p=model/rel;r=load(p);need(r['passed'] and r['reference_candidate_only'] and r['original_executed'] is False and r['ISA_emulation'] is False,'formal parent result boundaries')
  for name,digest in r['source_sha256'].items():need(sha(model/name)==digest,'frozen nine parent model sources')
  need(len(r['source_sha256'])==9,'parent source count')
  formal.append({'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p)})
 return {'schema':'ID2966-V131-entry-independent-host-composition-review-v1','passed':True,'blocking_findings':[],
  'source_seal_sha256':source_seal,'reuse_seal_sha256':reuse_seal,'source_sha256':pins,'inputs':inputs,'formal_parent_receipts':formal,
  'builds':results,'superseded_attempts':superseded,
  'link_sources':['experiments/tsl9-v4160-reset-contract/src/reset_contract.c','experiments/tsl9-resident-entry-reference/src/resident_entry.c','experiments/tsl9-resident-entry-reference/src/reset_entry_bridge.c','experiments/tsl9-resident-copy-reference/src/reference_copy.c','apk-analysis/tsl9-resident-entry-reference-2026-10-21/composition/test-composition.c'],
  'case_groups':['actual main only halts at missing6EAA4','actual main and136B tail halt at missing6EB2C','explicit unknown-word synthetic continuation and post-observation RP call','changed copy code binding halts','unknown copy code binding halts','changed zero code binding halts','saved RA alias produces other return','unknown saved RA halts beforeMRET','fresh late known MEPC mutation','fresh unknown MEPC remains unknown','providerTRANSFER MRET boundary','outer reset budget beforehandoff preservesOBSERVATION_LIMIT','inner RI budget maps outer frozen resetHALT','seedHALT retains prefix','seedTRANSFER retains prefix','clockTRANSFER prevents handoff','unknown reference profile refuses effects'],
  'facts':{'strict_sources':{'main_only_missing_address':0x6eaa4,'main_tail_missing_address':0x6eb2c,'zero_stores':0,'MRET_calls':0,'missing_bytes':4},
   'conditional_completion':{'synthetic_only_missing_word':{'address':0x6eb2c,'value':0x0badc0de,'known':0},'seed_words':12,'first_copy_words':2957,'second_copy_words':35,'zero_words':456,'installed_helper_attestation_bytes':48,'binds':3,'RETURN_calls':3,'MRET_calls':1,'initial_MEPC':0x9008,'SP':0x20010000,'GP':0x20004000,'saved_RA':0x6debe},
   'identity':'BIND checks18+30 exact actual primary source bytes in shared initializedRAM and known masks; altered or unknown code halts. BIND is an explicit host identity premise, not an original READ32 or CPU execution.',
   'CSR':'Shared CSR bank receives original resetWRITE/OR effects. MSTATUS OR preserves incoming unknownbits/highbits. MRET callback returns fresh sharedMEPC, including late known/unknown mutations; no invented RI CSR_READ.',
   'saved_RA':'RI saves6DEBE at2000FFFC and later freshly reloads it. Known1235 normalizes1234 after full zeroing, returns othercontrol with noMRET; unknown control HALTs with noMRET.',
   'prefixes':'Reset ownbudget8828 stopsbeforeHANDOFF withRC_OBSERVATION_LIMIT/RC_BUDGET, actual32 initializerwords/8758zero stores/clock/MEPC but0RI effects. RI budget5 retains2 completed seedwrites and thirdread, inner RI_LIMIT/RI_BUDGET; frozen bridge returns RC_OBSERVATION_LIMIT, frozen rc_reset maps that nonRETURNED/nonTRANSFER callback to RC_HALT/RC_PROVIDER_UNKNOWN. ProviderTRANSFER remainsTRANSFER; no synthetic cleanup.',
   'RP':'After observing synthetic conditional MRET, host explicitly selects actual RP implementation and attests installed RAM20000332..36C against58 original source bytes. Shared RAM forward overlap producesAAAAA,4stores/13effects and same MMIO restore. This is not an inferred original runtime call path.',
   'countercases':'Both actual C/C++ mutants compile underW4/WX. Missing-source-read skip is rejected at first zero store requiring prior unknown word write; initialize-failure bypass is rejected at MRET GP/SP/RA invariant. Each process actually exits1; no compile failure counted as rejection.'},
  'limits':['Candidate is public Dec2023V1.31 carrier133d3705, not proved original installed resident identity or physicalABI.',
   'Strict original carrier is unchanged and incomplete for final4B required read; later zero overwrite never justifies bypassing that read.',
   'Only a separate explicit synthetic unknown-value provider enables continuation; original carrier is never filled, modified or exported.',
   'RC_CLOCK and memory/MMIO/CSR/RETURN/MRET boundaries use synthetic providers. Hardware stack capacity, instruction coherence, IRQ contracts, Flash, BLE and actual timing remainunknown.',
   'The reset/RI APIs preserve declared register fields across ordinary callbacks; arbitrary physical aliases/ISR writes/callee contracts remain open.',
   'Actual native ROM UND remains unresolved; ADDRESS-WITNESS numeric40000 is no resident provider. No nativeBIN or hardware/OTA readiness claim.'],
  'synthetic_host_composition':True,'target_execution':False,'ISA_emulation':False,'physical':False,'physical_ABI_closed':False,'native_UND_closed':False,'OTA_ready':False,'network':False}
def main():
 global ROOT
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--repo-root',type=Path);a=p.parse_args()
 if a.repo_root:ROOT=a.repo_root.resolve()
 r=generate()
 if a.check:
  need(load(HERE/'review.json')==r,'exact current review replay');s=load(HERE/'seal.json');need(s['passed'],'scope seal pass')
  need({x['path'] for x in s['members']}=={q.relative_to(HERE).as_posix() for q in HERE.rglob('*') if q.is_file() and q.name!='seal.json'},'exact sealed member set')
  for x in s['members']:
   q=HERE/x['path'];need(q.stat().st_size==x['bytes'] and sha(q)==x['sha256'],'actual sealed bytes')
 else:(HERE/'review.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print(json.dumps({'passed':True,'readonly':a.check,'modes':2,'groups_per_mode':17,'assertions_per_mode':480259,'compiled_countercases':4,'parent_dependency_pins':12,'target_execution':False,'physical_ABI_closed':False}))
if __name__=='__main__':main()
