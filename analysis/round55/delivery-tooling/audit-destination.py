"""Read-only actual destination audit. Target binaries are only parsed."""
import contextlib,io,json,hashlib
from pathlib import Path
WORK=Path(__file__).resolve().parents[2]
script=WORK/'exports/re-tsl9-r55/audit-staged.py'
scope={'__file__':str(script)}
with contextlib.redirect_stdout(io.StringIO()):exec(compile(script.read_text(encoding='utf-8-sig'),str(script),'exec'),scope)
ROOT=Path(r'C:\Users\locky\Documents\projects\re-tsl9')
STAGE=scope['STAGE'];read=scope['read'];sha=scope['sha'];parse=scope['parse_elf']
manifest=read(ROOT/'export-manifest.json')
assert sha(ROOT/'export-manifest.json')=='1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5'
assert len(manifest['files'])==310 and manifest['source_model_inputs']==221
assert sha(ROOT/'export-manifest.json')==sha(STAGE/'model-root/export-manifest.json')
for f in manifest['files']:
 for base in (ROOT,STAGE/'model-root'):
  p=(base/f['file']).resolve()
  assert p.is_relative_to(base.resolve()) and p.is_file() and p.stat().st_size==f['bytes'] and sha(p)==f['sha256'],str(p)
baseline=read(STAGE/'source-baseline.json');backups={x['file'] for x in baseline['backups']}
assert len(backups)==8
for f in baseline['files']:
 p=STAGE/'prior-product'/f['file'] if f['file'] in backups else ROOT/f['file']
 assert sha(p)==f['sha256']
for f in baseline['backups']:
 p=STAGE/'prior-product'/f['file']
 assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
v=read(STAGE/'destination-verification.json')
assert v['passed'] and len(v['results'])==5 and v['compiled_body_checks']==500 and v['goal_status']=='active'
assert v['product_manifest_sha256']==sha(ROOT/'export-manifest.json')
objects=[]
for mode in ('c','cpp'):
 for prefix in ('target-ble-service-events-native','image-platform-native'):
  r=read(STAGE/f'destination-{prefix}-{mode}.json');e=scope['proof'](r,scope['spec'])
  if prefix.startswith('image-'):
   scope['proof'](r,scope['dispatch_spec'],True)
   scope['proof'](r,scope['control_spec'])
   scope['proof'](r,scope['mode_spec'],True)
  assert all(x is False for x in (r['linked_image'],r['native_bin'],r['network'],r['hardware']))
  stage=read(STAGE/(f'native-green-{mode}.json' if prefix.startswith('target-') else f'platform-stage-{mode}.json'))
  assert r['object_sha256']==stage['object_sha256']
  objects.append({'suite':r['suite'],'bytes':r['object_bytes'],'sha256':r['object_sha256'],'undefined':len(e[4]),'relocations':len(e[5])})
sealed={}
for number,count,digest in [[23,25,"fb6cb7fde8cb60fd25223f7627e8c522d56a2c6148e6151418ef7ab588a00e6b"],[24,49,"4207aee588d7f8b68d0405bd8b0e5971c10fef3914fdd18e8d984744485ac32a"],[25,31,"a4f1f666cb942f60460a09277b5f208f6d43b329b574d69f59a79361f69fa448"],[26,43,"f30470e9c58a7fadc9df47c63d1c72d070ca2ad49827472a26af3d749508100d"],[27,59,"c3bc2197f38d7ed4e7a12e6c69b441273a266c606205f3721410ab35f387c492"],[28,42,"8ea2e2055d3ef3c6800b964f18ad94595d461389f3d4eeb5cfa21e5fcf340e0c"],[29,49,"fac7afbe6434dd5cba5589a7712e2d752d87631f469be775b381e3c9b89836ac"],[30,85,"0e3374081f2f1c8f9f71ab8586dc814735f456bac358d2e4517dd247c753f1e3"],[31,56,"369ba5e33f3a15ccb6f39f45bdb87ef2160f5aefecf1a3cae050b4c364cab876"],[32,33,"57f2df65455d6fac12e96923f2c1d8c1ca555d58565ae5327f3238a464fca557"],[33,60,"69fef9b6bb629e434e35fce1e512b6ff15c2c3045f7eeca8fade0adf7a1d7a46"],[34,77,"3173ce59059d542fa35e74597389818c0648e86eb5b4eebc241c64804ba65eac"],[35,84,"f23783ce1a550ae81034e7744652447f0060026d2b49f556860d2c8bf3a31c7c"],[36,80,"7b844c7dfdee098b6fcbc44ab63130266d23a5e2bef9047b4c2164a8f293c71f"],[37,82,"9914038bc6b5c8144a52e2d147a608ef4b6f29cdd66bd73596214d24d4f05df8"],[38,84,"439db9bbebc969ff63a074aebe9f33a708edb8f7819aa15d63bd030bcbcb1468"],[39,86,"6192287ac6cf43c7316615b2d9e668c374cd04c1f258699b47abfb8aabf5f743"],[40,88,"a833f5137525131e7f8c3d0ae865df1d2737f0870bb7588bfbceedee07d8187d"],[41,143,"a1380164ba5fd04a0c50dd3e0d67a86c7b30a18161c4851ac18dad8d50e76444"],[42,124,"565851e7a3e3b9edd6dee559b786438d5ffe2cdeceb5b0de3f30d19c4c6139da"],[43,174,"3a9c82fdc635334b05ce3c6a9512992a5e3216ede3b9540b1cd64ec24e7587db"],[44,166,"86fd87ac4aceadf8a01d7646c8f57a09a7db2ee1f66910332e37b1af33dd4234"],[45,202,"b4a1ead231aaacc463f3193ab4b63527ee874332d7b10d7a0654003ca7bc1356"],[46,226,"de6bf871704fc9f9a37b9475ca559e618f8d84c516d8052b9075037c1c0076c0"],[47,177,"44c130302aee01f3ed648e39fe42f5e0c626a3bb170870cc147735a10e5f5435"],[48,181,"4dc709dc077c0994ad6bb4b1fa3c10399ed63770ce543643366383f06636bcdc"],[49,189,"5d468d1dc558ca9e445a4b09c6acfce05f677f3b3958c5a8557ebb5fe4344472"],[50,178,"4302aa29f0ca65a8e77dc83891defec300399a34b48756f0e3b20ad6ee76cff7"],[51,218,"68ca04a52f6c4e7f6867f20188dc62aa76d25aba760c68a4ffa7ab96753a484c"],[52,239,"0edb34df8df28641bcbb2da19000a9993f991b7dfb89f21dd8775e5f5924c539"],[53,239,"0af20b6ff7fdac59fc4b9fb57b7f818d16a0140f10af4885f378550ff432749a"],[54,304,"f1b34f82d1b0b965b6e9b5be75e4a41c5171821899e65cc365aa484274836fec"]]:
 side=ROOT/f'analysis/round{number}-package-manifest.json'
 assert sha(side)==digest
 pkg=read(side);assert len(pkg['files'])==count
 names=set()
 for f in pkg['files']:
  assert f['file'] not in names;names.add(f['file'])
  p=ROOT/f'analysis/round{number}'/f['file']
  assert p.stat().st_size==f['bytes'] and sha(p)==f['sha256'],str(p)
 assert names=={p.relative_to(ROOT/f'analysis/round{number}').as_posix() for p in (ROOT/f'analysis/round{number}').rglob('*') if p.is_file()}
 sealed[str(number)]={'files':count,'manifest_sha256':digest}
assert sha(ROOT/'analysis/round54-delivery.json')==baseline['delivery_sha256']
print(json.dumps({'schema':'R55-actual-destination-readonly-audit','passed':True,'product_files':310,'source_model_inputs':221,'preserved_backups':8,'destination_runs':5,'compiled_body_checks':500,'native_objects':objects,'prior_sealed_packages':sealed,'manifest_sha256':sha(ROOT/'export-manifest.json'),'destination_verification_sha256':sha(STAGE/'destination-verification.json'),'network':False,'target_executed':False,'hardware':False,'native_bin':False,'goal_status':'active'}))

