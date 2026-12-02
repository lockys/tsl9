"""R60 static code/CFG/address-pair audit of one explicitly admitted handler.

Calls are opaque returning boundaries in the intraprocedural CFG. This is not
an interpreter, CPU emulator, target execution, allocation or ROM ABI proof.
"""
import collections,hashlib,json,pathlib,re,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
SKILL=pathlib.Path('C:/Users/locky/.agents/skills/reverse-engineer-anything/SKILL.md')
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
START=0x11844;END=0x12388;GUARDS={}
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h,expected)
 GUARDS[str(p)]=h;return p
def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v
def edge(pc,b):
 a=int.from_bytes(b[:2],'little')
 if a&3==3:
  w=int.from_bytes(b,'little');op=w&127
  if op==111:
   im=sx(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21)
   return dict(kind='direct',rd=(w>>7)&31,target=(pc+im)&0xffffffff)
  if op==99:
   im=sx(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13)
   return dict(kind='conditional',target=(pc+im)&0xffffffff,funct3=(w>>12)&7,rs1=(w>>15)&31,rs2=(w>>20)&31)
  if op==103:return dict(kind='indirect',rd=(w>>7)&31,rs1=(w>>15)&31,immediate=sx(w>>20,12))
 else:
  q=a&3;f=a>>13
  if q==1 and f in(1,5):
   im=sx(((a>>12)&1)<<11|((a>>11)&1)<<4|((a>>9)&3)<<8|((a>>8)&1)<<10|((a>>7)&1)<<6|((a>>6)&1)<<7|((a>>3)&7)<<1|((a>>2)&1)<<5,12)
   return dict(kind='direct',rd=1 if f==1 else 0,target=(pc+im)&0xffffffff)
  if q==1 and f in(6,7):
   im=sx(((a>>12)&1)<<8|((a>>10)&3)<<3|((a>>5)&3)<<6|((a>>3)&3)<<1|((a>>2)&1)<<5,9)
   return dict(kind='conditional',target=(pc+im)&0xffffffff,rs1=8+((a>>7)&7),zero_equal=f==6)
  if q==2 and f==4 and(a>>2)&31==0:return dict(kind='indirect',rd=1 if(a>>12)&1 else 0,rs1=(a>>7)&31,immediate=0)
 return None
def main():
 pin(__file__);pin(SKILL);pin(SKILL.parent/'references/native-and-artifacts.md');pin(R2)
 pin(BIN,'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc')
 canonical=json.loads(pin(CAN,'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8').read_text('utf-8'))
 manifest=pin(PRODUCT/'export-manifest.json','764c53a16d465a9b7ca746f5482be7df393d1649374ff4c106b57e0525af0f68')
 product=json.loads(manifest.read_text('utf-8'));assert product['round']==59 and len(product['files'])==331 and product['source_model_inputs']==231
 cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {END-START} @ {hex(START)}',str(BIN)]
 run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',check=True,timeout=45)
 rows=json.loads(run.stdout);selected=[q for q in canonical if START<=q['addr']<END]
 assert len(rows)==len(selected)==915 and END-START==2884
 with BIN.open('rb')as f:f.seek(START-0x8000);raw=f.read(END-START)
 pc=START;edges=[];pairs=[]
 for i,(q,c)in enumerate(zip(rows,selected)):
  assert q['addr']==pc and all(q[k]==c[k]for k in('addr','size','bytes','opcode'))
  b=bytes.fromhex(q['bytes']);assert len(b)==q['size']and b==raw[pc-START:pc-START+len(b)]
  e=edge(pc,b)
  if e:
   if 'target'in e:assert e['target']==q.get('jump')
   edges.append(dict(pc=pc,size=q['size'],instruction=q['opcode'],**e))
  if q['opcode'].startswith('auipc '):
   hi=int.from_bytes(b,'little');n=rows[i+1];lo=int.from_bytes(bytes.fromhex(n['bytes']),'little');op=lo&127
   assert len(b)==n['size']==4 and n['addr']==pc+4 and hi&127==23 and(lo>>15)&31==(hi>>7)&31
   if op==35:
    imm=sx((lo>>25)<<5|(lo>>7)&31,12);kind='S';use='write';width={0:1,1:2,2:4}[(lo>>12)&7]
   else:
    assert op in(3,19)
    imm=sx(lo>>20,12);kind='I';use='read'if op==3 else'address';width={0:1,1:2,2:4,4:1,5:2}[(lo>>12)&7]if op==3 else 0
    if op==19:assert(lo>>12)&7==0
   target=(pc+(hi&0xfffff000)+imm)&0xffffffff
   pairs.append(dict(hi_pc=pc,lo_pc=n['addr'],hi_bytes=q['bytes'],lo_bytes=n['bytes'],hi_register=(hi>>7)&31,lo_form=kind,use=use,access_bytes=width,computed_original_target=target,hi_opcode=q['opcode'],lo_opcode=n['opcode'],reference_role='address only; target contents/extent/ABI not inspected',allocation_or_final_binding_proved=False))
  pc+=q['size']
 assert pc==END and len(pairs)==46
 assert collections.Counter(p['lo_form']for p in pairs)=={'I':36,'S':10}
 addresses={q['addr']for q in rows};by={q['addr']:q for q in rows};emap={e['pc']:e for e in edges};succ={a:[]for a in addresses};leaders={START};calls=[];indirect=[];returns=[];localjumps=[];conditions=[]
 for q in rows:
  pc=q['addr'];nextpc=pc+q['size'];e=emap.get(pc)
  if e and e['kind']=='conditional':
   assert e['target']in addresses and nextpc in addresses;succ[pc]=[e['target'],nextpc];leaders.update(succ[pc]);conditions.append(e)
  elif e and e['kind']=='direct':
   if e['rd']==1:
    assert nextpc in addresses;succ[pc]=[nextpc];leaders.add(nextpc);calls.append(e)
   else:
    assert e['rd']==0 and e['target']in addresses;succ[pc]=[e['target']];leaders.add(e['target']);localjumps.append(e)
   if nextpc in addresses:leaders.add(nextpc)
  elif e and e['kind']=='indirect':
   if e['rd']==1:
    assert nextpc in addresses;succ[pc]=[nextpc];leaders.add(nextpc);indirect.append(e)
   else:assert(e['rd'],e['rs1'],e['immediate'])==(0,1,0);returns.append(e)
   if nextpc in addresses:leaders.add(nextpc)
  else:assert nextpc in addresses;succ[pc]=[nextpc]
 assert len(calls)==15 and len(indirect)==32 and len(returns)==1 and returns[0]['pc']==0x122ca
 assert len(conditions)==172 and len(localjumps)==42
 reachable=set();todo=[START]
 while todo:
  a=todo.pop()
  if a in reachable:continue
  reachable.add(a);todo.extend(succ[a])
 ordered=sorted(leaders);blocks=[];owner={}
 for i,start in enumerate(ordered):
  end=ordered[i+1]if i+1<len(ordered)else END;contents=[q for q in rows if start<=q['addr']<end]
  if not contents:continue
  block=dict(start=start,end_exclusive=end,instructions=len(contents),last_pc=contents[-1]['addr'],successors=succ[contents[-1]['addr']]);blocks.append(block)
  for q in contents:owner[q['addr']]=block
 # Every selected indirect call has a fresh load to the target register in its
 # own lexical basic block. The numeric contents/base/ROM ABI remain unknown.
 indirect_loads=[]
 for call in indirect:
  reg={15:'a5'}[call['rs1']];block=owner[call['pc']];prefix=[q for q in rows if block['start']<=q['addr']<call['pc']]
  writers=[]
  for q in prefix:
   op=q['opcode'].split()[0];arg=q['opcode'].split(None,1)[1].split(',')[0]if' 'in q['opcode']else''
   if arg==reg and op not in('sw','sh','sb')and not op.startswith('b'):writers.append(q)
  assert writers and writers[-1]['opcode'].startswith(('lw '+reg+',')),(call,writers)
  load=writers[-1];indirect_loads.append(dict(call_pc=call['pc'],call_bytes=by[call['pc']]['bytes'],target_register=reg,block_start=block['start'],fresh_load_pc=load['addr'],fresh_load_opcode=load['opcode'],no_intervening_target_register_definition=True,local_freshness_only=True,loaded_pointer_value_or_ROM_ABI_proved=False))
 assert [(q['addr'],q['opcode'])for q in rows if q['opcode'].startswith(('addi sp,','mv sp,'))]==[(START,'addi sp, sp, -48'),(0x122c8,'addi sp, sp, 48')]
 assert not any('s11'in q['opcode']for q in rows)
 assert all(sha(p)==h for p,h in GUARDS.items())
 result=dict(schema='R60-independent-full-event-handler-static-evidence',passed=True,product_identity=dict(round=59,files=331,model_inputs=231,manifest_sha256=GUARDS[str(manifest)]),source_sha256=GUARDS,r2_command=cmd,r2_stderr=run.stderr.strip(),start=START,end_exclusive=END,code_bytes=len(raw),instructions=len(rows),code_sha256=hashlib.sha256(raw).hexdigest(),fresh_raw_canonical_complete=True,rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows],control_edges=edges,CFG=dict(nodes=len(rows),edges=sum(len(v)for v in succ.values()),blocks=blocks,reachable_instruction_nodes=len(reachable),unreachable_instruction_addresses=sorted(addresses-reachable),all_local_branch_jump_targets_are_instruction_boundaries=True,fallthrough_beyond_END=False,calls_assumed_return_for_intraprocedural_graph_only=True,callability_or_semantic_path_feasibility_proved=False),direct_calls=calls,direct_target_counts={str(k):v for k,v in collections.Counter(e['target']for e in calls).items()},indirect_calls=indirect_loads,common_return=returns[0],adjacent_PC_pairs=pairs,PC_pair_counts=dict(total=len(pairs),I=36,S=10,use=dict(collections.Counter(p['use']for p in pairs))),frame=dict(bytes=48,saved_registers=['ra']+[f's{i}'for i in range(11)],common_epilogue_start=0x122ae,return_move_PC=0x122c6,return_register='a0 <- full32 a5',final_uint16_truncation=False),canonical_or_product_modified=False,extra_original_callee_or_initialized_identity_RF_version_data_interpreted=False,target_compiled=False,target_executed=False,emulated=False,network=False,hardware=False)
 out=OWN/'static-evidence.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),code_bytes=len(raw),instructions=len(rows),direct_calls=len(calls),indirect_calls=len(indirect),pairs=len(pairs),blocks=len(blocks),reachable=len(reachable))))
if __name__=='__main__':main()
