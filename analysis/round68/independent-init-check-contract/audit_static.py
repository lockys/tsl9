"""R68 code-only static audit. Never executes the recovered arithmetic.

Reads exactly four admitted original slices (216 B; no gap), confines each r2
input to its own exact slice, compares all instructions, and decodes only static
control-flow immediates. The old decoder is loaded as definitions, not run.
"""
import hashlib,json,pathlib,runpy,subprocess,sys

OWN=pathlib.Path(__file__).resolve().parent
WORKSPACE=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
ROUND=OWN.parent
BIN=WORKSPACE/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=WORKSPACE/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
DEC=ROUND.parent/'sixty-second-round/independent-dependency-contract/audit_static.py'
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
RUNTIME_SHA='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
CAN_SHA='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
MANIFEST_SHA='6ca340e97a1e0e6f15c56a46c5eb4a6d743178dfb0ce591c0688d24462691851'
CAPTURES=[
 ('init-entry-code.json',0x935c,0x9388,17,'bacba3b6e1506e20d240ca2b6bbdc2dd3a429ccd3166b59ccfbb4848e9e49f10','165818a297c434e2ca546b964e6944e6ff9f4e5686f7d9c6b54add4ebd27fe72'),
 ('init-value-code.json',0x9312,0x935c,31,'c6b571c09f203364946796c635e93009d525f3db0fc3e53f4a35cb629e2fdb4e','e7784c1cddcc75b7b2215a2c15b1862a88b90900fe473b49e96075dac90cef9a'),
 ('identifier-code.json',0x9298,0x92d0,22,'9cd36e62fec79e40824d2db35b3e39781c82f4f14179fca9ee99bd00e0046210','c68e81ca8b76f4b7ccec0329967a2c991fedd9115392b899c79301ff86f5ccb6'),
 ('transform-code.json',0x926e,0x9298,17,'8174c134324473c0f5470ded8dd3eac1e0ec12bdd4fc3a51bc1e617deb8c8136','e4b80c5cd4c8313a390c9480b805ee93063f5d4dd7cb9e9be089788bb6791b85')]
GUARDS={}

def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h)
 GUARDS[str(p)]=h;return p

def cfg(rows,start,end,edge):
 by={q['addr']:q for q in rows};succ={};transfers=[]
 for q in rows:
  pc=q['addr'];nxt=pc+q['size'];e=edge(pc,bytes.fromhex(q['bytes']))
  if e:transfers.append(dict(pc=pc,bytes=q['bytes'],size=q['size'],opcode=q['opcode'],**e))
  if not e:s=[nxt]
  elif e['kind']=='conditional':s=[e['target'],nxt]
  elif e['kind']=='direct':s=[nxt]if e['rd']==1 else[e['target']]
  elif e['rd']==1:s=[nxt]
  else:s=[] # RET or opaque JR t1 tail; never presume tail falls through.
  assert all(start<=v<end and v in by for v in s),(hex(pc),s)
  succ[pc]=s
 todo=[start];seen=set()
 while todo:
  pc=todo.pop()
  if pc in seen:continue
  seen.add(pc);todo.extend(succ[pc])
 assert seen==set(by)
 return dict(nodes=len(by),edges=sum(map(len,succ.values())),all_reachable=True,
  abstraction='direct/indirect calls return; terminal indirect tails opaque',
  successors=[dict(pc=k,next=v)for k,v in succ.items()]),transfers

def main():
 pin(__file__);pin(R2);pin(sys.executable)
 for n in('scope-admission.md','additional-code-admission.md','check-chain-code-admission.md'):pin(ROUND/n)
 skill=pathlib.Path('C:/Users/locky/.agents/skills/reverse-engineer-anything')
 pin(skill/'SKILL.md');pin(skill/'references/native-and-artifacts.md')
 route=pathlib.Path('C:/Users/locky/.agents/reverse-skill/skills')
 for n in('field-journal/precedent-auth.md','field-journal/precedent-reverse.md','routing.md','tool-index.md','radare2/SKILL.md'):pin(route/n)
 canonical=json.loads(pin(CAN,CAN_SHA).read_text('utf-8'))
 pin(DEC,'8632af12dadfd09ac6ece424c3b120e94b3addd040bcff3bbbf4cf14f23841c6')
 edge=runpy.run_path(str(DEC))['edge']
 mp=pin(PRODUCT/'export-manifest.json',MANIFEST_SHA)
 manifest=json.loads(mp.read_text('utf-8'));assert(manifest['round'],len(manifest['files']),manifest['source_model_inputs'])==(67,380,256)
 pin(PRODUCT/'verification-local.json','8c35dc843ed1f299f266c4ab512c7f673117ad30b7edd72301c6b539ab176919')
 funcs=[];all_edges=[]
 for filename,start,end,count,parent_sha,raw_sha in CAPTURES:
  parent=json.loads(pin(ROUND/filename,parent_sha).read_text('utf-8'))
  assert parent['passed']and parent['runtime_sha256']==RUNTIME_SHA and parent['canonical_sha256']==CAN_SHA
  expected=[q for q in canonical if start<=q['addr']<end]
  with BIN.open('rb')as f:f.seek(start-0x8000);raw=f.read(end-start)
  assert len(raw)==end-start and hashlib.sha256(raw).hexdigest()==parent['raw_scope_sha256']==raw_sha
  temp=OWN/('.code-'+hex(start)[2:]+'.bin');assert not temp.exists()
  with temp.open('xb')as f:f.write(raw)
  cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m',hex(start),'-c',f'pDj {end-start} @ {hex(start)}',str(temp)]
  try:run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45,check=True)
  finally:
   assert temp.stat().st_size==end-start and sha(temp)==raw_sha
   temp.unlink()
  rows=json.loads(run.stdout);assert len(rows)==len(expected)==len(parent['rows'])==count
  pc=start
  for q,c,p in zip(rows,expected,parent['rows']):
   assert q['addr']==pc and all(q[k]==c[k]==p[k]for k in('addr','size','bytes','opcode'))
   assert bytes.fromhex(q['bytes'])==raw[pc-start:pc-start+q['size']]
   pc+=q['size']
  assert pc==end and not any(q['opcode'].startswith('auipc ')for q in rows)
  graph,edges=cfg(rows,start,end,edge);all_edges+=edges
  funcs.append(dict(start=start,end_exclusive=end,code_bytes=end-start,instructions=count,
   raw_scope=dict(carrier=str(BIN),file_offset=start-0x8000,bytes=end-start,sha256=raw_sha),
   rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows],CFG=graph,
   control_edges=edges,fresh_r2_command=cmd,fresh_r2_stderr=run.stderr.strip(),temporary_slice_removed=True))
 assert sum(q['code_bytes']for q in funcs)==216 and sum(q['instructions']for q in funcs)==87
 calls=[q for q in all_edges if q['kind']=='direct'and q['rd']==1]
 assert[(q['pc'],q['size'],q['target'])for q in calls]==[(0x9362,4,0x9d9e),(0x936e,2,0x9312),(0x931e,2,0x9298),(0x933e,2,0x926e),(0x9342,2,0x926e),(0x9348,2,0x926e)]
 cond=[q for q in all_edges if q['kind']=='conditional']
 assert[(q['pc'],q['target'])for q in cond]==[(0x934c,0x932c),(0x9280,0x9284),(0x928c,0x9292)]
 localj=[q for q in all_edges if q['kind']=='direct'and q['rd']==0]
 assert[(q['pc'],q['size'],q['target'])for q in localj]==[(0x9296,2,0x927a)]
 indirect=[q for q in all_edges if q['kind']=='indirect']
 assert[(q['pc'],q['rd'],q['rs1'])for q in indirect]==[(0x9386,0,1),(0x935a,0,1),(0x92b4,1,15),(0x92ce,0,6),(0x9282,0,1)]
 by={q['addr']:q['opcode']for f in funcs for q in f['rows']}
 keys={0x9366:'sw a0, 8(sp)',0x9368:'lhu s0, 10(sp)',0x936c:'sw a1, 12(sp)',
  0x9374:'sub a0, s0, a0',0x937c:'seqz a0, a0',0x9380:'sb a0, 175(gp)',
  0x932a:'li s2, 12',0x932c:'add a4, sp, s1',0x9330:'lbu a1, 0(a4)',
  0x929c:'lui s1, 0x40',0x92a0:'lw a5, 76(s1)',0x92ac:'addi a1, s0, 2028',
  0x92b0:'li a2, 8',0x92bc:'lw t1, 76(s1)',0x92c4:'addi a0, s2, 8',0x92ca:'li a2, 6',
  0x92cc:'addi sp, sp, 16',0x92ce:'jr t1',0x926e:'slli a1, a1, 0x8',
  0x9274:'li a5, 9',0x927a:'addi a5, a5, -1',0x927c:'andi a5, a5, 255',
  0x9284:'slli a3, a0, 0x10',0x9288:'srai a3, a3, 0x10',0x9292:'slli a0, a0, 0x10',0x9294:'srli a0, a0, 0x10'}
 for pc,op in keys.items():assert by[pc]==op,(hex(pc),by[pc])
 gp=[dict(pc=pc,opcode=op,bytes=1,offset=175,use='write')for pc,op in by.items()if '(gp)'in op]
 assert len(gp)==1 and gp[0]['pc']==0x9380
 assert all(sha(p)==h for p,h in GUARDS.items())
 result=dict(schema='R68-independent-init-check-static',passed=True,
  product_identity=dict(round=67,files=380,model_inputs=256,manifest_sha256=MANIFEST_SHA),source_sha256=GUARDS,
  retained_whole_runtime_sha256=RUNTIME_SHA,whole_runtime_hash_recomputed=False,
  original_raw_read_scopes=[dict(start=f['start'],end_exclusive=f['end_exclusive'],**f['raw_scope'])for f in funcs],
  gap_92D0_9312_read=False,total_code_bytes=216,total_instructions=87,fresh_r2_invocations=4,
  fresh_r2_inputs_exact_separate_admitted_slices=True,raw_canonical_parent_fresh_complete=True,functions=funcs,
  direct_calls=calls,conditional_edges=cond,local_jumps=localj,indirect_transfers=indirect,PC_pairs=0,GP_memory=gp,
  expected_native_relocation_schema=dict(not_compiled=True,calls_R_RISCV_JAL_type17=1,calls_R_RISCV_RVC_JUMP_type45=5,
   local_2B_jump_preserve=True,no_symbolic_PC_pair=True,config_read_alias_requires_existing_same_body=True),
  confirmed_ROM_pointer_loads=[dict(pc=0x92a0,destination='a5',slot=0x4004c,width=4,fresh=True),dict(pc=0x92bc,destination='t1',slot=0x4004c,width=4,fresh=True)],
  limitations=['ROM4004C function/ABI/units/effects/return/retention remain unknown','local CFG assumes opaque calls return and preserve required saved registers',
   '12 stack bytes consumed does not prove ROM initialized them','no actual memory/UID/value was read; no output material was computed',
   'expected native schema is a review contract, not actual compiled-object evidence'],
  safety=dict(compiled=False,target_executed=False,emulated=False,hardware=False,network=False,ROM_or_identity_or_initialized_data_read=False,
   host_activation_generator=False,check_bypass_or_synthesized_success=False,unadmitted_code_read=False,product_stage_oldseal_or_helper_modified=False))
 out=OWN/'static-evidence.json';assert not out.exists()
 out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(out),sha256=sha(out),bytes=out.stat().st_size,code_bytes=216,instructions=87,direct_calls=len(calls),r2_invocations=4)))

if __name__=='__main__':main()
