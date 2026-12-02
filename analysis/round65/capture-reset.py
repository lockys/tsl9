"""R65 admitted148B reset observation, code only; no firmware execution."""
from pathlib import Path
import json,hashlib,re,subprocess
W=Path(__file__).resolve().parents[2]
B=W/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';C=W/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';R=Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=B.read_bytes();cb=C.read_bytes()
assert sha(raw)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'and sha(cb)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
lo,hi=0x183fe,0x18492;rows=[];cursor=lo
for o in json.loads(cb):
 if not lo<=o['addr']<hi:continue
 assert o['addr']==cursor and o['size']in(2,4)and cursor+o['size']<=hi
 q={k:o[k]for k in('addr','size','opcode','bytes','type')};assert bytes.fromhex(q['bytes'])==raw[cursor-0x8000:cursor-0x8000+o['size']]
 m=re.search(r'0x[0-9a-f]+$',q['opcode'])
 if q['type']in('jmp','cjmp','call')and m:q['jump']=int(m[0],16)
 rows.append(q);cursor+=q['size']
assert cursor==hi and len(rows)==40
args=[str(R),'-2','-q','-a','riscv','-b','32','-m','0x8000','-c','pDj 148 @ 0x183fe',str(B)]
p=subprocess.run(args,capture_output=True,text=True,encoding='utf8',timeout=45);assert p.returncode==0,p.stderr[:300]
fresh=json.loads(p.stdout);assert len(fresh)==len(rows)
for a,b in zip(rows,fresh):assert all(a[k]==b[k]for k in('addr','size','opcode','bytes'))
roles={0:('__tsl9_data_start',0x20004000),8:('__tsl9_stack_top',0x20010000),16:('__tsl9_data_load',0x1a7e0),56:('__tsl9_bss_end',0x2000c950),102:('__tsl9_vector_table',0x8038),122:('__tsl9_runtime_entry',0x8fe6)}
pairs=[]
for i,o in enumerate(rows):
 m=re.fullmatch(r'auipc (\w+), (0x[0-9a-f]+)',o['opcode'])
 if not m:continue
 l=rows[i+1];n=re.fullmatch(r'addi (\w+), (\w+), (-?\d+)',l['opcode']);assert n and n[2]==m[1]and o['size']==l['size']==4
 target=(o['addr']+int(m[2],16)*4096+int(n[3]))&0xffffffff
 off=o['addr']-lo;symbol,want=roles[off];assert target==want
 pairs.append(dict(offset=off,lo_offset=l['addr']-lo,symbol=symbol,original_target=target,hi_type=23,lo_type=24,register=m[1],destination=n[1]))
assert len(pairs)==6
idx={x['addr']:x for x in rows};functions=[];all_seen=set()
for start,end,name,new in[(lo,0x18488,'tsl9_reset_entry',True),(0x18488,0x1848c,'tsl9_reset_mret_18488',True),(0x1848c,0x18490,'tsl9_default_irq_1848c',False),(0x18490,hi,'tsl9_default_irq_18490',False)]:
 sub=[x for x in rows if start<=x['addr']<end];todo=[start];seen=set();edges=[];external=[]
 while todo:
  a=todo.pop()
  if a in seen:continue
  assert start<=a<end and a in idx;o=idx[a];seen.add(a);n=a+o['size']
  if o['opcode']=='mret':continue
  if 'jump'in o:
   if not start<=o['jump']<end:
    assert o['type']in('jmp','call');external.append(dict(pc=a,target=o['jump'],width=o['size'],rd=0 if o['opcode'].startswith('j ')else 1))
    if o['type']=='jmp':continue
   elif o['type']in('jmp','cjmp'):edges.append([a,o['jump']]);todo.append(o['jump'])
   if o['type']=='jmp':continue
  assert n<end and n in idx;edges.append([a,n]);todo.append(n)
 assert len(seen)==len(sub);all_seen.update(seen)
 functions.append(dict(start=start,end_exclusive=end,name=name,new_native=new,bytes=end-start,instructions=len(sub),raw_sha256=sha(raw[start-0x8000:end-0x8000]),rows=sub,reachable_nodes=len(seen),edges=edges,external=external))
assert len(all_seen)==40 and functions[0]['instructions']==37 and [x['instructions']for x in functions[1:]]==[1,1,1]
assert functions[0]['external']==[dict(pc=0x18474,target=0x1849e,width=4,rd=1),dict(pc=0x18484,target=0x40000,width=4,rd=0)]
assert not any('(sp)'in x['opcode']for x in rows)
print(json.dumps(dict(schema='R65-reset-static-contract',passed=True,start=lo,end_exclusive=hi,observed_bytes=148,observed_instructions=40,new_code_bytes=142,new_instructions=38,functions=functions,pairs=pairs,pair_count=6,native_relocations_expected=14,new_native_symbols=['tsl9_reset_entry','tsl9_reset_mret_18488'],retained_default_symbols=['tsl9_default_irq_1848c','tsl9_default_irq_18490'],implicit_GP_relative_boundaries=[dict(pc=0x1841a,offset=28,role='data_end',gp_offset=136),dict(pc=0x18432,offset=52,role='bss_start',gp_offset=136)],runtime_sha256=sha(raw),canonical_sha256=sha(cb),raw_scope_sha256=sha(raw[lo-0x8000:hi-0x8000]),fresh_decoder=dict(path=str(R),sha256=sha(R.read_bytes()),args=args,exit_code=p.returncode,rows=len(fresh),canonical_bytes_opcodes_all_equal=True),coverage='All40 instructions via four separate entry CFGs; clock assumed returns, ROM tail is terminal. Not physical ABI/execution/ROM proof.',initialized_data_or_ROM_or_downstream_body_read=False,network=False,target_executed=False,hardware=False)))
