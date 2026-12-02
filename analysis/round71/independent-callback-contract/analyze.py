"""R71 capture-only instruction/CFG audit plus retained AF18 caller metadata.
No original image/canonical/data reads, target execution, emulation or compile.
The decoder checks instruction fields; it does not run callback logic.
"""
import hashlib,json,pathlib,re,sys
OWN=pathlib.Path(__file__).resolve().parent
W=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
S=OWN.parent;P=W/'apk-analysis/tsl9-function-hardware/seventieth-round'
D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
GUARDS={}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h)
 GUARDS[str(p)]=h;return p
def read(p,expected=None):return json.loads(pin(p,expected).read_text('utf-8-sig'))
def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v

def decode(pc,b):
 """Only the admitted instruction families; outputs static fields, no state."""
 h=int.from_bytes(b[:2],'little')
 if h&3==3:
  assert len(b)==4;w=int.from_bytes(b,'little');op=w&127;rd=(w>>7)&31;f=(w>>12)&7;rs1=(w>>15)&31;rs2=(w>>20)&31
  if op==19:
   assert f in(0,4,7)
   return dict(kind={0:'ADDI',4:'XORI',7:'ANDI'}[f],rd=rd,rs1=rs1,immediate=sx(w>>20,12))
  if op==3:
   assert f==4;return dict(kind='LBU',rd=rd,rs1=rs1,immediate=sx(w>>20,12),access_bytes=1)
  if op==35:
   assert f==0;return dict(kind='SB',rs1=rs1,rs2=rs2,immediate=sx(((w>>25)<<5)|((w>>7)&31),12),access_bytes=1)
  if op==99:
   assert f in(1,6)
   im=sx(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13)
   return dict(kind='BNE'if f==1 else'BLTU',rs1=rs1,rs2=rs2,target=(pc+im)&0xffffffff)
  raise AssertionError(('unadmitted instruction family',hex(pc),op))
 assert len(b)==2;q=h&3;f=h>>13;rd=(h>>7)&31
 if q==1 and f in(0,2):
  im=sx(((h>>12)&1)<<5|((h>>2)&31),6)
  return dict(kind='C.ADDI'if f==0 else'C.LI',rd=rd,immediate=im)
 if q==1 and f==6:
  im=sx(((h>>12)&1)<<8|((h>>10)&3)<<3|((h>>5)&3)<<6|((h>>3)&3)<<1|((h>>2)&1)<<5,9)
  return dict(kind='C.BEQZ',rs1=8+((h>>7)&7),target=(pc+im)&0xffffffff)
 if q==2 and f==4 and(h>>2)&31==0 and(h>>12)&1==0:
  assert rd==1;return dict(kind='RET',rd=0,rs1=1)
 raise AssertionError(('unadmitted compressed family',hex(pc),h))

EXPECTED={
 0xaeec:dict(kind='ANDI',rd=15,rs1=11,immediate=1),
 0xaef0:dict(kind='C.LI',rd=10,immediate=0),
 0xaef2:dict(kind='C.BEQZ',rs1=15,target=0xaf16),
 0xaef4:dict(kind='ADDI',rd=15,rs1=3,immediate=192),
 0xaef8:dict(kind='ADDI',rd=13,rs1=3,immediate=195),
 0xaefc:dict(kind='C.LI',rd=12,immediate=2),
 0xaefe:dict(kind='LBU',rd=14,rs1=15,immediate=1,access_bytes=1),
 0xaf02:dict(kind='BLTU',rs1=12,rs2=14,target=0xaf0c),
 0xaf06:dict(kind='C.ADDI',rd=14,immediate=1),
 0xaf08:dict(kind='SB',rs1=15,rs2=14,immediate=1,access_bytes=1),
 0xaf0c:dict(kind='C.ADDI',rd=15,immediate=1),
 0xaf0e:dict(kind='BNE',rs1=15,rs2=13,target=0xaefe),
 0xaf12:dict(kind='XORI',rd=10,rs1=11,immediate=1),
 0xaf16:dict(kind='RET',rd=0,rs1=1)}

def main():
 pin(__file__);pin(sys.executable)
 m=read(D/'export-manifest.json','864356429d31b89bbf02f28da136a619852cee7af98096c8fcebd279130ad1ca')
 assert(m['round'],len(m['files']),m['source_model_inputs'])==(70,397,264)
 v=read(D/'verification-local.json','69a4bb6b9f441adee7cfe809fbbd400f0402f2935990635539c6b9b55ade6d9e')
 assert v['passed']and v['product_manifest_sha256']==GUARDS[str(D/'export-manifest.json')]and v['memory_layer_undefined']==181
 cap=read(S/'callback-aeec-code.json','d387720d01d8907396f0ba9c85c3b440bbc66ffc25dc204aad24717366238dd5')
 assert cap['passed']and(cap['start'],cap['end_exclusive'],cap['bytes'],cap['instructions'])==(0xaeec,0xaf18,44,14)
 raw=bytes.fromhex(''.join(q['bytes']for q in cap['rows']))
 assert len(raw)==44 and hashlib.sha256(raw).hexdigest()==cap['raw_scope_sha256']=='d1f2d0de4dd272831b4492ac0d73127bc4733992f43532c7e711179510e9fe16'
 pc=0xaeec;rows=[];succ={}
 for q in cap['rows']:
  assert q['addr']==pc and len(bytes.fromhex(q['bytes']))==q['size']
  parsed=decode(pc,bytes.fromhex(q['bytes']));assert parsed==EXPECTED[pc],(hex(pc),parsed)
  rows.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],producer_opcode=q['opcode'],decoded=parsed))
  if parsed['kind']=='RET':n=[]
  elif'target'in parsed:n=[parsed['target'],pc+q['size']]
  else:n=[pc+q['size']]
  succ[pc]=n;pc+=q['size']
 assert pc==0xaf18 and len(rows)==14 and {q['pc']for q in rows}==set(EXPECTED)
 seen=set();todo=[0xaeec]
 while todo:
  a=todo.pop()
  if a in seen:continue
  assert a in succ;seen.add(a);todo.extend(succ[a])
 edges=[[a,b]for a,ns in succ.items()for b in ns]
 assert seen==set(succ)and len(edges)==16 and sorted(edges)==sorted(cap['edges'])and not cap['external']
 source_path=D/'experiments/tsl9-contract-model/src/target_feature_init.c'
 source=pin(source_path).read_text('utf-8');lines=source.splitlines()
 first=next(i for i,x in enumerate(lines)if'section(".text.tsl9_feature_init_af18")'in x)
 last=next(i for i in range(first+1,len(lines))if lines[i]=='}')
 caller=[]
 for i in range(first,last+1):
  match=re.search(r'"(.*?) # original 0x([0-9a-f]+)',lines[i])
  if match:caller.append(dict(original_pc=int(match[2],16),instruction=match[1],source_line=i+1))
 assert len(caller)==28 and caller[0]['original_pc']==0xaf18 and caller[-1]['original_pc']==0xaf64
 by={r['original_pc']:r['instruction']for r in caller}
 needed={0xaf1c:'lui s1, 0x40',0xaf20:'lw a5, 72(s1)',0xaf24:'addi s0, gp, 192',
  0xaf2a:'li a2, 4',0xaf2c:'li a1, 0',0xaf2e:'mv a0, s0',0xaf30:'jalr a5',
  0xaf34:'sb a5, 1(s0)',0xaf38:'li a5, 771',0xaf3c:'sh a5, 2(s0)',0xaf40:'lw a5, 128(s1)',
  0xaf4c:'jalr a5',0xaf4e:'sb a0, 0(s0)',0xaf54:'lw t1, 556(s1)',0xaf5c:'li a2, 1600',0xaf60:'li a1, 1',0xaf64:'jr t1'}
 for a,ins in needed.items():assert by[a]==ins
 assert'andi a0'not in'\n'.join(r['instruction']for r in caller)
 caller_receipts=[]
 for lang in('c','cpp'):
  p=P/f'destination-image-platform-native-{lang}.json';r=read(p)
  row=next(x for x in r['feature_init_bodies']if x['original_va']==0xaf18)
  assert r['passed']and row['nonrelocated_bytes_identical']and row['actual_bytes']==78
  assert row['symbolic_jumps']==[]and row['pc_relative_pairs']==[dict(hi_offset=44,lo_offset=48,original_target=0xaeec,symbol='tsl9_runtime_unported_aeec',addend=0,hi_type=23,lo_type=24,anchor_verified=True)]
  h=[h for name,h in r['source_sha256'].items()if pathlib.Path(name).name=='target_feature_init.c'];assert h==[GUARDS[str(source_path)]]
  assert'tsl9_runtime_unported_aeec'in r['undefined_symbols']
  caller_receipts.append(dict(language=lang,path=str(p),pointer='/feature_init_bodies/'+str(r['feature_init_bodies'].index(row)),record=row))
 writes=sorted({q['decoded']['rd']for q in rows if'rd'in q['decoded']and q['decoded']['kind']!='RET'})
 assert writes==[10,12,13,14,15]
 assert all(sha(p)==h for p,h in GUARDS.items())
 result=dict(schema='R71-independent-callback-static-contract',passed=True,
  baseline=dict(round=70,files=397,model_inputs=264,memory_layer_UND=181,manifest_sha256=GUARDS[str(D/'export-manifest.json')],verification_sha256=GUARDS[str(D/'verification-local.json')]),
  source_sha256=GUARDS,admitted_capture=dict(path=str(S/'callback-aeec-code.json'),start=0xaeec,end_exclusive=0xaf18,bytes=44,instructions=14,raw_scope_sha256=cap['raw_scope_sha256']),
  independent_comparison='capture bytes decoded independently; no new raw/canonical or fresh-r2 comparison',
  retained_producer_comparison=cap['fresh_decoder'],rows=rows,CFG=dict(nodes=14,edges=edges,edge_count=16,all_reachable=True,returns=[0xaf16],external=[]),
  register_writes=writes,calls=0,PC_pairs=0,expected_external_symbols=0,expected_relocations=0,stack_accesses=0,
  GP_address_operands=[dict(pc=0xaef4,offset=192),dict(pc=0xaef8,offset=195)],
  direct_memory_contract=dict(read_pc=0xaefe,write_pc=0xaf08,width=1,read_unsigned=True,GP_offsets=[193,194,195],
   conditional_store='store original_byte+1 only for original_byte<=2; bytes3..255 remain unchanged',offset192_untouched=True),
  caller_source=dict(path=str(source_path),first_line=first+1,last_line=last+1,rows=caller),caller_receipts=caller_receipts,
  unknowns=['ROM40080 registration/invocation/ABI is not established by the retained address reference',
   'no execution, memory values, physical mapping, GP correctness or concurrent access behavior was observed',
   'return raw32 and argument roles are register contracts, not a proved callback API'],
  safety=dict(new_original_BIN_or_canonical_or_data_or_UID_or_ROM_read=False,compiled=False,target_executed=False,emulated=False,network=False,hardware=False,
   product_parentstage_oldseal_or_helper_modified=False))
 out=OWN/'static-evidence.json';assert not out.exists();out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),instructions=14,code_bytes=44,CFG_edges=16,external_symbols=0,expected_relocations=0)))
if __name__=='__main__':main()
