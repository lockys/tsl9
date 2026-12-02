"""Offline R81 product/package metadata patches and final read-only audit."""
from pathlib import Path
import argparse,difflib,hashlib,json,re
W=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent
R=W/'apk-analysis/tsl9-function-hardware/eighty-first-round';S=R/'model-root';P=R/'prior-product'
D=Path('C:/Users/locky/Documents/projects/re-tsl9');prefix='experiments/tsl9-lookup-domain-closure/'
changed=['README.md']+[prefix+x for x in ['README.md','audit-native.py','layout/closure.json','verify-native.ps1']]
added=[prefix+'src/target_stack_address_r81.'+x for x in ['c','h']]
backups=['evidence/round80-preimage/'+x for x in changed+['export-manifest.json','verification-r80.json']]
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,message):
 if not ok:raise AssertionError(message)
def member(root,row):
 name=row.get('file',row.get('path'));require(name and not Path(name).is_absolute(),'Relative member')
 q=(Path(root)/name).resolve();require(q.is_relative_to(Path(root).resolve()) and q.stat().st_size==row['bytes'] and sha(q)==row['sha256'],'Member identity '+name)
def checkseal(path):
 pins={'independent-carrier-coverage': '873febebf7e99c41c05a058fc2ac40ef3d3992eb3377feb2441d3f50695aefe8', 'independent-reset-address-contract': 'b8566ccb3a53e9bb3a7f225c7b17701bc3c38b88da89ac0f41f0ab36e656aa99', 'independent-native-migration-review': 'fc5e56fddb226a2dea93a14a14d94f843163b029eff9d2e910fd7f05cf7c282c'}
 scope=Path(path).parent.name;require(sha(path)==pins[scope],'Exact original independent seal identity')
 q=read(path);require(q['passed'] and q['sealed'] and not q['target_ready'],'Independent sealed status')
 if scope=='independent-carrier-coverage':
  require(q['finding_status']=='bounded-negative-not-target-completion' and not q['forbidden_operations_performed'],'Bounded negative findings are facts, not error findings')
 else:require(not q['findings'],'No independent error findings')
 for row in q['members']:member(Path(path).parent,row)
def verification():
 jobs=[read(R/f'destination-native-{m}.json') for m in ['c','cpp']]
 for mode,j in zip(['c','cpp'],jobs):
  require(j['passed'] and j['mode']==mode and not j['native_bin'] and not j['target_ready'],'Actual terminal native run')
  for kind in ['producer','audit']:require(sha(j[kind])==j[kind+'_sha256'],'Actual receipt identity')
  p=read(j['producer']);a=read(j['audit']);require(Path(j['producer']).resolve().is_relative_to(D.resolve()) and len(p['sources'])==19,'Destination source guards')
  for path,digest in p['sources'].items():require(sha(path)==digest,'Current destination source')
  for row in p['objects'].values():require(sha(row['path'])==row['sha256'],'Current destination object')
  require(a['passed'] and a['remaining_UND_count']==2 and a['readonly_bytes']==4685 and a['allocated_sections']==668 and a['relocations']==5654 and a['function_names']==771,'Actual audit result')
 require(jobs[0]['platform_sha256']==jobs[1]['platform_sha256'] and jobs[0]['memory_sha256']==jobs[1]['memory_sha256'],'Equal C/C++ objects')
 for j in jobs:
  staged=read(R/('stage-native-'+j['mode']+'.json'));require(staged['platform_sha256']==j['platform_sha256'] and staged['memory_sha256']==j['memory_sha256'],'Destination outputs equal independently reviewed stage')
 return dict(schema='R81-actual-destination-native-verification',passed=True,destination=str(D),actual_destination_languages=jobs,source_model_inputs=292,source_input_profile='273 unchanged legacy inputs plus19 guarded active experiment inputs',old_physical_code_preserved=618,r79_entry_views_preserved=41,r79_emission_regions_preserved=23,function_names=771,relocations=5654,new_physical_RO_bytes=0,original_initial_SP_literal=0x20010000,stack_address_only=True,stack_storage_allocated=False,physical_stack_validity_proved=False,conditional_BLE_view_bytes=1572,coalesced_union_bytes=2204,reused_RO_in_union=2152,readonly_bytes=4685,allocated_sections=668,remaining_memory_UND=2,legacy_main_verifier_memory_UND=11,physical_ROM_read_extent_proved=False,ROM_unit_and_no_overread='conditional candidate model; not proved',source_firmware='V4.1.00; distinct from screenshot V4.1.60',native_bin=False,target_ready=False,physical_hardware_proved=False,ROM_ABI_proved=False,IRQ_stack_proved=False,final_VMA_LMA_proved=False,ota_verified=False,goal_complete=False,network=False,target_executed=False,emulation=False,hardware=False)
def manifest():
 old=read(P/'export-manifest.json');v=read(S/'verification-r81.json')
 require(old['round']==80 and len(old['files'])==470 and v['passed'] and not v['native_bin'],'Baseline and actual tests')
 for row in old['files']:member(S/'evidence/round80-preimage' if row['file'] in changed else S,row)
 for name in changed+['export-manifest.json','verification-r80.json']:require(sha(S/'evidence/round80-preimage'/name)==sha(P/name),'Exact preimage backup')
 for name in ['README.md',prefix+'README.md']:require((S/name).read_bytes().endswith((P/name).read_bytes()),'Complete historical README suffix')
 names=sorted({r['file'] for r in old['files']}|set(added+backups+['verification-r81.json']));require(len(names)==480,'480 current product members')
 return dict(schema='TSL9-C-Cpp-reconstruction-export-R81',round=81,destination=str(D),source_model_inputs=292,source_model_input_profile='273 unchanged legacy plus19 guarded active native inputs',prior_manifest_sha256=sha(P/'export-manifest.json'),changed_prior_members=changed,backups=backups,legacy_verification_file='verification-local.json',previous_experiment_verification_file='verification-r80.json',current_experiment_verification_file='verification-r81.json',native_bin=False,target_ready=False,files=[dict(file=n,bytes=(S/n).stat().st_size,sha256=sha(S/n)) for n in names])
def package():
 root=T/'analysis-package';files=[dict(file=p.relative_to(root).as_posix(),bytes=p.stat().st_size,sha256=sha(p))for p in sorted(root.rglob('*'))if p.is_file()]
 require(25<len(files)<80,'Bounded package');seals=[x for x in files if x['file'].endswith('/final-audit.json')];require(len(seals)==3,'Three independent scopes')
 for row in seals:checkseal(root/row['file'])
 return dict(schema='R81-sealed-analysis-package',round=81,sealed=True,native_bin=False,target_ready=False,independent_seals=seals,files=files)
def audit(root,published=False):
 root=Path(root);m=read(root/'export-manifest.json');require(m['round']==81 and len(m['files'])==480 and m['source_model_inputs']==292 and not m['native_bin'] and not m['target_ready'],'Current product scope')
 for row in m['files']:member(root,row)
 pre=root/'evidence/round80-preimage';old=read(pre/'export-manifest.json');require(sha(pre/'export-manifest.json')==m['prior_manifest_sha256']=='ef69e7741af8e4271250f1a24cb5c56b1fcf35005d8a29690deda2454a133e44','R80 baseline manifest')
 require(m['changed_prior_members']==changed and m['backups']==backups,'Exact declared change scope')
 for row in old['files']:member(pre if row['file'] in changed else root,row)
 for name in ['README.md',prefix+'README.md']:require((root/name).read_bytes().endswith((pre/name).read_bytes()),'Both historical README suffixes')
 require(sha(root/'verification-r80.json')==sha(pre/'verification-r80.json')=='12ad7bc7927135214abf8b0e63b523b2e7735226bc7e40185f02f801aa0f303c','Previous verification unchanged')
 require(sha(root/'verification-local.json')=='6e20ba041673f0c1c7330a202fcffa8b14ba1377fd1284080784c2e2deb35c60','Legacy verification unchanged')
 v=read(root/'verification-r81.json');require(v['passed'] and not v['native_bin'] and not v['target_ready'] and len(v['actual_destination_languages'])==2,'Actual destination verification')
 modes=[];objects=[]
 for j in v['actual_destination_languages']:
  require(j['passed'] and not j['native_bin'],'Terminal native result')
  for kind in ['producer','audit']:require(sha(j[kind])==j[kind+'_sha256'],'Destination receipt identity')
  p=read(j['producer']);a=read(j['audit']);require(Path(j['producer']).resolve().is_relative_to(root.resolve()) and p['schema']=='R81-native-closure-producer' and len(p['sources'])==19,'Actual native producer')
  for path,digest in p['sources'].items():require(sha(path)==digest,'Current native source')
  for row in p['objects'].values():require(Path(row['path']).stat().st_size==row['bytes'] and sha(row['path'])==row['sha256'],'Native object identity')
  require(sha(p['baseline_receipt'])==p['baseline_receipt_sha256'],'Original baseline receipt')
  b=read(p['baseline_receipt']);require(sha(b['object'])==b['object_sha256']=='a484f81cfda535ecf01b55e271da243b100f750be8ea28768db86fd3cf830f59','Original native platform')
  for path,digest in b['source_sha256'].items():require(sha(path)==digest,'Unchanged original native source')
  for tool in ['compiler','linker']:require(sha(b[tool])==b[tool+'_sha256'],'Native tool identity')
  require(sha(p['objcopy'])==p['objcopy_sha256'],'Alias tool identity')
  require(sha(p['strict_log'])==p['strict_log_sha256'] and p['strict_exit']!=0,'Real strict link failure')
  missing=sorted(set(re.findall(r'undefined symbol: ([^\r\n]+)',Path(p['strict_log']).read_text())))
  require(missing==a['remaining_UND']==['__tsl9_opaque_address_19d10','__tsl9_rom_entry'],'Two real fatal obligations')
  require(a['passed'] and a['function_names']==771 and a['relocations']==5654 and a['readonly_bytes']==4685 and a['allocated_sections']==668 and a['conditional_BLE_view_bytes']==1572 and a['new_readonly_bytes']==0 and a['original_initial_SP_literal']==0x20010000 and a['stack_symbol_is_address_only'] and not a['stack_storage_allocated'] and not a['physical_stack_validity_proved'] and a['remaining_UND_count']==2 and a['strict_undefined_fatal']==2 and not a['native_bin'] and not a['target_ready'],'Native static evidence scope')
  modes.append(p['mode']);objects.append((p['objects']['platform']['sha256'],p['objects']['memory']['sha256']))
 require(sorted(modes)==['c','cpp'] and objects[0]==objects[1],'Equal two-language outputs')
 require(objects[0]==('b03e558f5779283a68030cb9ee9a98935f71355f478e309aa7701caf0af67ef4','e60e2df377b398c564e18203de2669da62cb8745309eeb29061aa1c17ff04eab'),'Reviewed stage and destination outputs equal')
 prior_members=0
 for n in range(23,81):
  q=read(root/f'analysis/round{n}-package-manifest.json')
  for row in q['files']:member(root/f'analysis/round{n}',row)
  prior_members+=len(q['files'])
 require(prior_members==5714,'58 prior packages retained')
 nav=[dict(file='analysis/round64-link-context.json',bytes=1338,sha256='e52fd2788f9d65c59a2f4cf60a046598efe050365d2fc0642428a90d6abb1977'),dict(file='analysis/fifty-eighth-round/README.md',bytes=164,sha256='f408cd97d819f1bf9d2c91aafe3b354580008de374f95bce8c455d6223fe7d41'),dict(file='analysis/thirtieth-round/README.md',bytes=164,sha256='f78940ac13e87baec0a404d1e843e15b369b14ad8ee91cdf1431bc32f81e741c')]
 for row in nav:member(root,row)
 pp=root/'analysis/round81-package-manifest.json';q=read(pp);require(q['round']==81 and q['sealed'] and not q['native_bin'] and len(q['independent_seals'])==3,'Current analysis package')
 for row in q['files']:member(root/'analysis/round81',row)
 for row in q['independent_seals']:member(root/'analysis/round81',row);checkseal(root/'analysis/round81'/row['file'])
 require(sha(root/'analysis/round81/verification-r81.json')==sha(root/'verification-r81.json'),'Packaged actual verification')
 result=dict(schema='R81-final-readback-audit',passed=True,published_receipt=published,product_files=480,model_inputs=292,actual_destination_jobs=2,unchanged_prior_product_members=465,changed_prior_members_archived=5,baseline_backups=7,prior_packages=58,prior_package_members=5714,prior_navigation_files=3,analysis_files=len(q['files']),independent_seals=3,new_RO_bytes=0,original_initial_SP_literal=0x20010000,stack_address_only=True,stack_storage_allocated=False,physical_stack_validity_proved=False,readonly_bytes=4685,allocated_sections=668,function_names=771,relocations=5654,current_native_experiment_memory_UND=2,legacy_main_verifier_memory_UND=11,conditional_BLE_view_bytes=1572,physical_ROM_read_extent_proved=False,platform_sha256=objects[0][0],memory_sha256=objects[0][1],product_manifest_sha256=sha(root/'export-manifest.json'),analysis_manifest_sha256=sha(pp),verification_sha256=sha(root/'verification-r81.json'),audit_script_sha256=sha(Path(__file__)),native_bin=False,target_ready=False,goal_complete=False,network=False,target_executed=False,hardware=False,emulation=False)
 if published:
  receipt=read(root/'analysis/round81-delivery.json')
  for name in ['product_manifest_sha256','analysis_manifest_sha256','verification_sha256']:require(receipt[name]==result[name],'Published receipt identity')
  require(receipt['passed'] and not receipt['native_bin'] and not receipt['goal_complete'],'Published receipt status')
 return result
def patch(path,data):
 body=json.dumps(data,indent=2)+'\n'
 if path.exists():
  diff=list(difflib.unified_diff(path.read_text(encoding='utf-8-sig').splitlines(),body.splitlines(),n=2));require(bool(diff),'Nonempty metadata change')
  part='*** Update File: '+path.as_posix()+'\n'+''.join(('@@'if l.startswith('@@')else l)+'\n'for l in diff[2:])
 else:part='*** Add File: '+path.as_posix()+'\n'+''.join('+'+l+'\n'for l in body.splitlines())
 return '*** Begin Patch\n'+part+'*** End Patch\n'
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['verification','manifest','package','audit','receipt']);p.add_argument('--root',default=str(D));p.add_argument('--published',action='store_true');a=p.parse_args()
 if a.mode=='audit':print(json.dumps(audit(a.root,a.published),separators=(',',':')))
 else:
  data={'verification':verification,'manifest':manifest,'package':package,'receipt':lambda:audit(a.root)}[a.mode]()
  path={'verification':S/'verification-r81.json','manifest':S/'export-manifest.json','package':T/'package-manifest.json','receipt':T/'delivery.json'}[a.mode]
  print(json.dumps(dict(patch=patch(path,data),mode=a.mode,files=len(data.get('files',[])))))
