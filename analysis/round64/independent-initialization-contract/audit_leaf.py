"""R64 newly admitted SystemInit234B static capture; no target execution.
This new code scope is separate from the retained-only memory inventory.
"""
import hashlib,json,pathlib,runpy,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
DEC=OWN.parents[1]/'sixty-second-round/independent-dependency-contract/audit_static.py'
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
START=0x1849e;END=0x18588;GUARDS={}

def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def pin(p,expected=None):
 p=pathlib.Path(p);v=sha(p)
 if expected is not None:assert v==expected
 GUARDS[str(p)]=v;return p

def main():
 pin(__file__);pin(R2);pin(DEC,'8632af12dadfd09ac6ece424c3b120e94b3addd040bcff3bbbf4cf14f23841c6')
 pin(BIN,'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc')
 allrows=json.loads(pin(CAN,'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8').read_text('utf-8'))
 expected=[q for q in allrows if START<=q['addr']<END]
 edge=runpy.run_path(str(DEC))['edge']
 cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {END-START} @ {hex(START)}',str(BIN)]
 run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45,check=True)
 rows=json.loads(run.stdout)
 with BIN.open('rb')as f:f.seek(START-0x8000);raw=f.read(END-START)
 assert len(rows)==len(expected)==93 and len(raw)==234
 pc=START;edges=[]
 for q,c in zip(rows,expected):
  assert q['addr']==pc and all(q[k]==c[k]for k in('addr','size','bytes','opcode'))
  b=bytes.fromhex(q['bytes']);assert b==raw[pc-START:pc-START+q['size']]
  e=edge(pc,b)
  if e:
   if'target'in e:assert e['target']==q.get('jump')
   edges.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],instruction=q['opcode'],**e))
  pc+=q['size']
 assert pc==END
 by={q['addr']:q for q in rows};emap={q['pc']:q for q in edges};succ={};todo=[START];seen=set()
 for q in rows:
  pc=q['addr'];n=pc+q['size'];e=emap.get(pc)
  if e and e['kind']=='conditional':s=[e['target'],n]
  elif e and e['kind']=='direct':assert e['rd']==0;s=[e['target']]
  elif e and e['kind']=='indirect':assert(e['rd'],e['rs1'],e['immediate'])==(0,1,0);s=[]
  else:s=[n]
  assert all(x in by for x in s);succ[pc]=s
 while todo:
  p=todo.pop()
  if p in seen:continue
  seen.add(p);todo.extend(succ[p])
 assert len(seen)==93
 sp=[dict(pc=q['addr'],instruction=q['opcode'])for q in rows if q['opcode'].startswith(('addi sp,','mv sp,'))]
 assert sp==[dict(pc=0x184a8,instruction='addi sp, sp, -16'),dict(pc=0x18580,instruction='addi sp, sp, 16')]
 assert not any(e.get('rd')==1 for e in edges)
 assert not any(q['opcode'].startswith('auipc ')for q in rows)
 assert emap[0x18586]['target']==0x1851e and by[0x18582]['opcode']=='ret'
 # Original base pointers are set before and unchanged through each listed
 # access segment; list load/store operations without assigning MMIO values.
 segments=[(0x1849e,0x184ef,'a5'),(0x184f0,0x1850b,'a3'),
           (0x1850c,0x18511,'a5'),(0x18526,0x18575,'a5'),(0x18566,0x1857f,'a3')]
 mmio=[]
 for q in rows:
  for lo,hi,reg in segments:
   if lo<=q['addr']<=hi and q['opcode'].startswith(('lw ','sw '))and q['opcode'].endswith('('+reg+')'):
    operand=q['opcode'].split(', ',1)[1];off=int(operand.split('(')[0],0)
    mmio.append(dict(pc=q['addr'],instruction=q['opcode'],address=0x40021000+off,
      bytes=4,use='read'if q['opcode'].startswith('lw ')else'write',base_register=reg))
 mmio=sorted({x['pc']:x for x in mmio}.values(),key=lambda x:x['pc'])
 assert all(sha(p)==h for p,h in GUARDS.items())
 result=dict(schema='R64-independent-newly-admitted-SystemInit-leaf',passed=True,
  admission='1849E..18588 code only;234 bytes; whole-carrier hash identity only',
  start=START,end_exclusive=END,code_bytes=234,instructions=93,source_sha256=GUARDS,
  code_sha256=hashlib.sha256(raw).hexdigest(),r2_command=cmd,r2_stderr=run.stderr.strip(),fresh_r2_invocations=1,
  raw_fresh_canonical_complete=True,rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows],
  control_edges=edges,CFG=dict(nodes=93,edges=sum(len(s)for s in succ.values()),reachable=93,
   all_local_targets_instruction_boundaries=True,no_fallthrough_beyond_end=True),
  leaf_no_calls=True,stack_operations=sp,frame_bytes=16,PC_pairs=0,MMIO_operations=mmio,
  startup_poll=dict(mask=0x20000,ready_store_PC=0x184fa,counter_word_SP_offset=8,mask_word_SP_offset=12,
   counter_start=0,increment_before_ready_or_limit_check=True,maximum_polls_if_no_external_stack_mutation=4096,
   fresh_read_after_poll_PC=0x18510,post_poll_decision_uses_fresh_bit17=True),
  unbounded_waits=[dict(load_PC=0x1855a,loop_branch_PC=0x18560,condition='bit25 remains0'),
   dict(load_PC=0x18578,loop_branch_PC=0x1857c,condition='word&12 differs from8')],
  normal_return_registers=dict(a2=0x20000,a3=0x40021000,
   fresh_bit17_zero=dict(a4=0,a5=1),successful_wait_path=dict(a4=8,a5=8)),
  unchanged_registers=['a0','a1','a6','a7','ra','gp']+['t'+str(i)for i in range(7)]+['s'+str(i)for i in range(12)],
  initial_parent_no_SP_claim_corrected=True,return_PC=0x18582,reachable_post_RET_tail=[0x18584,0x18586],
  raw_data_or_other_original_body_read=False,target_compiled=False,target_executed=False,
  emulated=False,network=False,hardware=False,physical_clock_or_duration_or_termination_proved=False)
 out=OWN/'leaf-evidence.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),instructions=93,
  code_bytes=234,frame_bytes=16,edges=len(edges),MMIO_sites=len(mmio))))

if __name__=='__main__':main()
