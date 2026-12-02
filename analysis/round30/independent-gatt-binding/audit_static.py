"""Bounded read-only R30 GATT entry/table audit. Dispatcher body is excluded."""
import hashlib,json,pathlib,struct,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[4]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
DELIVERY=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
INPUTS=[BIN,CAN,R2,DELIVERY/'export-manifest.json',DELIVERY/'analysis/round29/README.md']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before={str(p):sha(p) for p in INPUTS}
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
canonical=json.loads(CAN.read_text('utf-8'));raw=BIN.read_bytes();ranges=[]
for label,lo,hi in [('gatt_write_entry',0x8b2e,0x8cfa),('registration_initializer',0x8e82,0x8fe6)]:
 expected=[q for q in canonical if lo<=q['addr']<hi]
 assert all(q['addr'] not in (0x13efc,0x13f00) for q in expected)
 cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {len(expected)} @ {lo}',str(BIN)]
 p=subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=30);fresh=json.loads(p.stdout);assert len(fresh)==len(expected)
 cursor=lo;tuples=[];calls=[];indirect=[]
 for a,b in zip(expected,fresh):
  assert a['addr']==b['addr']==cursor
  for key in ['size','bytes','opcode']:assert a[key]==b[key],(hex(cursor),key)
  assert raw[cursor-0x8000:cursor-0x8000+a['size']].hex()==a['bytes']
  if a.get('jump') is not None and a.get('type') in ('jmp','cjmp'):assert lo<=a['jump']<hi
  if a.get('type')=='call' and a.get('jump') is not None:calls.append({'site':hex(cursor),'target':hex(a['jump']),'callee_body_inspected':False})
  if a['opcode'].startswith(('jalr','jr ')):indirect.append(hex(cursor))
  tuples.append({'va':hex(cursor),'size':a['size'],'bytes':a['bytes'],'opcode':a['opcode']});cursor+=a['size']
 assert cursor==hi
 ranges.append({'label':label,'complete_function':True,'start':hex(lo),'end_exclusive':hex(hi),'instructions':len(tuples),'bytes':hi-lo,'tuple_sha256':hashlib.sha256(json.dumps(tuples,separators=(',',':')).encode()).hexdigest(),'direct_calls':calls,'indirect_calls':indirect,'tuples':tuples})
data=raw[0x19a94-0x8000:0x19aa0-0x8000]
after={str(p):sha(p) for p in INPUTS};assert before==after
delivery=json.loads((DELIVERY/'export-manifest.json').read_text('utf-8'))
print(json.dumps({'schema':'R30-independent-gatt-static-audit','passed':True,'base':'0x8000','ranges':ranges,'fresh_instruction_count':sum(r['instructions'] for r in ranges),'callback_carrier':{'address':'0x19a94','inspected_bytes':12,'bytes':data.hex(),'words_u32le':[hex(v) for v in struct.unpack('<III',data)],'sha256':hashlib.sha256(data).hexdigest(),'full_rom_struct_extent_verified':False},'source_guards':before,'unchanged':True,'delivery_baseline':{'round':delivery['round'],'files':len(delivery['files']),'manifest_sha256':sha(DELIVERY/'export-manifest.json'),'historical_stage':'before R30 implementation/export'},'excluded':['13E6A dispatcher body','13EFC secret-bearing instruction','13F00 secret-bearing instruction'],'network':False,'original_executed':False,'emulated':False,'hardware':False,'native_bin':False}))
