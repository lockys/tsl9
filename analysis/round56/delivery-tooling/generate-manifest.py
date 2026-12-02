import pathlib,json,hashlib
w=pathlib.Path(__file__).resolve().parents[2]
root=w/'apk-analysis/tsl9-function-hardware/fifty-sixth-round/model-root'
old=json.loads((root.parent/'prior-product/export-manifest.json').read_text(encoding='utf-8-sig'))
assert old['round']==55 and len(old['files'])==310
names={x['file'] for x in old['files']}
names.update(['experiments/tsl9-contract-model/src/target_ble_queue_callbacks.c','experiments/tsl9-contract-model/src/target_ble_queue_callbacks.h','experiments/tsl9-contract-model/verify-target-ble-queue-callbacks-native.ps1','evidence/round55-export-manifest.json','evidence/round55-verification-local.json'])
assert len(names)==315
files=[]
for name in sorted(names):
 p=root/name
 b=p.read_bytes()
 files.append(dict(file=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
inputs=sum(x['file'].startswith('experiments/tsl9-contract-model/') and pathlib.PurePosixPath(x['file']).suffix in ('.c','.h','.ps1') for x in files)
assert inputs==224
print(json.dumps(dict(schema='TSL9-C-Cpp-reconstruction-export-R56',round=56,destination=r'C:\Users\locky\Documents\projects\re-tsl9',source_model_inputs=inputs,prior_manifest_sha256='1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5',files=files),indent=2))
