"""Derive product metadata patches from terminal destination receipts; offline."""
from pathlib import Path
import argparse, hashlib, json
W=Path(__file__).resolve().parents[2]
R=W/'apk-analysis/tsl9-function-hardware/seventy-ninth-round'
S=R/'model-root';P=R/'prior-product'
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
prefix='experiments/tsl9-lookup-domain-closure/'
changed=['README.md']+[prefix+s for s in ['README.md','audit-native.py','layout/closure.json','layout/coalesce-ro.ld','layout/runtime-known-memory.ld','src/target_lookup_domain_closure.c','verify-native.ps1']]
added=[prefix+s for s in ['layout/callback-native-plan.json','src/target_callback_native_r79.c','src/target_callback_native_r79.h','src/target_callback_tables_r79.c','src/target_callback_tables_r79.h']]
def patch(path,data):
 body=json.dumps(data,indent=2)+'\n'
 if path.exists():
  import difflib
  diff=list(difflib.unified_diff(path.read_text(encoding='utf-8-sig').splitlines(),body.splitlines(),n=2))
  return '*** Update File: '+path.as_posix()+'\n'+''.join(('@@' if line.startswith('@@') else line)+'\n' for line in diff[2:])
 return '*** Add File: '+path.as_posix()+'\n'+''.join('+'+line+'\n' for line in body.splitlines())
def verification():
 jobs=[read(R/f'destination-native-{mode}.json') for mode in ['c','cpp']]
 for mode,job in zip(['c','cpp'],jobs):
  assert job['passed'] and job['mode']==mode and not job['native_bin'] and not job['target_ready']
  for kind in ['producer','audit']:assert sha(job[kind])==job[kind+'_sha256']
  p=read(job['producer']);a=read(job['audit'])
  assert len(p['sources'])==15 and a['passed'] and a['new_entry_views']==41 and a['new_emission_regions']==23 and a['relocations']==5654 and a['remaining_UND_count']==4
  assert Path(job['producer']).resolve().is_relative_to(Path('C:/Users/locky/Documents/projects/re-tsl9').resolve())
  for path,digest in p['sources'].items():assert sha(path)==digest
  for item in p['objects'].values():assert sha(item['path'])==item['sha256']
 assert jobs[0]['platform_sha256']==jobs[1]['platform_sha256']=='b606f15097b90f0d17c56a8a42f48c47da4028d1d2561ff21504b8ec672f8241'
 assert jobs[0]['memory_sha256']==jobs[1]['memory_sha256']=='1a4da597a1314e35b185e807729a19a4960269e07b4386fdee64db0115cce1cc'
 return dict(schema='R79-actual-destination-native-verification',passed=True,destination='C:/Users/locky/Documents/projects/re-tsl9',baseline=dict(round=77,reused_verified_platform=True,source_and_object_hashes_rechecked=True,main_verifier_unchanged=True,main_verifier_memory_UND=11),actual_destination_languages=jobs,old_physical_code_preserved=618,old_function_names_preserved=707,new_entry_views=41,new_emission_regions=23,new_original_code_bytes=9868,new_original_instructions=3323,function_names=771,relocations=5654,new_relocations=1063,readonly_bytes=4633,allocated_sections=675,current_native_experiment_memory_UND=4,source_model_inputs=288,conditional_12B_identity_and_type='unknown; copy count depends on valid nonwrapping stack and destination conditions',source_firmware='V4.1.00; screenshot V4.1.60 is distinct',original_source_prototypes_recovered=False,source_object_extents_proved=False,physical_hardware_proved=False,ROM_ABI_proved=False,IRQ_stack_proved=False,final_VMA_LMA_proved=False,ota_verified=False,native_bin=False,target_ready=False,goal_complete=False,network=False,target_executed=False,hardware=False,emulation=False)
def manifest():
 old=read(P/'export-manifest.json');v=read(S/'verification-r79.json')
 assert old['round']==78 and len(old['files'])==442 and v['passed'] and not v['target_ready']
 for row in old['files']:
  path=S/row['file'];backup=S/'evidence/round78-preimage'/row['file']
  if row['file'] in changed:assert sha(backup)==row['sha256'] and path.exists()
  else:assert sha(path)==row['sha256'] and path.stat().st_size==row['bytes']
 for name in ['README.md',prefix+'README.md']:assert (S/name).read_bytes().endswith((P/name).read_bytes())
 backups=['evidence/round78-preimage/'+name for name in changed+['export-manifest.json','verification-r78.json']]
 for name in changed+['export-manifest.json','verification-r78.json']:assert sha(S/'evidence/round78-preimage'/name)==sha(P/name)
 names=sorted({r['file'] for r in old['files']}|set(added+backups+['verification-r79.json']))
 assert len(names)==458
 return dict(schema='TSL9-C-Cpp-reconstruction-export-R79',round=79,destination='C:/Users/locky/Documents/projects/re-tsl9',source_model_inputs=288,source_model_input_profile='273 unchanged legacy inputs plus15 guarded C/H/PS/PY/LD/JSON experiment inputs; legacy main verifier unchanged',prior_manifest_sha256=sha(P/'export-manifest.json'),changed_prior_members=changed,backups=backups,legacy_verification_file='verification-local.json',previous_experiment_verification_file='verification-r78.json',current_experiment_verification_file='verification-r79.json',native_bin=False,target_ready=False,files=[dict(file=name,bytes=(S/name).stat().st_size,sha256=sha(S/name)) for name in names])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('kind',choices=['verification','manifest']);a=p.parse_args()
 data=verification() if a.kind=='verification' else manifest();path=S/('verification-r79.json' if a.kind=='verification' else 'export-manifest.json')
 print(json.dumps(dict(patch='*** Begin Patch\n'+patch(path,data)+'*** End Patch\n',kind=a.kind,files=len(data.get('files',[])))))
