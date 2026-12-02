"""Read-only current-product, original preimage and static-receipt validation."""
from pathlib import Path
import hashlib,json,argparse,re
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(ok,message):
 if not ok:raise AssertionError(message)
def member(root,row):
 root=Path(root);name=row.get('file',row.get('path'));require(name and not Path(name).is_absolute(),'Relative member')
 path=(root/name).resolve();require(path.is_relative_to(root.resolve()) and path.stat().st_size==row['bytes'] and sha(path)==row['sha256'],'Member identity '+name)
def seal(path):
 s=read(path)
 if Path(path).name=='seal.json':
  require(sha(path)=='0e08b099598e28cfe9cdff1230ad6e17855b8dc59da88d0d5ab4efe2d565a9b7','Original code-contract seal')
  require(read(Path(path).parent/'check.json')['passed'],'Code contract check')
  rows=s['files']
 else:
  require(s['passed'] and s['sealed'] and not s['findings'] and not s.get('target_ready',False),'Independent review result');rows=s['members']
 for row in rows:member(Path(path).parent,row)
def audit(root,published=False):
 root=Path(root);m=read(root/'export-manifest.json')
 require(m['round']==79 and len(m['files'])==458 and m['source_model_inputs']==288 and not m['native_bin'] and not m['target_ready'],'Current product scope')
 for row in m['files']:member(root,row)
 pre=root/'evidence/round78-preimage';old=read(pre/'export-manifest.json')
 require(sha(pre/'export-manifest.json')==m['prior_manifest_sha256']=='5e69f96123849b04341fa60a14b6068a14edc27ee702448a82f6056b0f1db3f7','Previous manifest')
 changed=m['changed_prior_members'];require(len(changed)==8 and len(m['backups'])==10,'Declared update scope')
 for row in old['files']:member(pre if row['file'] in changed else root,row)
 for name in ['README.md','experiments/tsl9-lookup-domain-closure/README.md']:require((root/name).read_bytes().endswith((pre/name).read_bytes()),'Complete previous README suffix')
 require(sha(root/'verification-r78.json')==sha(pre/'verification-r78.json')=='bba3f41198a87a24447ba2a2cf76026ca0c2f5791f4667296f9ff6388cd7badd','Historical R78 verification unchanged')
 require(sha(root/'verification-local.json')=='6e20ba041673f0c1c7330a202fcffa8b14ba1377fd1284080784c2e2deb35c60','Legacy verification unchanged')
 v=read(root/'verification-r79.json');require(v['passed'] and not v['native_bin'] and not v['target_ready'] and len(v['actual_destination_languages'])==2,'Actual destination terminal verification')
 modes=[]
 for job in v['actual_destination_languages']:
  require(job['passed'] and not job['native_bin'],'Terminal language result')
  for kind in ['producer','audit']:require(sha(job[kind])==job[kind+'_sha256'],'Current receipt identity')
  producer=read(job['producer']);a=read(job['audit']);require(Path(job['producer']).resolve().is_relative_to(root.resolve()),'Actual destination producer')
  require(len(producer['sources'])==15,'Fifteen source guards')
  for path,digest in producer['sources'].items():require(sha(path)==digest,'Current native source')
  for row in producer['objects'].values():require(Path(row['path']).stat().st_size==row['bytes'] and sha(row['path'])==row['sha256'],'Native object identity')
  require(sha(producer['baseline_receipt'])==producer['baseline_receipt_sha256'],'Baseline receipt identity')
  base=read(producer['baseline_receipt']);require(sha(base['object'])==base['object_sha256']=='a484f81cfda535ecf01b55e271da243b100f750be8ea28768db86fd3cf830f59','Existing original platform')
  for path,digest in base['source_sha256'].items():require(sha(path)==digest,'Original source guard')
  for tool in ['compiler','linker']:require(sha(base[tool])==base[tool+'_sha256'],'Original tool identity')
  require(sha(producer['objcopy'])==producer['objcopy_sha256'],'Alias tool identity')
  require(sha(producer['strict_log'])==producer['strict_log_sha256'] and producer['strict_exit']!=0,'Real strict link failure')
  actual=sorted(set(re.findall(r'undefined symbol: ([^\r\n]+)',Path(producer['strict_log']).read_text())))
  expected=['__tsl9_ble_event_ro_1a2d0','__tsl9_opaque_address_19d10','__tsl9_rom_entry','__tsl9_stack_top']
  require(actual==a['remaining_UND']==expected,'All four obligations remain fatal')
  require(a['passed'] and a['old_physical_code_preserved']==618 and a['old_function_names_preserved']==707 and a['new_emission_regions']==23 and a['new_entry_views']==41 and a['new_original_code_bytes']==9868 and a['new_original_instructions']==3323 and a['function_names']==771 and a['relocations']==5654 and a['new_relocations']==1063 and a['readonly_bytes']==4633 and a['allocated_sections']==675 and a['remaining_UND_count']==4 and a['strict_undefined_fatal']==4 and not a['native_bin'] and not a['target_ready'],'Native audit facts')
  require(producer['objects']['platform']['sha256']=='b606f15097b90f0d17c56a8a42f48c47da4028d1d2561ff21504b8ec672f8241' and producer['objects']['memory']['sha256']=='1a4da597a1314e35b185e807729a19a4960269e07b4386fdee64db0115cce1cc','Equal C/C++ output')
  modes.append(producer['mode'])
 require(sorted(modes)==['c','cpp'],'Two distinct language jobs')
 prior_members=0
 for n in range(23,79):
  path=root/f'analysis/round{n}-package-manifest.json';package=read(path)
  for row in package['files']:member(root/f'analysis/round{n}',row)
  prior_members+=len(package['files'])
 require(prior_members==5608,'All56 prior analysis packages')
 navigation=[dict(file='analysis/round64-link-context.json',bytes=1338,sha256='e52fd2788f9d65c59a2f4cf60a046598efe050365d2fc0642428a90d6abb1977'),dict(file='analysis/fifty-eighth-round/README.md',bytes=164,sha256='f408cd97d819f1bf9d2c91aafe3b354580008de374f95bce8c455d6223fe7d41'),dict(file='analysis/thirtieth-round/README.md',bytes=164,sha256='f78940ac13e87baec0a404d1e843e15b369b14ad8ee91cdf1431bc32f81e741c')]
 for row in navigation:member(root,row)
 packagepath=root/'analysis/round79-package-manifest.json';package=read(packagepath)
 require(package['round']==79 and package['sealed'] and not package['native_bin'] and not package['target_ready'],'Current analysis package')
 package_root=root/'analysis/round79'
 for row in package['files']:member(package_root,row)
 require(len(package['independent_seals'])==5,'Five independent scopes')
 for row in package['independent_seals']:member(package_root,row);seal(package_root/row['file'])
 require(sha(package_root/'verification-r79.json')==sha(root/'verification-r79.json'),'Published verification copy')
 result=dict(schema='R79-final-readback-audit',passed=True,published_receipt=published,product_files=458,model_inputs=288,actual_destination_jobs=2,unchanged_old_product_members=434,changed_prior_members_archived=8,complete_old_README_suffixes_preserved=2,baseline_backups=10,prior_packages=56,prior_package_members=5608,prior_navigation_files=3,analysis_files=len(package['files']),independent_seals=5,current_native_experiment_memory_UND=4,legacy_main_verifier_memory_UND=11,old_physical_code=618,new_entry_views=41,new_emission_regions=23,function_names=771,relocations=5654,readonly_bytes=4633,product_manifest_sha256=sha(root/'export-manifest.json'),analysis_manifest_sha256=sha(packagepath),verification_sha256=sha(root/'verification-r79.json'),audit_script_sha256=sha(Path(__file__)),goal_complete=False,native_bin=False,target_ready=False,network=False,target_executed=False,hardware=False,emulation=False)
 if published:
  delivery=read(root/'analysis/round79-delivery.json')
  for name in ['product_manifest_sha256','analysis_manifest_sha256','verification_sha256']:require(delivery[name]==result[name],'Published receipt identity')
  require(delivery['passed'] and not delivery['native_bin'] and not delivery['goal_complete'],'Published result')
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='C:/Users/locky/Documents/projects/re-tsl9');p.add_argument('--published',action='store_true');a=p.parse_args();print(json.dumps(audit(a.root,a.published),separators=(',',':')))
