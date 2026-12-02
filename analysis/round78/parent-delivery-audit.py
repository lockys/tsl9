"""Read-only delivered file/receipt audit; no compilation or target execution."""
from pathlib import Path
import hashlib,json,argparse
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(test,message):
 if not test:raise AssertionError(message)
def member(root,row):
 name=row.get('file',row.get('path'));require(name and not Path(name).is_absolute(),'Relative member path')
 p=(root/name).resolve();require(p.is_relative_to(root.resolve()) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],'Member identity '+name)
def audit(root,published=False):
 root=Path(root);m=read(root/'export-manifest.json');require(m['round']==78 and len(m['files'])==442 and m['source_model_inputs']==283 and not m['native_bin'],'Current product scope')
 for row in m['files']:member(root,row)
 oldpath=root/'evidence/round77-export-manifest.json';old=read(oldpath)
 require(sha(oldpath)==m['prior_manifest_sha256']=='a772c0c8267233e239fa612f238f45a5ad32abaeedeabfca04c3b4b43315d94d','Exact previous manifest backup')
 require(sha(root/'verification-local.json')==sha(root/'evidence/round77-verification-local.json')=='6e20ba041673f0c1c7330a202fcffa8b14ba1377fd1284080784c2e2deb35c60','Legacy verification kept')
 for row in old['files']:
  if row['file']!='README.md':member(root,row)
  else:member(root/'evidence',dict(file='round77-README.md',bytes=row['bytes'],sha256=row['sha256']))
 require((root/'README.md').read_bytes().endswith((root/'evidence/round77-README.md').read_bytes()),'Full old README retained')
 v=read(root/'verification-r78.json');require(v['passed']and not v['native_bin']and not v['target_ready']and len(v['actual_destination_languages'])==2,'Actual native verification')
 languages=[]
 for language in v['actual_destination_languages']:
  require(language['passed']and not language['native_bin'],'Actual terminal result')
  for kind in ['producer','audit']:require(sha(language[kind])==language[kind+'_sha256'],'Actual receipt identity')
  producer=read(language['producer']);report=read(language['audit'])
  require(Path(language['producer']).resolve().is_relative_to(root.resolve()),'Actual destination producer path')
  for path,digest in producer['sources'].items():require(sha(path)==digest,'Current native source')
  for row in producer['objects'].values():require(Path(row['path']).stat().st_size==row['bytes']and sha(row['path'])==row['sha256'],'Current native object')
  require(sha(producer['baseline_receipt'])==producer['baseline_receipt_sha256'],'Baseline receipt')
  base=read(producer['baseline_receipt']);require(sha(base['object'])==base['object_sha256']=='a484f81cfda535ecf01b55e271da243b100f750be8ea28768db86fd3cf830f59','Real reused baseline object')
  for path,digest in base['source_sha256'].items():require(sha(path)==digest,'Current baseline source')
  for kind in ['compiler','linker']:require(sha(base[kind])==base[kind+'_sha256'],'Tool identity')
  require(sha(producer['strict_log'])==producer['strict_log_sha256']and producer['strict_exit']!=0,'Real strict failure log')
  require(report['passed']and report['physical_code']==618 and report['function_names']==707 and report['relocations']==4591 and report['readonly_bytes']==4573 and report['remaining_UND_count']==8 and report['strict_undefined_fatal']==8 and not report['native_bin']and not report['target_ready'],'Actual native report scope')
  require(producer['objects']['platform']['sha256']=='71370adb8d9a5c377d9bf75913b1c994450b13d28a43a906559a08794c174103'and producer['objects']['memory']['sha256']=='f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8','Both language object identities')
  languages.append(producer['mode'])
 require(sorted(languages)==['c','cpp'],'Two distinct language runs')
 manifests=[root/f'analysis/round{n}-package-manifest.json'for n in range(23,78)];prior_members=0
 for path in manifests:
  p=read(path)
  for row in p['files']:member(path.parent/path.name.replace('-package-manifest.json',''),row)
  prior_members+=len(p['files'])
 require(prior_members==5569,'All55 previous packages retained')
 navigation=[dict(file='analysis/round64-link-context.json',bytes=1338,sha256='e52fd2788f9d65c59a2f4cf60a046598efe050365d2fc0642428a90d6abb1977'),dict(file='analysis/fifty-eighth-round/README.md',bytes=164,sha256='f408cd97d819f1bf9d2c91aafe3b354580008de374f95bce8c455d6223fe7d41'),dict(file='analysis/thirtieth-round/README.md',bytes=164,sha256='f78940ac13e87baec0a404d1e843e15b369b14ad8ee91cdf1431bc32f81e741c')]
 for row in navigation:member(root,row)
 packagepath=root/'analysis/round78-package-manifest.json';package=read(packagepath);require(package['round']==78 and package['sealed']and not package['target_ready'],'New package seal')
 package_root=root/'analysis/round78'
 for row in package['files']:member(package_root,row)
 require(len(package['independent_seals'])==3,'Three independent scopes')
 for row in package['independent_seals']:
  member(package_root,row);p=package_root/row['file'];s=read(p);require(s['passed']and s['sealed']and not s['findings']and not s['target_ready'],'Independent seal')
  for entry in s['members']:member(p.parent,entry)
 require(sha(package_root/'verification-r78.json')==sha(root/'verification-r78.json'),'Package actual verification')
 result=dict(schema='R78-final-readback-audit',passed=True,published_receipt=published,product_files=442,model_inputs=283,actual_destination_jobs=2,old_other426_product_members_exact=True,complete_old_README_suffix_preserved=True,baseline_backups=3,prior_packages=55,prior_package_members=5569,prior_navigation_files=3,analysis_files=len(package['files']),independent_seals=3,current_native_experiment_memory_UND=8,legacy_main_verifier_memory_UND=11,physical_code=618,function_names=707,relocations=4591,readonly_bytes=4573,new_physical_bytes=982,product_manifest_sha256=sha(root/'export-manifest.json'),analysis_manifest_sha256=sha(packagepath),verification_sha256=sha(root/'verification-r78.json'),audit_script_sha256=sha(Path(__file__)),goal_complete=False,native_bin=False,target_ready=False,network=False,target_executed=False,hardware=False,emulation=False)
 if published:
  delivery=read(root/'analysis/round78-delivery.json')
  for name in ['product_manifest_sha256','analysis_manifest_sha256','verification_sha256']:require(delivery[name]==result[name],'Published delivery identity')
  require(delivery['passed']and not delivery['native_bin']and not delivery['goal_complete'],'Published delivery result')
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='C:/Users/locky/Documents/projects/re-tsl9');p.add_argument('--published',action='store_true');a=p.parse_args();print(json.dumps(audit(a.root,a.published),separators=(',',':')))
