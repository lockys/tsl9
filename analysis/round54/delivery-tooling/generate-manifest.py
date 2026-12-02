import pathlib,json,hashlib
w=pathlib.Path(__file__).resolve().parents[2]
root=w/'apk-analysis/tsl9-function-hardware/fifty-fourth-round/model-root'
old=json.loads((root/'export-manifest.json').read_text(encoding='utf-8-sig'))
assert old['round']==53 and len(old['files'])==300
names={x['file'] for x in old['files']}
names.update(['experiments/tsl9-contract-model/src/target_mode_setup.c','experiments/tsl9-contract-model/src/target_mode_setup.h','experiments/tsl9-contract-model/verify-target-mode-setup-native.ps1','evidence/round53-export-manifest.json','evidence/round53-verification-local.json'])
assert len(names)==305
files=[]
for name in sorted(names):
 p=root/name
 b=p.read_bytes()
 files.append(dict(file=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest()))
inputs=sum(x['file'].startswith('experiments/tsl9-contract-model/') and pathlib.PurePosixPath(x['file']).suffix in ('.c','.h','.ps1') for x in files)
assert inputs==218
print(json.dumps(dict(schema='TSL9-C-Cpp-reconstruction-export-R54',round=54,destination=r'C:\Users\locky\Documents\projects\re-tsl9',source_model_inputs=inputs,prior_manifest_sha256='41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac',files=files),indent=2))

