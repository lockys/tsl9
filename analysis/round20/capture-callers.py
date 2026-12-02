"""R20 read-only decoded direct-reference census, never target execution."""
import hashlib,json,pathlib,subprocess
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
assert sha(CANON)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
rows=json.loads(CANON.read_text(encoding='utf-8-sig'));canon={r['addr']:r for r in rows};raw=BIN.read_bytes();before=sha(BIN);windows=[]
indices=[i for i,r in enumerate(rows) if r.get('jump')==0x17048 and r['type'] in ('call','jmp')]
for ix in indices:
 chosen=rows[max(0,ix-6):ix+2];lo=chosen[0]['addr'];hi=chosen[-1]['addr']+chosen[-1]['size']
 args=[str(R2),'-N','-q','-n','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {hi-lo} @ {lo};q',str(BIN)]
 run=subprocess.run(args,capture_output=True,text=True,encoding='utf-8',check=True,timeout=30)
 out=[];cursor=lo
 for r in json.loads(run.stdout):
  va=r.get('addr',r.get('offset'));n=r['size'];literal=raw[va-0x8000:va-0x8000+n].hex();c=canon[va]
  assert va==cursor and r['bytes']==literal==c['bytes'] and (n,r['opcode'])==(c['size'],c['opcode'])
  out.append(dict(va=va,size=n,bytes=literal,opcode=r['opcode']));cursor=va+n
 assert cursor==hi
 windows.append(dict(callsite=rows[ix]['addr'],target=0x17048,lo=lo,hi_exclusive=hi,argv=args[1:],records=out))
assert sha(BIN)==before
print(json.dumps(dict(kind='R20 whole-canonical decoded direct-target references plus fresh caller windows',target=BIN.relative_to(ROOT).as_posix(),target_sha256=sha(BIN),canonical=CANON.relative_to(ROOT).as_posix(),canonical_sha256=sha(CANON),tool=dict(path=str(R2),sha256=sha(R2)),search=dict(rows=len(rows),condition='jump==0x17048 and type is call or jmp',matched=len(indices)),windows=windows,limits='Selected caller windows, not whole functions or proof of runtime reachability. Linear decoder may interpret data as code; indirect/functionpointer references are excluded. Match selected contexts to independent body evidence before attribution.',original_executed=False,emulated=False,network=False,hardware=False)))
