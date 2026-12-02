"""R72 capture-only CFG, memory-width and PC-pair decode; no firmware run/read.
Non-control/non-memory arithmetic mnemonics remain producer observations.
The independent decoder inspects static fields, never register/memory values.
"""
import hashlib,json,pathlib,re,sys
OWN=pathlib.Path(__file__).resolve().parent
W=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
S=OWN.parent;P=W/'apk-analysis/tsl9-function-hardware/seventy-first-round'
D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');GUARDS={}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h)
 GUARDS[str(p)]=h;return p
def read(p,expected=None):return json.loads(pin(p,expected).read_text('utf-8-sig'))
def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v

def edge(pc,b):
 h=int.from_bytes(b[:2],'little')
 if h&3==3:
  w=int.from_bytes(b,'little');op=w&127
  if op==111:
   im=sx(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21)
   return dict(kind='direct',rd=(w>>7)&31,target=(pc+im)&0xffffffff)
  if op==99:
   im=sx(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13)
   return dict(kind='conditional',target=(pc+im)&0xffffffff,funct3=(w>>12)&7,rs1=(w>>15)&31,rs2=(w>>20)&31)
  if op==103:return dict(kind='indirect',rd=(w>>7)&31,rs1=(w>>15)&31,immediate=sx(w>>20,12))
 else:
  q=h&3;f=h>>13
  if q==1 and f in(1,5):
   im=sx(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)
   return dict(kind='direct',rd=1 if f==1 else 0,target=(pc+im)&0xffffffff)
  if q==1 and f in(6,7):
   im=sx(((h>>12)&1)<<8|((h>>10)&3)<<3|((h>>5)&3)<<6|((h>>3)&3)<<1|((h>>2)&1)<<5,9)
   return dict(kind='conditional',target=(pc+im)&0xffffffff,rs1=8+((h>>7)&7),zero_equal=f==6)
  if q==2 and f==4 and(h>>2)&31==0:return dict(kind='indirect',rd=1 if(h>>12)&1 else 0,rs1=(h>>7)&31,immediate=0)
 return None

def memory(b):
 h=int.from_bytes(b[:2],'little')
 if h&3==3:
  w=int.from_bytes(b,'little');op=w&127;f=(w>>12)&7
  if op==3:
   assert f in(0,1,2,4,5)
   return dict(use='read',width={0:1,1:2,2:4,4:1,5:2}[f],unsigned=f in(4,5),register=(w>>7)&31,base=(w>>15)&31,offset=sx(w>>20,12))
  if op==35:
   assert f in(0,1,2)
   return dict(use='write',width=1<<f,register=(w>>20)&31,base=(w>>15)&31,offset=sx(((w>>25)<<5)|((w>>7)&31),12))
 else:
  q=h&3;f=h>>13
  if q==2 and f==2:return dict(use='read',width=4,register=(h>>7)&31,base=2,offset=((h>>12)&1)<<5|((h>>4)&7)<<2|((h>>2)&3)<<6)
  if q==2 and f==6:return dict(use='write',width=4,register=(h>>2)&31,base=2,offset=((h>>9)&15)<<2|((h>>7)&3)<<6)
  if q==0 and f in(2,6):
   return dict(use='read'if f==2 else'write',width=4,register=8+((h>>2)&7),base=8+((h>>7)&7),offset=((h>>10)&7)<<3|((h>>6)&1)<<2|((h>>5)&1)<<6)
 return None

def main():
 pin(__file__);pin(sys.executable)
 manifest=read(D/'export-manifest.json','699cfc16fcfe0b769b7ad9b8819dbd7578010953d0fbc7af0f0d1bdbf2859854')
 assert(manifest['round'],len(manifest['files']),manifest['source_model_inputs'])==(71,400,264)
 v=read(D/'verification-local.json','df4f6350ac1e5769561366dd0c98e2b9dea5d903bf8671118d637df834a4e13d')
 assert v['passed']and v['memory_layer_undefined']==180 and v['product_manifest_sha256']==GUARDS[str(D/'export-manifest.json')]
 cap=read(S/'callback87c4-code.json','a55d6fb34bff27c6231870a05f3520293be7b5fcb09a9e536cffd67e5380ae5a')
 assert cap['passed']and(cap['start'],cap['end_exclusive'],cap['bytes'],cap['instructions'])==(0x87c4,0x8a3c,632,217)
 raw=bytes.fromhex(''.join(q['bytes']for q in cap['rows']))
 assert len(raw)==632 and hashlib.sha256(raw).hexdigest()==cap['raw_scope_sha256']=='71282c060369bb59e3914b9f28f1fdf97f40c9800c18ac1d2c8d0dc85a01cd4b'
 by={q['addr']:q for q in cap['rows']};assert len(by)==217
 pc=0x87c4;succ={};control=[];mem=[];pairs=[]
 for i,q in enumerate(cap['rows']):
  assert q['addr']==pc and len(bytes.fromhex(q['bytes']))==q['size'];b=bytes.fromhex(q['bytes']);x=edge(pc,b);z=memory(b)
  if x:control.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],opcode=q['opcode'],**x))
  if z:mem.append(dict(pc=pc,opcode=q['opcode'],**z))
  if x and x['kind']=='conditional':n=[x['target'],pc+q['size']]
  elif x and x['kind']=='direct':
   assert x['rd']==0;n=[x['target']]
  elif x and x['kind']=='indirect'and x['rd']==0:
   assert(x['rs1'],x['immediate'])==(1,0);n=[]
  else:n=[pc+q['size']]
  assert all(0x87c4<=a<0x8a3c for a in n);succ[pc]=n
  word=int.from_bytes(b,'little')
  if len(b)==4 and word&127==23:
   lo=cap['rows'][i+1];lw=int.from_bytes(bytes.fromhex(lo['bytes']),'little');reg=(word>>7)&31
   assert lo['addr']==pc+4 and lo['size']==4 and lw&127==19 and(lw>>12)&7==0 and(lw>>15)&31==reg and(lw>>7)&31==reg
   target=(pc+(word&0xfffff000)+sx(lw>>20,12))&0xffffffff
   pairs.append(dict(HI_pc=pc,LO_pc=lo['addr'],register=reg,original_numeric_target=target,hi_type=23,lo_type=24,LO_anchor='own HI instruction'))
  pc+=q['size']
 assert pc==0x8a3c
 seen=set();todo=[0x87c4]
 while todo:
  a=todo.pop()
  if a in seen:continue
  assert a in succ;seen.add(a);todo.extend(succ[a])
 edges=[[a,b]for a,ns in succ.items()for b in ns]
 assert seen==set(by)and sorted(edges)==sorted(cap['edges'])and cap['CFG_reachable_nodes']==217
 calls=[q for q in control if q['kind']=='indirect'and q['rd']==1]
 assert len(calls)==15 and all(q['size']==2 for q in calls)
 assert not any(q['kind']=='direct'and q['rd']==1 for q in control)
 returns=[q for q in control if q['kind']=='indirect'and q['rd']==0];assert len(returns)==1 and returns[0]['pc']==0x8834
 assert[(q['HI_pc'],q['LO_pc'],q['original_numeric_target'])for q in pairs]==[(0x8870,0x8874,0x2000b18c),(0x88ba,0x88be,0x2000bdf8),(0x891c,0x8920,0x2000b18c),(0x8934,0x8938,0x2000bdf8),(0x8a2a,0x8a2e,0x19a78)]
 stack=[q for q in mem if q['base']==2]
 assert len(stack)==22 and all(q['width']==4 for q in stack)
 assert sorted(q['offset']for q in stack if q['use']=='write')==sorted(q['offset']for q in stack if q['use']=='read')==list(range(4,48,4))
 gp=[q for q in mem if q['base']==3];assert[(q['pc'],q['use'],q['width'],q['offset'])for q in gp]==[(0x883e,'read',1,156),(0x8848,'read',1,160)]
 key={0x87c6:'slli a5, a1, 0x10',0x87e0:'srai a5, a5, 0x10',0x87e2:'mv s0, a1',
  0x8836:'andi a5, a1, 8',0x8842:'mv s4, a0',0x884c:'li a0, 0',0x885e:'lhu s5, 2(a5)',
  0x8884:'lhu s3, 2(a5)',0x8888:'lhu s6, 4(a5)',0x8894:'bne a0, a5, 0x88fe',
  0x8898:'sub s3, s3, s6',0x88a6:'srai s6, s6, 0x10',0x88b6:'addi a0, a0, -3',
  0x8954:'sw a0, 4(s1)',0x8956:'beqz a0, 0x89e4',0x8978:'andi a0, a0, 1',
  0x89ac:'mv a5, gp',0x89b0:'lhu a5, 42(a5)',0x89c6:'lhu a5, 4(s6)',0x89ca:'lhu a4, 2(s1)',0x89d4:'sh a5, 4(s6)'}
 for a,op in key.items():assert by[a]['opcode']==op,(hex(a),by[a]['opcode'])
 table=[(0x87f0,[0x87ec],108),(0x880c,[0x8806],300),(0x8816,[0x8812],104),
  (0x8890,[0x888c],316),(0x88b4,[0x88ae],184),(0x88ec,[0x88ea],80),
  (0x8952,[0x8942],296),(0x896a,[0x895c],76),(0x8976,[0x896c],316),
  (0x8988,[0x8980],300),(0x89a8,[0x899e,0x89ee],88),(0x89c2,[0x89bc],212),
  (0x89dc,[0x89d8],80),(0x8a1a,[0x8a08],424),(0x8a34,[0x8a26],420)]
 assert {q['pc']for q in calls}=={q[0]for q in table}
 mmap={q['pc']:q for q in mem};rom=[]
 for call,loads,slot in table:
  for a in loads:
   assert mmap[a]['use']=='read'and mmap[a]['width']==4 and mmap[a]['offset']==slot
  rom.append(dict(call_pc=call,pointer_load_PCs=loads,slot_operand=slot,numeric_slot=0x40000+slot,fresh_per_load=True,actual_pointer_or_ABI_read=False))
 source_path=D/'experiments/tsl9-contract-model/src/target_ble_platform.c';text=pin(source_path).read_text('utf-8');lines=text.splitlines()
 first=next(i for i,x in enumerate(lines)if'section(".text.tsl9_runtime_unported_8e82")'in x);last=next(i for i in range(first+1,len(lines))if lines[i]=='}')
 caller=[]
 for i in range(first,last+1):
  x=re.search(r'"(.*?) # original 0x([0-9a-f]+)',lines[i])
  if x:caller.append(dict(pc=int(x[2],16),instruction=x[1],source_line=i+1))
 cmap={q['pc']:q for q in caller}
 for a in(0x8ed0,0x8f5a,0x8f6c):assert'tsl9_runtime_unported_87c4'in cmap[a]['instruction']
 assert[(a,cmap[a]['instruction'])for a in(0x8ecc,0x8f56,0x8f68)]==[(a,'lw a5, 128(s0)')for a in(0x8ecc,0x8f56,0x8f68)]
 cr=[]
 for lang in('c','cpp'):
  rp=P/f'destination-image-platform-native-{lang}.json';r=read(rp);row=next(x for x in r['ble_bodies']if x['original_va']==0x8e82)
  assert r['passed']and row['nonrelocated_bytes_identical']and row['actual_bytes']==356
  ps=[x for x in row['pc_relative_pairs']if x['symbol']=='tsl9_runtime_unported_87c4'];assert[x['hi_offset']for x in ps]==[78,216,234]and all(x['anchor_verified']for x in ps)
  assert next(x for x in row['pc_relative_pairs']if x['symbol']=='__tsl9_ble_state')['original_target']==0x2000b18c
  h=[h for path,h in r['source_sha256'].items()if pathlib.Path(path).name=='target_ble_platform.c'];assert h==[GUARDS[str(source_path)]]
  cr.append(dict(language=lang,path=str(rp),pointer='/ble_bodies/'+str(r['ble_bodies'].index(row)),record=row))
 assert all(sha(p)==h for p,h in GUARDS.items())
 out=dict(schema='R72-independent-87C4-static-contract',passed=True,
  baseline=dict(round=71,files=400,model_inputs=264,memory_layer_UND=180,manifest_sha256=GUARDS[str(D/'export-manifest.json')],verification_sha256=GUARDS[str(D/'verification-local.json')]),
  sources_sha256=GUARDS,capture=dict(path=str(S/'callback87c4-code.json'),producer_schema=cap['schema'],start=0x87c4,end_exclusive=0x8a3c,bytes=632,instructions=217,raw_scope_sha256=cap['raw_scope_sha256']),
  producer_schema_name_stale_AEEC=True,identity_checked_from_bounds_count_digest_not_schema=True,
  independent_decoding_scope='all control immediates, memory widths/registers/offsets, five PC pairs; remaining arithmetic mnemonics retained from producer',
  rows=cap['rows'],control_edges=control,CFG=dict(nodes=217,edges=edges,edge_count=len(edges),all_reachable=True,return_PC=0x8834,call_abstraction='opaque calls return; actual return/ABI unknown'),
  direct_calls=0,indirect_calls=15,ROM_pointer_load_sites=16,ROM_boundaries=rom,PC_pairs=pairs,expected_HI23=5,expected_LO24=5,
  memory_operations=mem,SP_memory=stack,direct_GP_memory=gp,
  derived_GP_reads=[dict(pc=0x885e,offset_expression='158+4*selected_index',width=2),dict(pc=0x89b0,offset_expression='42',width=2)],
  address_only_GP_operands=[dict(pc=0x8858,offset=156),dict(pc=0x887c,offset=136),dict(pc=0x8970,offset=136),dict(pc=0x89ac,offset=0)],
  caller_source=dict(path=str(source_path),first_line=first+1,last_line=last+1,rows=caller),caller_receipts=cr,
  expected_native_obligations=dict(not_compiled=True,direct_call_relocations=0,HI_LO_relocations=10,distinct_numeric_origins=3,
   origin_points=[0x2000b18c,0x2000bdf8,0x19a78],ROM_function_pointers_opaque=True,opaque19A78_contents_not_read=True),
  safety=dict(new_original_BIN_or_canonical_or_data_or_ROM_or_other_body_read=False,compiled=False,target_executed=False,emulated=False,network=False,hardware=False,
   product_parentstage_oldseal_or_helper_modified=False))
 path=OWN/'static-evidence.json';assert not path.exists();path.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(path),sha256=sha(path),bytes=path.stat().st_size,instructions=217,code_bytes=632,CFG_edges=len(edges),conditional=sum(x['kind']=='conditional'for x in control),local_jumps=sum(x['kind']=='direct'for x in control),indirect_calls=15,pairs=5)))
if __name__=='__main__':main()
