"""Read-only R29 callback/registration audit; no original-code execution."""
import hashlib,json,pathlib,struct,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[4]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
DELIVERY=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
INPUTS=[BIN,CAN,R2,DELIVERY/'export-manifest.json',DELIVERY/'analysis/round28/README.md']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before={str(p):sha(p) for p in INPUTS}
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
ops=json.loads(CAN.read_text('utf-8'));raw=BIN.read_bytes();ranges=[]
for label,lo,hi in [('parameter',0x8778,0x87c4),('task',0x87c4,0x8a3c),('role_state',0x8a3c,0x8b2e),('initialization',0x8e82,0x8fe6),('parameter_set',0x85c0,0x85e2),('registry_init',0x9058,0x908e),('app_registration',0x13c22,0x13cac)]:
 expected=[q for q in ops if lo<=q['addr']<hi]
 command=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {len(expected)} @ {lo}',str(BIN)]
 result=subprocess.run(command,check=True,capture_output=True,text=True,timeout=30);fresh=json.loads(result.stdout)
 assert len(fresh)==len(expected);cursor=lo;tuples=[];direct=[];indirect=[]
 for a,b in zip(expected,fresh):
  assert a['addr']==b['addr']==cursor
  for key in ['size','bytes','opcode']:assert a[key]==b[key],(hex(cursor),key)
  assert raw[cursor-0x8000:cursor-0x8000+a['size']].hex()==a['bytes']
  if a.get('jump') is not None and a.get('type') in ('jmp','cjmp'):assert lo<=a['jump']<hi
  if a.get('type')=='call' and a.get('jump') is not None:direct.append({'site':hex(cursor),'target':hex(a['jump'])})
  if a['opcode'].startswith(('jalr','jr ')):indirect.append(hex(cursor))
  tuples.append({'va':hex(cursor),'size':a['size'],'bytes':a['bytes'],'opcode':a['opcode']});cursor+=a['size']
 assert cursor==hi
 ranges.append({'label':label,'start':hex(lo),'end_exclusive':hex(hi),'complete_function':True,'instructions':len(tuples),'bytes':hi-lo,'tuple_sha256':hashlib.sha256(json.dumps(tuples,separators=(',',':')).encode()).hexdigest(),'direct_calls':direct,'indirect_calls':indirect,'tuples':tuples})
tables=[]
for start in [0x19a78,0x19a94]:
 data=raw[start-0x8000:start-0x8000+12]
 tables.append({'address':hex(start),'inspected_bytes':12,'bytes':data.hex(),'sha256':hashlib.sha256(data).hexdigest(),'words_u32le':[hex(v) for v in struct.unpack('<III',data)],'complete_rom_struct_extent_verified':False})
census=[]
for target in [0x8778,0x87c4,0x8a3c,0x8e82,0x19a78]:
 census.append({'target':hex(target),'canonical_direct_target_sites':[hex(q['addr']) for q in ops if q.get('jump')==target],'aligned_u32_carriers':[hex(0x8000+i) for i in range(0,len(raw)-3,4) if struct.unpack_from('<I',raw,i)[0]==target]})
after={str(p):sha(p) for p in INPUTS};assert before==after
delivery=json.loads((DELIVERY/'export-manifest.json').read_text('utf-8'))
print(json.dumps({'schema':'R29-independent-registration-static-audit','passed':True,'base':'0x8000','ranges':ranges,'fresh_instruction_count':sum(r['instructions'] for r in ranges),'tables':tables,'bounded_reference_census':census,'reference_census_limit':'Only explicit canonical direct targets and aligned exact U32 carriers; no arbitrary dataflow or absence proof','source_guards':before,'unchanged':True,'delivery_baseline':{'round':delivery['round'],'files':len(delivery['files']),'manifest_sha256':sha(DELIVERY/'export-manifest.json'),'historical_stage':'before R29 implementation/export'},'network':False,'original_executed':False,'emulated':False,'hardware':False,'native_bin':False}))
