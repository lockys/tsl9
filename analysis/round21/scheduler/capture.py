"""Read-only R21 scheduler evidence. Decode bytes, never execute firmware."""
import hashlib,json,pathlib,subprocess,sys

HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
PIN={'bin':'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc','canonical':'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'}
SCOPES=[('slot_task',0x8ff8,0x9058,'full_function'),('slot_init',0x9058,0x908e,'full_function'),('bootstrap_ancestor',0x922e,0x926e,'full_ancestor_not_descendant_closure')]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def identities():return {n:{'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)} for n,p in [('bin',BIN),('canonical',CANON),('r2',R2),('python',pathlib.Path(sys.executable))]}

def capture():
 before=identities()
 assert before['bin']['sha256']==PIN['bin'] and before['canonical']['sha256']==PIN['canonical']
 raw=BIN.read_bytes();canonical=json.loads(CANON.read_text(encoding='utf-8-sig'));lookup={r['addr']:r for r in canonical}
 scopes=[]
 for name,start,end,kind in SCOPES:
  command=f'pDj {end-start} @ {start};q'
  argv=[str(R2),'-N','-q','-n','-a','riscv','-b','32','-m','0x8000','-c',command,str(BIN)]
  run=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',errors='strict',timeout=40)
  assert run.returncode==0,(name,run.returncode,run.stderr[-600:])
  rows=json.loads(run.stdout);cursor=start;records=[]
  for r in rows:
   addr=r['addr'];size=r['size'];old=lookup[addr]
   assert addr==cursor and size in (2,4)
   assert raw[addr-0x8000:addr+size-0x8000].hex()==r['bytes']
   assert (old['size'],old['bytes'],old.get('opcode'))==(size,r['bytes'],r.get('opcode'))
   records.append({k:r[k] for k in ['addr','size','bytes','opcode','type','jump','fail'] if k in r})
   cursor+=size
  assert cursor==end
  by={r['addr']:r for r in records}
  for r in records:
   if r['type']=='cjmp':assert r['jump'] in by and r.get('fail',r['addr']+r['size']) in by
  scopes.append(dict(name=name,start=start,end_exclusive=end,coverage=kind,span_sha256=hashlib.sha256(raw[start-0x8000:end-0x8000]).hexdigest(),command=argv,records=records))
 after=identities();assert before==after
 data=dict(schema='r21-scheduler-static-v1',inputs_before=before,inputs_after=after,scopes=scopes,table=dict(base=0x2000be08,stride=12,slots=15,mode_offset=0,callback_offset=4,argument_offset=8),rom_boundaries=[dict(slot=0x40048,source=0x9060,transfer=0x9072,arguments='a0=0x2000BE08,a1=0,a2=180'),dict(slot=0x40080,source=0x9074,transfer=0x9080,arguments='a0=0x8FF8; low8(return)->gp174')],limits=['Raw pointer words at 0x40048 and 0x40080 are outside supplied runtime BIN [0x8000,0x1AC00).','0x9036 calls a dynamic RAM table callback. Enumerating feature callbacks does not prove every possible table value.','Bootstrap body is an ancestor envelope; unrelated initializers are not claimed as feature dependency closure.','No target execution, emulation, network or hardware.'])
 return data

def main():
 d=capture()
 if '--verify' in sys.argv:
  old=json.loads((HERE/'evidence.json').read_text(encoding='utf-8-sig'))
  assert d==old
  print(json.dumps(dict(passed=True,full_functions=2,ancestor_envelopes=1,rows=sum(len(s['records']) for s in d['scopes']),original_executed=False,emulated=False,network=False,hardware=False)))
 else:print(json.dumps(d,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
