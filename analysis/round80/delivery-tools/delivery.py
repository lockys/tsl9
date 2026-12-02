"""Offline R80 product/package metadata patches and final read-only audit."""
from pathlib import Path
import argparse,difflib,hashlib,json,re
W=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent
R=W/'apk-analysis/tsl9-function-hardware/eightieth-round';S=R/'model-root';P=R/'prior-product'
D=Path('C:/Users/locky/Documents/projects/re-tsl9');prefix='experiments/tsl9-lookup-domain-closure/'
changed=['README.md']+[prefix+x for x in ['README.md','audit-native.py','layout/closure.json','layout/coalesce-ro.ld','layout/runtime-known-memory.ld','verify-native.ps1']]
added=[prefix+'src/target_ble_compare_view_r80.'+x for x in ['c','h']]
backups=['evidence/round79-preimage/'+x for x in changed+['export-manifest.json','verification-r79.json']]
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,message):
 if not ok:raise AssertionError(message)
def member(root,row):
 name=row.get('file',row.get('path'));require(name and not Path(name).is_absolute(),'Relative member')
 q=(Path(root)/name).resolve();require(q.is_relative_to(Path(root).resolve()) and q.stat().st_size==row['bytes'] and sha(q)==row['sha256'],'Member identity '+name)
def checkseal(path):
 pins={'independent-ble-index-contract':'8407743eba751f4d9214c710aaee57c0e31f55c0749c35e64d68ece1777f1562','independent-ble-overlap-contract':'e942dd3e61e2392bedb3cccd08deba0523f7263d60b78c99f465b913167cae26','independent-native-migration-review':'d7bc2dea581a5a18796d2ccb49a62d38f8b8c7a08c8791d4dcc8e894ea6cb71d'}
 require(sha(path)==pins[Path(path).parent.name],'Exact original independent seal identity')
 q=read(path);require(q['passed'],'Independent passed result')
 if q['schema']=='R80-independent-BLE-overlap-final-audit-v1':
  require(sha(path)=='e942dd3e61e2392bedb3cccd08deba0523f7263d60b78c99f465b913167cae26' and q['conditional'] and not q['physical_read_extent_proved'],'Pinned overlap seal format');rows=q['files']
 else:
  require(q['sealed'] and not q['findings'] and not q.get('target_ready',False),'Independent sealed result');rows=q['members']
 for row in rows:member(Path(path).parent,row)
def verification():
 jobs=[read(R/f'destination-native-{m}.json') for m in ['c','cpp']]
 for mode,j in zip(['c','cpp'],jobs):
  require(j['passed'] and j['mode']==mode and not j['native_bin'] and not j['target_ready'],'Actual terminal native run')
  for kind in ['producer','audit']:require(sha(j[kind])==j[kind+'_sha256'],'Actual receipt identity')
  p=read(j['producer']);a=read(j['audit']);require(Path(j['producer']).resolve().is_relative_to(D.resolve()) and len(p['sources'])==17,'Destination source guards')
  for path,digest in p['sources'].items():require(sha(path)==digest,'Current destination source')
  for row in p['objects'].values():require(sha(row['path'])==row['sha256'],'Current destination object')
  require(a['passed'] and a['remaining_UND_count']==3 and a['readonly_bytes']==4685 and a['allocated_sections']==668 and a['relocations']==5654 and a['function_names']==771,'Actual audit result')
 require(jobs[0]['platform_sha256']==jobs[1]['platform_sha256'] and jobs[0]['memory_sha256']==jobs[1]['memory_sha256'],'Equal C/C++ objects')
 for j in jobs:
  staged=read(R/('stage-native-'+j['mode']+'.json'));require(staged['platform_sha256']==j['platform_sha256'] and staged['memory_sha256']==j['memory_sha256'],'Destination outputs equal independently reviewed stage')
 return dict(schema='R80-actual-destination-native-verification',passed=True,destination=str(D),actual_destination_languages=jobs,source_model_inputs=290,source_input_profile='273 unchanged legacy inputs plus17 guarded active experiment inputs',old_physical_code_preserved=618,r79_entry_views_preserved=41,r79_emission_regions_preserved=23,function_names=771,relocations=5654,new_physical_RO_bytes=52,conditional_BLE_view_bytes=1572,coalesced_union_bytes=2204,reused_RO_in_union=2152,readonly_bytes=4685,allocated_sections=668,remaining_memory_UND=3,legacy_main_verifier_memory_UND=11,physical_ROM_read_extent_proved=False,ROM_unit_and_no_overread='conditional candidate model; not proved',source_firmware='V4.1.00; distinct from screenshot V4.1.60',native_bin=False,target_ready=False,physical_hardware_proved=False,ROM_ABI_proved=False,IRQ_stack_proved=False,final_VMA_LMA_proved=False,ota_verified=False,goal_complete=False,network=False,target_executed=False,emulation=False,hardware=False)
def manifest():
 old=read(P/'export-manifest.json');v=read(S/'verification-r80.json')
 require(old['round']==79 and len(old['files'])==458 and v['passed'] and not v['native_bin'],'Baseline and actual tests')
 for row in old['files']:member(S/'evidence/round79-preimage' if row['file'] in changed else S,row)
 for name in changed+['export-manifest.json','verification-r79.json']:require(sha(S/'evidence/round79-preimage'/name)==sha(P/name),'Exact preimage backup')
 for name in ['README.md',prefix+'README.md']:require((S/name).read_bytes().endswith((P/name).read_bytes()),'Complete historical README suffix')
 names=sorted({r['file'] for r in old['files']}|set(added+backups+['verification-r80.json']));require(len(names)==470,'470 current product members')
 return dict(schema='TSL9-C-Cpp-reconstruction-export-R80',round=80,destination=str(D),source_model_inputs=290,source_model_input_profile='273 unchanged legacy plus17 guarded active native inputs',prior_manifest_sha256=sha(P/'export-manifest.json'),changed_prior_members=changed,backups=backups,legacy_verification_file='verification-local.json',previous_experiment_verification_file='verification-r79.json',current_experiment_verification_file='verification-r80.json',native_bin=False,target_ready=False,files=[dict(file=n,bytes=(S/n).stat().st_size,sha256=sha(S/n)) for n in names])
def package():
 root=T/'analysis-package';files=[dict(file=p.relative_to(root).as_posix(),bytes=p.stat().st_size,sha256=sha(p))for p in sorted(root.rglob('*'))if p.is_file()]
 require(25<len(files)<80,'Bounded package');seals=[x for x in files if x['file'].endswith('/final-audit.json')];require(len(seals)==3,'Three independent scopes')
 for row in seals:checkseal(root/row['file'])
 return dict(schema='R80-sealed-analysis-package',round=80,sealed=True,native_bin=False,target_ready=False,independent_seals=seals,files=files)
def audit(root,published=False):
 root=Path(root);m=read(root/'export-manifest.json');require(m['round']==80 and len(m['files'])==470 and m['source_model_inputs']==290 and not m['native_bin'] and not m['target_ready'],'Current product scope')
 for row in m['files']:member(root,row)
 pre=root/'evidence/round79-preimage';old=read(pre/'export-manifest.json');require(sha(pre/'export-manifest.json')==m['prior_manifest_sha256']=='fcf3085e1653e7984abf9e895e4337bf4e5ad07abbac06ecaa03c1ce0a0c5c94','R79 baseline manifest')
 require(m['changed_prior_members']==changed and m['backups']==backups,'Exact declared change scope')
 for row in old['files']:member(pre if row['file'] in changed else root,row)
 for name in ['README.md',prefix+'README.md']:require((root/name).read_bytes().endswith((pre/name).read_bytes()),'Both historical README suffixes')
 require(sha(root/'verification-r79.json')==sha(pre/'verification-r79.json')=='14002f1d71d82576dc6b09ffff8bb3391059f714d4441c9797d3e6498cc9f656','Previous verification unchanged')
 require(sha(root/'verification-local.json')=='6e20ba041673f0c1c7330a202fcffa8b14ba1377fd1284080784c2e2deb35c60','Legacy verification unchanged')
 v=read(root/'verification-r80.json');require(v['passed'] and not v['native_bin'] and not v['target_ready'] and len(v['actual_destination_languages'])==2,'Actual destination verification')
 modes=[];objects=[]
 for j in v['actual_destination_languages']:
  require(j['passed'] and not j['native_bin'],'Terminal native result')
  for kind in ['producer','audit']:require(sha(j[kind])==j[kind+'_sha256'],'Destination receipt identity')
  p=read(j['producer']);a=read(j['audit']);require(Path(j['producer']).resolve().is_relative_to(root.resolve()) and p['schema']=='R80-native-closure-producer' and len(p['sources'])==17,'Actual native producer')
  for path,digest in p['sources'].items():require(sha(path)==digest,'Current native source')
  for row in p['objects'].values():require(Path(row['path']).stat().st_size==row['bytes'] and sha(row['path'])==row['sha256'],'Native object identity')
  require(sha(p['baseline_receipt'])==p['baseline_receipt_sha256'],'Original baseline receipt')
  b=read(p['baseline_receipt']);require(sha(b['object'])==b['object_sha256']=='a484f81cfda535ecf01b55e271da243b100f750be8ea28768db86fd3cf830f59','Original native platform')
  for path,digest in b['source_sha256'].items():require(sha(path)==digest,'Unchanged original native source')
  for tool in ['compiler','linker']:require(sha(b[tool])==b[tool+'_sha256'],'Native tool identity')
  require(sha(p['objcopy'])==p['objcopy_sha256'],'Alias tool identity')
  require(sha(p['strict_log'])==p['strict_log_sha256'] and p['strict_exit']!=0,'Real strict link failure')
  missing=sorted(set(re.findall(r'undefined symbol: ([^\r\n]+)',Path(p['strict_log']).read_text())))
  require(missing==a['remaining_UND']==['__tsl9_opaque_address_19d10','__tsl9_rom_entry','__tsl9_stack_top'],'Three real fatal obligations')
  require(a['passed'] and a['function_names']==771 and a['relocations']==5654 and a['readonly_bytes']==4685 and a['allocated_sections']==668 and a['conditional_BLE_view_bytes']==1572 and a['new_readonly_bytes']==52 and a['remaining_UND_count']==3 and a['strict_undefined_fatal']==3 and not a['native_bin'] and not a['target_ready'],'Native static evidence scope')
  modes.append(p['mode']);objects.append((p['objects']['platform']['sha256'],p['objects']['memory']['sha256']))
 require(sorted(modes)==['c','cpp'] and objects[0]==objects[1],'Equal two-language outputs')
 require(objects[0]==('7471787af802e76ae5aa9e92fcfc80a275e599fafc30539ee7fb40a40d17aab0','32f5a12ed33ecae7068b816d3363dd3ff92e26f908df13b0ab326ccd40e4e96e'),'Reviewed stage and destination outputs equal')
 prior_members=0
 for n in range(23,80):
  q=read(root/f'analysis/round{n}-package-manifest.json')
  for row in q['files']:member(root/f'analysis/round{n}',row)
  prior_members+=len(q['files'])
 require(prior_members==5670,'57 prior packages retained')
 nav=[dict(file='analysis/round64-link-context.json',bytes=1338,sha256='e52fd2788f9d65c59a2f4cf60a046598efe050365d2fc0642428a90d6abb1977'),dict(file='analysis/fifty-eighth-round/README.md',bytes=164,sha256='f408cd97d819f1bf9d2c91aafe3b354580008de374f95bce8c455d6223fe7d41'),dict(file='analysis/thirtieth-round/README.md',bytes=164,sha256='f78940ac13e87baec0a404d1e843e15b369b14ad8ee91cdf1431bc32f81e741c')]
 for row in nav:member(root,row)
 pp=root/'analysis/round80-package-manifest.json';q=read(pp);require(q['round']==80 and q['sealed'] and not q['native_bin'] and len(q['independent_seals'])==3,'Current analysis package')
 for row in q['files']:member(root/'analysis/round80',row)
 for row in q['independent_seals']:member(root/'analysis/round80',row);checkseal(root/'analysis/round80'/row['file'])
 require(sha(root/'analysis/round80/verification-r80.json')==sha(root/'verification-r80.json'),'Packaged actual verification')
 result=dict(schema='R80-final-readback-audit',passed=True,published_receipt=published,product_files=470,model_inputs=290,actual_destination_jobs=2,unchanged_prior_product_members=451,changed_prior_members_archived=7,baseline_backups=9,prior_packages=57,prior_package_members=5670,prior_navigation_files=3,analysis_files=len(q['files']),independent_seals=3,new_RO_bytes=52,readonly_bytes=4685,allocated_sections=668,function_names=771,relocations=5654,current_native_experiment_memory_UND=3,legacy_main_verifier_memory_UND=11,conditional_BLE_view_bytes=1572,physical_ROM_read_extent_proved=False,platform_sha256=objects[0][0],memory_sha256=objects[0][1],product_manifest_sha256=sha(root/'export-manifest.json'),analysis_manifest_sha256=sha(pp),verification_sha256=sha(root/'verification-r80.json'),audit_script_sha256=sha(Path(__file__)),native_bin=False,target_ready=False,goal_complete=False,network=False,target_executed=False,hardware=False,emulation=False)
 if published:
  receipt=read(root/'analysis/round80-delivery.json')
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
  path={'verification':S/'verification-r80.json','manifest':S/'export-manifest.json','package':T/'package-manifest.json','receipt':T/'delivery.json'}[a.mode]
  print(json.dumps(dict(patch=patch(path,data),mode=a.mode,files=len(data.get('files',[])))))
