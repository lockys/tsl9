"""Bounded R56 read-only raw/r2/canonical capture. No target code executes."""
import hashlib,json,subprocess,struct
from pathlib import Path
W=Path(__file__).resolve().parents[2]
p=W/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest()
assert digest=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
canonical=json.loads((W/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json').read_text(encoding='utf-8-sig'))
assert hashlib.sha256((W/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json').read_bytes()).hexdigest()=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
r2=Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
ranges=[(0x13156,0x13160),(0x13960,0x139ba),(0x13cac,0x13cc8),(0x13cc8,0x13d4a)]
out=[]
for a,b in ranges:
 run=subprocess.run([str(r2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {b-a} @ 0x{a:x}',str(p)],capture_output=True,text=True,encoding='utf-8')
 assert run.returncode==0,run.stderr
 ops=json.loads(run.stdout);c=[x for x in canonical if a<=x['addr']<b]
 assert len(ops)==len(c)
 cursor=a
 for x,y in zip(ops,c):
  assert x['addr']==cursor and all(x[k]==y[k] for k in ('addr','size','bytes','opcode')),(x,y)
  assert bytes.fromhex(x['bytes'])==raw[x['addr']-0x8000:x['addr']-0x8000+x['size']]
  cursor+=x['size']
 assert cursor==b
 compact=[{k:x[k] for k in ('addr','size','bytes','opcode','type','jump','fail') if k in x} for x in ops]
 out.append({'start':a,'end':b,'bytes':b-a,'instructions':len(ops),'ops':compact,'r2_exit_code':run.returncode})
print(json.dumps({'schema':'R56-queue-callbacks-candidate','runtime_sha256':digest,'canonical_sha256':hashlib.sha256((W/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json').read_bytes()).hexdigest(),'functions':out,'code_bytes':sum(x['bytes'] for x in out),'instructions':sum(x['instructions'] for x in out),'network':False,'target_executed':False,'data_scope':[],'other_data_contents_read':False}))
