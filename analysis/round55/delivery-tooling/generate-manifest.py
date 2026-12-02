import pathlib,json,hashlib
w=pathlib.Path(__file__).resolve().parents[2]
root=w/'apk-analysis/tsl9-function-hardware/fifty-fifth-round/model-root'
old=json.loads((root/'export-manifest.json').read_text(encoding='utf-8-sig'))
assert old['round']==54 and len(old['files'])==305
names={x['file'] for x in old['files']}
names.update(['experiments/tsl9-contract-model/src/target_ble_service_events.c','experiments/tsl9-contract-model/src/target_ble_service_events.h','experiments/tsl9-contract-model/verify-target-ble-service-events-native.ps1','evidence/round54-export-manifest.json','evidence/round54-verification-local.json'])
assert len(names)==310
files=[]
for name in sorted(names):
 p=root/name
 b=p.read_bytes()
 files.append(dict(file=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
inputs=sum(x['file'].startswith('experiments/tsl9-contract-model/') and pathlib.PurePosixPath(x['file']).suffix in ('.c','.h','.ps1') for x in files)
assert inputs==221
print(json.dumps(dict(schema='TSL9-C-Cpp-reconstruction-export-R55',round=55,destination=r'C:\Users\locky\Documents\projects\re-tsl9',source_model_inputs=inputs,prior_manifest_sha256='bd9038573c95426030f8ad3f42d9053986979c09507c3c841660a9dc10a6a772',files=files),indent=2))

