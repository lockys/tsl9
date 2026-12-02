"""R56 read-only ELF preservation and actual producer audit. No target execution."""
import argparse,hashlib,json,struct
from pathlib import Path
W=Path(__file__).resolve().parents[2]
S=W/'apk-analysis/tsl9-function-hardware/fifty-sixth-round'
P=W/'apk-analysis/tsl9-function-hardware/fifty-fifth-round'
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def identity(p,digest,size=None):
 p=Path(p);assert p.is_file() and sha(p)==digest,str(p)
 if size is not None:assert p.stat().st_size==size
class ELF:
 def __init__(self,p):
  self.path=Path(p);self.raw=self.path.read_bytes();b=self.raw
  assert b[:6]==b'\x7fELF\x01\x01' and struct.unpack_from('<HH',b,16)==(1,243)
  off=struct.unpack_from('<I',b,32)[0];size,count,strings=struct.unpack_from('<HHH',b,46);assert size==40
  self.sections=[struct.unpack_from('<10I',b,off+i*40) for i in range(count)]
  names=self.sections[strings]
  def string(off):
   end=b.index(0,off);return b[off:end].decode('ascii')
  self.section_names=[string(names[4]+s[0])for s in self.sections]
  self.symbols=[];self.tables={}
  for index,s in enumerate(self.sections):
   if s[1]!=2:continue
   assert s[9]==16 and s[5]%16==0
   strs=self.sections[s[6]];rows=[]
   for q in range(s[4],s[4]+s[5],16):
    n,v,z,info,other,ndx=struct.unpack_from('<IIIBBH',b,q)
    x=dict(name=string(strs[4]+n),value=v,size=z,binding=info>>4,type=info&15,visibility=other&3,index=ndx)
    rows.append(x);self.symbols.append(x)
   self.tables[index]=rows
  self.functions={x['name']:x for x in self.symbols if x['index'] and x['type']==2 and x['name'] and x['size']}
  assert len(self.functions)==sum(bool(x['index']and x['type']==2 and x['name']and x['size']) for x in self.symbols)
  self.physical={(x['index'],x['value'],x['size']) for x in self.functions.values()}
  self.ro={self.section_names[i]:b[s[4]:s[4]+s[5]] for i,s in enumerate(self.sections) if s[2]&2 and not s[2]&5 and s[5]}
 def body(self,x):
  s=self.sections[x['index']];assert x['value']+x['size']<=s[5]
  return self.raw[s[4]+x['value']:s[4]+x['value']+x['size']]
 def named(self,name):
  x=[x for x in self.symbols if x['name']==name];assert len(x)==1,name;return x[0]
def check_receipt(r):
 assert r['passed'] and not any(r.get(x,False) for x in ('linked_image','native_bin','device_abi_verified','network','original_executed','hardware'))
 identity(r['object'],r['object_sha256'],r['object_bytes'])
 for name,h in r['source_sha256'].items():identity(name,h)
 identity(r['compiler'],r['compiler_sha256']);identity(r['linker'],r['linker_sha256'])
 checks=0
 for k,rows in r.items():
  if k.endswith('_bodies')and isinstance(rows,list):
   assert all(x.get('nonrelocated_bytes_identical',x.get('exact_nonrelocated_bytes',x.get('exact_original_bytes',False))) for x in rows),k
   checks+=len(rows)
 if r.get('image_entry_jal_verified'):checks+=1
 return checks
def audit(destination=False):
 results=[];total=0
 for language in ('c','cpp'):
  unit=read(S/(f'destination-target-ble-queue-callbacks-native-{language}.json' if destination else f'unit-green-{language}.json'))
  linked=read(S/(f'destination-image-platform-native-{language}.json' if destination else f'platform-{language}.json'))
  total+=check_receipt(unit)+check_receipt(linked)
  assert len(unit['queue_callback_bodies'])==4 and len(unit['undefined_symbols'])==2 and unit['relocations']==8
  assert set(unit['undefined_symbols'])=={'__tsl9_config_records','tsl9_internal_ble_frame_8cfa'}
  assert len(linked['components'])==26 and len(linked['exports'])==55 and len(linked['internal_aliases'])==27 and linked['relocations']==886
  previous=read(P/f'destination-image-platform-native-{language}.json')
  before=ELF(previous['object']);after=ELF(linked['object'])
  identity(previous['object'],previous['object_sha256'],previous['object_bytes'])
  assert len(before.functions)==280 and len(before.physical)==254
  assert len(after.functions)==285 and len(after.physical)==258
  assert set(before.functions)<=set(after.functions)
  for name,x in before.functions.items():
   y=after.functions[name]
   assert all(x[k]==y[k] for k in ('size','binding','type','visibility')),name
   assert before.body(x)==after.body(y),name
  assert before.ro==after.ro and sum(map(len,after.ro.values()))==441
  consumed={'tsl9_runtime_unported_13156','tsl9_runtime_unported_13cc8'}
  assert set(linked['undefined_symbols'])==set(previous['undefined_symbols'])-consumed
  assert len(linked['undefined_symbols'])==118
  def parts(receipt):
   result={}
   for row in receipt['components']:
    path=Path(row['object']);name=path.stem.rsplit('-',1)[0];assert name not in result
    identity(path,row['object_sha256'],row['object_bytes']);result[name]=row['object_sha256']
   return result
  oldparts,newparts=parts(previous),parts(linked)
  assert len(oldparts)==25 and set(newparts)==set(oldparts)|{'target_ble_queue_callbacks'}
  changed=[k for k,v in oldparts.items() if newparts[k]!=v]
  assert changed==['target_bridge_frame'],changed
  a=after.named('tsl9_internal_ble_frame_8cfa');b=after.named('tsl9_ble_frame_8cfa')
  assert (a['binding'],a['visibility'],a['type'],a['size'])==(1,2,2,280)
  assert b['binding']==0 and all(a[k]==b[k] for k in ('index','value','size','type'))
  hi_bindings=[]
  for row in linked['service_event_bodies']:
   for pair in row['pc_relative_pairs']:
    if pair['symbol'] in consumed:
     assert pair['anchor_verified'];hi_bindings.append(pair['symbol'])
  assert set(hi_bindings)==consumed and len(hi_bindings)==2
  results.append(dict(language=language,unit_bytes=unit['object_bytes'],unit_sha256=unit['object_sha256'],platform_bytes=linked['object_bytes'],platform_sha256=linked['object_sha256'],preserved_function_names=280,preserved_physical_functions=254,physical_functions=258,function_names=285,preserved_raw_components=24,alias_only_component=changed[0],readonly_bytes=441,callback_hi_bindings=hi_bindings,undefined=118,relocations=886))
 assert total==502,total
 alias_checks=0
 for language in ('c','cpp'):
  for state in ('red','green'):
   r=read(S/f'alias-{state}-{language}.json')
   assert r['passed']==(state=='green')
   assert len(r['bridge_frame_bodies'])==2 and all(x['nonrelocated_bytes_identical'] for x in r['bridge_frame_bodies'])
   assert r['internal_aliases'][0]['strong_hidden_same_body']==(state=='green')
   identity(r['object'],r['object_sha256'],r['object_bytes']);alias_checks+=2
  red=read(S/f'unit-red-{language}.json')
  assert red['passed'] is False and len(red['queue_callback_bodies'])==4 and not any(x['nonrelocated_bytes_identical'] for x in red['queue_callback_bodies'])
  identity(red['object'],red['object_sha256'],red['object_bytes'])
 return dict(schema='R56-native-readonly-audit',passed=True,phase='destination' if destination else 'staged',compiled_body_checks=total,alias_body_checks_separate=alias_checks,languages=results,goal_status='active',native_bin=False,target_executed=False,emulation=False,network=False,hardware=False)
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--destination',action='store_true');args=parser.parse_args()
 print(json.dumps(audit(args.destination)))
