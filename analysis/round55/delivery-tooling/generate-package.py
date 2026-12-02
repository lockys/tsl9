"""Read-only bounded analysis manifest generation; no target execution."""
import pathlib,json,hashlib
w=pathlib.Path(__file__).resolve().parents[2]
s=w/'apk-analysis/tsl9-function-hardware/fifty-fifth-round'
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
assert sum(n.startswith('prior-product/') for n in names)==8
for folder in ('independent-service-events-contract','independent-service-events-link'):assert folder+'/final-audit.json' in names
for name in ('native-red-input/src/target_ble_service_events.c','native-alias-red-input/src/target_ble_services.c','candidate-evidence.json','destination-verification.json','destination-readonly-audit.json','projected-links-preflight.json','staged-readonly-audit.json','staged-verification.json','native-specs.json'):assert name in names
print(json.dumps(dict(schema='R55-analysis-package-manifest',destination=r'C:\Users\locky\Documents\projects\re-tsl9\analysis\round55',source=str(s),files=files,network=False,target_executed=False),indent=2))

