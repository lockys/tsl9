"""R64 bounded234B SystemInit capture; no execution or initialized-data reads."""
from pathlib import Path
import json,hashlib,re,subprocess
W=Path(__file__).resolve().parents[2]
B=W/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
C=W/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R=Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=B.read_bytes();cb=C.read_bytes()
assert sha(raw)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
assert sha(cb)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
lo,hi=0x1849e,0x18588;rows=[];cursor=lo
for x in json.loads(cb):
 if not lo<=x['addr']<hi:continue
 assert x['addr']==cursor and x['size']in(2,4)and cursor+x['size']<=hi
 q={k:x[k]for k in('addr','size','opcode','bytes','type')}
 assert bytes.fromhex(q['bytes'])==raw[cursor-0x8000:cursor-0x8000+x['size']]
 m=re.search(r'0x[0-9a-f]+$',q['opcode'])
 if q['type']in('jmp','cjmp','call')and m:q['jump']=int(m[0],16)
 rows.append(q);cursor+=q['size']
assert cursor==hi
args=[str(R),'-2','-q','-a','riscv','-b','32','-m','0x8000','-c','pDj 234 @ 0x1849e',str(B)]
p=subprocess.run(args,capture_output=True,text=True,encoding='utf8',timeout=45)
assert p.returncode==0,p.stderr[:300]
fresh=json.loads(p.stdout)
assert len(fresh)==len(rows)
for x,y in zip(rows,fresh):
 assert all(x[k]==y[k]for k in('addr','size','opcode','bytes')),str(x['addr'])
idx={x['addr']:x for x in rows};seen=set();todo=[lo];edges=[];returns=[]
while todo:
 a=todo.pop()
 if a in seen:continue
 assert a in idx;a0=idx[a];seen.add(a);n=a+a0['size']
 assert a0['type']not in('call','rcall','rjmp')
 if a0['type']=='ret':returns.append(a);continue
 if a0['type']in('jmp','cjmp'):
  assert a0['jump']in idx;edges.append([a,a0['jump']]);todo.append(a0['jump'])
  if a0['type']=='jmp':continue
 assert n in idx;edges.append([a,n]);todo.append(n)
assert len(seen)==len(rows)and len(returns)==1
stack_ops=[dict(pc=x['addr'],opcode=x['opcode'])for x in rows if re.search(r'\bsp\b',x['opcode'])]
assert len(stack_ops)==12 and rows[0]['addr']==lo and returns==[0x18582]
assert [(x['pc'],x['opcode'])for x in stack_ops if x['opcode'].startswith('addi ')]==[(0x184a8,'addi sp, sp, -16'),(0x18580,'addi sp, sp, 16')]
assert all(not re.search(r'\bra\b',x['opcode'])for x in rows if x['type']!='ret')
depth={lo:0};work=[lo]
while work:
 a=work.pop();d=depth[a];op=idx[a]['opcode']
 if op=='addi sp, sp, -16':d-=16
 elif op=='addi sp, sp, 16':d+=16
 elif '(sp)'in op:
  assert d==-16 and re.search(r'(?:8|12)\(sp\)$',op)
 if idx[a]['type']=='ret':assert d==0
 for src,dst in edges:
  if src!=a:continue
  if dst in depth:assert depth[dst]==d
  else:depth[dst]=d;work.append(dst)
assert len(depth)==len(rows)
print(json.dumps(dict(schema='R64-system-clock-static-contract',passed=True,start=lo,end_exclusive=hi,bytes=hi-lo,instructions=len(rows),rows=rows,CFG=dict(nodes=len(rows),reachable=len(seen),edges=edges,returns=sorted(returns),all_local_targets_instruction_boundaries=True,execution_or_path_feasibility_proved=False),calls=0,stack_frame_bytes=16,stack_memory_accesses=10,stack_operations=stack_ops,all_CFG_stack_depths_consistent=True,return_stack_restored=True,PC_pairs=0,relocations_expected=0,raw_sha256=sha(raw[lo-0x8000:hi-0x8000]),runtime_sha256=sha(raw),canonical_sha256=sha(cb),fresh_decoder=dict(path=str(R),sha256=sha(R.read_bytes()),args=args,exit_code=p.returncode,rows=len(fresh),canonical_bytes_opcodes_all_equal=True),only_admitted_code_slice_interpreted=True,initialized_data_or_downstream_body_read=False,network=False,target_executed=False,hardware=False)))
