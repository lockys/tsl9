"""Generate a bounded manifest; never execute target code or modify stage."""
import pathlib,json,hashlib
w=pathlib.Path(__file__).resolve().parents[2]
s=w/'apk-analysis/tsl9-function-hardware/fifty-fourth-round'
files=[]
excluded_extensions={'.o','.obj','.exe','.pdb','.ilk','.idb','.lib','.exp','.su','.pyc'}
for p in sorted(s.rglob('*')):
 if not p.is_file():continue
 r=p.relative_to(s)
 if 'model-root' in r.parts or 'build' in r.parts or '__pycache__' in r.parts or p.suffix.lower() in excluded_extensions:continue
 b=p.read_bytes()
 files.append(dict(file=r.as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
names={x['file'] for x in files}
assert len(names)==len(files)
assert sum(n.startswith('prior-product/') for n in names)==14
for folder in ('independent-mode-contract','independent-mode-link'):
 assert folder+'/final-audit.json' in names
for mode in ('c','cpp'):
 assert 'native-red-input/src/target_mode_setup.c' in names
 for unit in ('target_feature_init','target_can_filters','target_scheduler_gpio','target_dispatch_control'):
  assert f'native-alias-red-input/{unit}/src/{unit}.c' in names
for name in ('candidate-evidence.json','destination-verification.json','destination-readonly-audit.json','projected-links-preflight.json','staged-readonly-audit.json','staged-verification.json','native-specs.json'):assert name in names
print(json.dumps(dict(schema='R54-analysis-package-manifest',destination=r'C:\Users\locky\Documents\projects\re-tsl9\analysis\round54',source=str(s),files=files,network=False,target_executed=False),indent=2))

