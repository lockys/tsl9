"""Read-only static audit of the fixed runtime's complete 0x87C4 callback."""
import hashlib,json,pathlib,subprocess
ROOT=pathlib.Path(__file__).resolve().parents[4]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
DELIVERY=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
MANIFEST=DELIVERY/'export-manifest.json'
README=DELIVERY/'analysis/round27/README.md'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[BIN,CAN,R2,MANIFEST,README]
before={str(p):digest(p) for p in inputs}
assert digest(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
assert digest(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
canonical=json.loads(CAN.read_text('utf-8'));raw=BIN.read_bytes()
expected=[q for q in canonical if 0x87c4<=q['addr']<0x8a3c]
command=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {len(expected)} @ 0x87c4',str(BIN)]
r=subprocess.run(command,check=True,capture_output=True,text=True,timeout=30)
fresh=json.loads(r.stdout);assert len(fresh)==len(expected)==217
cursor=0x87c4;tuples=[];indirect=[];branches=[]
for a,b in zip(expected,fresh):
 assert a['addr']==b['addr']==cursor
 for key in ['size','bytes','opcode']:assert a[key]==b[key],(hex(cursor),key)
 assert raw[cursor-0x8000:cursor-0x8000+a['size']].hex()==a['bytes']
 for key in ['jump','fail']:
  if key in a and key in b:assert a[key]==b[key]
 if a['opcode'].startswith(('jalr','jr ')):indirect.append(hex(cursor))
 if a.get('jump') is not None and a.get('type') in ('jmp','cjmp'):
  assert 0x87c4<=a['jump']<0x8a3c
  branches.append({'site':hex(cursor),'target':hex(a['jump'])})
 tuples.append({'va':hex(cursor),'size':a['size'],'bytes':a['bytes'],'opcode':a['opcode']})
 cursor+=a['size']
assert cursor==0x8a3c
after={str(p):digest(p) for p in inputs};assert before==after
delivery=json.loads(MANIFEST.read_text('utf-8'))
print(json.dumps({'schema':'R28-independent-consumer-static-audit','passed':True,'start':'0x87c4','end_exclusive':'0x8a3c','instructions':217,'bytes':632,'base':'0x8000','fresh_r2_command':command,'tuple_sha256':hashlib.sha256(json.dumps(tuples,separators=(',',':')).encode()).hexdigest(),'tuples':tuples,'indirect_call_sites':indirect,'direct_branches':branches,'source_guards':before,'unchanged':True,'baseline_delivery':{'round':delivery['round'],'file_count':len(delivery['files']),'manifest_sha256':digest(MANIFEST),'stage':'R27 before R28 implementation/export'},'network':False,'original_executed':False,'emulated':False,'hardware':False,'ble':False,'can':False,'flash':False}))
