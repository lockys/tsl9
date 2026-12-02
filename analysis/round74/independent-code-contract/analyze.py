"""R74 bounded capture-only RV32 contract checker. No target producer/run.

Original-carrier and canonical files are deliberately never opened. The sealed
ELF helper reads old header/symbol/relocation metadata; no RO payload is needed.
"""
import argparse, collections, hashlib, json, pathlib, re, runpy, struct, sys
OWN=pathlib.Path(__file__).resolve().parent
R=OWN.parent;W=R.parents[2];P=R.parent/'seventy-third-round'
GUARDS={}
REG=['zero','ra','sp','gp','tp','t0','t1','t2','s0','s1','a0','a1','a2','a3','a4','a5','a6','a7','s2','s3','s4','s5','s6','s7','s8','s9','s10','s11','t3','t4','t5','t6']
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pin(p,h=None):
 p=pathlib.Path(p);actual=sha(p)
 if h is not None:assert actual==h,(str(p),actual,h)
 GUARDS[str(p)]=actual;return p
def read(p,h=None):return json.loads(pin(p,h).read_text('utf-8-sig'))
def sx(v,n):return(v&((1<<(n-1))-1))-(v&(1<<(n-1)))
def bword(r):return int.from_bytes(bytes.fromhex(r['bytes']),'little')
def target_text(r):return int(r['opcode'].rsplit(' ',1)[-1],0)

def decode(r):
 w=bword(r);n=r['size'];pc=r['addr'];mn=r['opcode'].split()[0]
 assert n in(2,4)and n==len(bytes.fromhex(r['bytes']))and bool(w&3==3)==(n==4)
 out=dict(kind='ordinary',fallthrough=True)
 if n==4:
  op=w&127;f=(w>>12)&7;rd=(w>>7)&31;rs1=(w>>15)&31;rs2=(w>>20)&31
  allowed={3:{'lb','lbu','lh','lhu','lw'},19:{'addi','andi','li','ori','seqz','slli','sltiu','srli','xori','srai'},23:{'auipc'},35:{'sb','sh','sw'},51:{'add','snez','sub'},55:{'lui'},99:{'beq','beqz','bgez','bleu','blt','bltu','bne','bnez'},111:{'j','jal'}}
  assert op in allowed and mn in allowed[op],(r,'unsupported raw encoding')
  if op==111:
   imm=((w>>31)<<20)|(((w>>12)&255)<<12)|(((w>>20)&1)<<11)|(((w>>21)&1023)<<1)
   out=dict(kind='call'if rd else'jmp',fallthrough=rd!=0,rd=rd,target=(pc+sx(imm,21))&0xffffffff,relocation=17)
   assert rd in(0,1)and out['target']==target_text(r)
  elif op==99:
   imm=((w>>31)<<12)|(((w>>7)&1)<<11)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1)
   out=dict(kind='branch',fallthrough=True,target=(pc+sx(imm,13))&0xffffffff,funct3=f,rs1=REG[rs1],rs2=REG[rs2])
   assert out['target']==target_text(r)
  elif op in(3,35):
   typ={0:('lb',1,True),1:('lh',2,True),2:('lw',4,None),4:('lbu',1,False),5:('lhu',2,False)}if op==3 else{0:('sb',1,None),1:('sh',2,None),2:('sw',4,None)}
   assert f in typ and mn==typ[f][0]
   imm=w>>20 if op==3 else((w>>25)<<5)|((w>>7)&31)
   out['memory']=dict(use='read'if op==3 else'write',base=REG[rs1],offset=sx(imm,12),bytes=typ[f][1],signed=typ[f][2],reg=REG[rd if op==3 else rs2])
   match=re.fullmatch(r'(\w+) (\w+), (-?\d+)\((\w+)\)',r['opcode']);assert match
   assert (match[2],int(match[3]),match[4])==(out['memory']['reg'],out['memory']['offset'],out['memory']['base'])
  if op==19 and mn in('andi','ori','xori'):
   out['mask']=dict(operation=mn,immediate=sx(w>>20,12));assert int(r['opcode'].rsplit(' ',1)[-1],0)==out['mask']['immediate']
  if op==19 and mn=='addi'and rs1==3:
   out['gp_address']=dict(reg=REG[rd],offset=sx(w>>20,12))
 else:
  q=w&3;f=w>>13
  allowed={(0,0):{'addi'},(0,2):{'lw'},(1,0):{'addi'},(1,2):{'li'},(1,3):{'addi','lui'},(1,4):{'and','andi','or','srai','srli'},(1,5):{'j'},(1,6):{'beqz'},(1,7):{'bnez'},(2,0):{'slli'},(2,2):{'lw'},(2,4):{'add','jalr','mv','ret'},(2,6):{'sw'}}
  assert(q,f)in allowed and mn in allowed[q,f],(r,'unsupported compressed encoding')
  if q==1 and f==5:
   imm=(((w>>12)&1)<<11)|(((w>>11)&1)<<4)|(((w>>9)&3)<<8)|(((w>>8)&1)<<10)|(((w>>7)&1)<<6)|(((w>>6)&1)<<7)|(((w>>3)&7)<<1)|(((w>>2)&1)<<5)
   out=dict(kind='jmp',fallthrough=False,rd=0,target=(pc+sx(imm,12))&0xffffffff,relocation=45);assert out['target']==target_text(r)
  elif q==1 and f in(6,7):
   imm=(((w>>12)&1)<<8)|(((w>>5)&3)<<6)|(((w>>2)&1)<<5)|(((w>>10)&3)<<3)|(((w>>3)&3)<<1)
   out=dict(kind='branch',fallthrough=True,target=(pc+sx(imm,9))&0xffffffff,funct3=0 if f==6 else 1,rs1=REG[8+((w>>7)&7)],rs2='zero');assert out['target']==target_text(r)
  elif q==2 and f==4 and(w>>2)&31==0:
   base=(w>>7)&31;rd=1 if(w>>12)&1 else 0
   assert base!=0
   if rd:assert mn=='jalr';out=dict(kind='indirect-call',fallthrough=True,rd=1,base=REG[base],offset=0)
   else:assert base==1 and mn=='ret';out=dict(kind='ret',fallthrough=False,rd=0,base='ra',offset=0)
  elif mn=='andi':
   assert q==1 and f==4 and(w>>10)&3==2
   out['mask']=dict(operation='andi',immediate=sx((((w>>12)&1)<<5)|((w>>2)&31),6));assert int(r['opcode'].rsplit(' ',1)[-1],0)==out['mask']['immediate']
  if mn in('lw','sw'):
   if q==0:
    base=8+((w>>7)&7);reg=8+((w>>2)&7);off=(((w>>5)&1)<<6)|(((w>>10)&7)<<3)|(((w>>6)&1)<<2)
   elif mn=='lw':base=2;reg=(w>>7)&31;off=(((w>>2)&3)<<6)|(((w>>12)&1)<<5)|(((w>>4)&7)<<2)
   else:base=2;reg=(w>>2)&31;off=(((w>>7)&3)<<6)|(((w>>9)&15)<<2)
   out['memory']=dict(use='read'if mn=='lw'else'write',base=REG[base],offset=off,bytes=4,signed=None,reg=REG[reg])
   match=re.fullmatch(r'(\w+) (\w+), (-?\d+)\((\w+)\)',r['opcode']);assert match
   assert(match[2],int(match[3]),match[4])==(out['memory']['reg'],off,out['memory']['base'])
 return out

def analyze():
 pin(__file__);pin(sys.executable)
 scope=pin(R/'SCOPE.md')
 q=read(R/'callback-proven-closure-code.json','9b87024c91e94091749cff840182a0baffb8e40ee3dd7b56c813afec8ee28bbb')
 seeds=read(R/'direct-accessor-seeds.json','adc14e3cf83c83a6ec5630d7593d2f5f192bb1531a51a7acf1c88cda41a90c5a')
 initial=read(R/'callback-cluster-code.json','6994909a83b1c03034310b2fbd1833695f3d7ca65cb189b44b6a515f6ad67a44')
 partial32=read(R/'callback-direct-closure-code.json','5c16d4c026f9464d917278f6fbf767911f7ef961b9f3b70200a7c4ca3f4acd4d')
 partial48=read(R/'callback-complete-closure-code.json','c067adfabed87e3b6da4c8a59a81382313e539f9c9d1db23d07f557a9193845f')
 assert q['passed']and not q['pending_entries']and not q['stop_conditions']
 assert not partial32['passed']and len(partial32['callbacks'])==32 and len(partial32['pending_entries'])==4
 assert not partial48['passed']and len(partial48['callbacks'])==48 and len(partial48['pending_entries'])==18
 bodies={x['start']:x for x in q['callbacks']};assert len(bodies)==66
 assert sum(x['bytes']for x in bodies.values())==q['total_code_bytes']==3400
 assert sum(len(x['rows'])for x in bodies.values())==q['total_instructions']==1124
 for prior in(initial,partial32,partial48):
  for x in prior['callbacks']:
   t=bodies[x['start']]
   for k in('end_exclusive','bytes','instructions','rows','edges','external','raw_scope_sha256'):assert x[k]==t[k],(x['start'],k,'partial drift')
 assert q['initial_capture_sha256']==sha(R/'callback-cluster-code.json')and q['prior_partial_closure_sha256']==sha(R/'callback-complete-closure-code.json')
 assert q['prior_partial_bodies_reused']==48 and q['scope_sha256']==sha(scope)
 # Old ELF metadata corroborates seed direct references without selecting data.
 priorseal=read(P/'independent-implementation-review/final-audit.json','86a84d679e73ea7b93cb9875f499c2292ba46d9c2412a741ccd3532a6cf6f669')
 for m in priorseal['members']:pin(m['path'],m['sha256'])
 readerpath=P.parent/'seventy-second-round/independent-implementation-review/auditor.py'
 readerseal=read(readerpath.parent/'final-audit.json','9a2c170ad63a7fa7e842017aa0316ef41aaf14913c5cb1566fbd9b022485932d')
 pin(readerpath,next(x['sha256']for x in readerseal['members']if x['file']=='auditor.py'))
 h=runpy.run_path(str(readerpath));receipt=read(P/'platform-c.json')
 e=h['ELF'](pin(receipt['object'],receipt['object_sha256']))
 layout=read(P/'model-root/experiments/tsl9-contract-model/layout/known-runtime-layout.json')
 mapped=h['mapping'](e,layout);rels=h['relocations'](e,mapped)
 assert seeds['passed']and seeds['baseline_platform_sha256']==q['baseline_platform_sha256']==receipt['object_sha256']
 seed_refs=[]
 for seed in seeds['selected']:
  assert seed['entry']in bodies
  for x in seed['actual_direct_sites']:
   expected=(x['pc'],x['type'],('U',x['symbol'],x['addend']));assert rels.count(expected)==1
   assert x['type']in(17,45)and x['addend']==0
   seed_refs.append(dict(entry=seed['entry'],**x))
 assert len(seeds['selected'])==27 and len(seed_refs)==45
 known=collections.defaultdict(list)
 for n,f in e.functions.items():
  va=h['origin'](e,mapped,f['index'],f['value']);known[va].append(dict(name=n,binding=f['binding'],visibility=f['visibility'],bytes=f['size']))
 rows={};decoded={};body_results=[];edges=[];external=[];pairs=[];gp=[];masks=[];indirect=[]
 previous=0
 for start,c in sorted(bodies.items()):
  assert start>=previous and c['end_exclusive']<=c['cap'];previous=c['end_exclusive']
  raw=bytes.fromhex(''.join(r['bytes']for r in c['rows']));assert len(raw)==c['bytes']==c['end_exclusive']-start
  assert hashlib.sha256(raw).hexdigest()==c['raw_scope_sha256']and len(c['rows'])==c['instructions']
  local={x['addr']:x for x in c['rows']};localedges=[];outgoing=[];cursor=start
  for i,r in enumerate(c['rows']):
   assert r['addr']==cursor;cursor+=r['size'];rows[r['addr']]=r;d=decode(r);decoded[r['addr']]=d
   if d['kind']in('call','jmp','branch'):
    t=d['target']
    if d['kind']=='call' or t not in local:
     outgoing.append(dict(pc=r['addr'],target=t,kind='call'if d['kind']=='call'else'jmp'if d['kind']=='jmp'else'branch',bytes=r['size']))
    else:localedges.append([r['addr'],t])
   if d['fallthrough']:
    assert cursor in local,(start,r,'falls outside admitted function');localedges.append([r['addr'],cursor])
   if 'memory'in d and d['memory']['base']=='gp':gp.append(dict(pc=r['addr'],opcode=r['opcode'],**d['memory']))
   if 'gp_address'in d:gp.append(dict(pc=r['addr'],opcode=r['opcode'],use='address-only',bytes=0,**d['gp_address']))
   if 'mask'in d:masks.append(dict(pc=r['addr'],**d['mask']))
   if d['kind']=='indirect-call':
    indirect.append(dict(pc=r['addr'],**d));outgoing.append(dict(pc=r['addr'],kind='ucall',opcode=r['opcode'],bytes=r['size']))
   if r['opcode'].startswith('auipc'):
    assert i+1<len(c['rows']);lo=c['rows'][i+1];hiw=bword(r);low=bword(lo)
    assert r['size']==lo['size']==4 and r['addr']+4==lo['addr']and((hiw>>7)&31)==((low>>15)&31)
    op=low&127
    assert op in(0x03,0x13,0x23)
    if op==0x23:imm=((low>>25)<<5)|((low>>7)&31);typ=25
    else:imm=low>>20;typ=24
    target=(r['addr']+(hiw&0xfffff000)+sx(imm,12))&0xffffffff
    pairs.append(dict(hi=r['addr'],lo=lo['addr'],lo_type=typ,target=target,hi_register=REG[(hiw>>7)&31],
     low_opcode=lo['opcode'],expected_relocations=[23,typ],own_HI_anchor_required=True,
     data_contents_read=False,allocation_or_extent_proved=False,
     target_class='numeric-RAM'if 0x20000000<=target<0x30000000 else'admitted-code-address'if target in bodies else'retained-code-address'if target in known else'opaque-address'))
  assert cursor==c['end_exclusive']
  assert sorted(localedges)==sorted(c['edges']),(hex(start),'CFG edge mismatch')
  assert sorted(outgoing,key=repr)==sorted(c['external'],key=repr),(hex(start),'external edge mismatch')
  reachable={start};queue=[start]
  while queue:
   a=queue.pop()
   for x,y in localedges:
    if x==a and y not in reachable:reachable.add(y);queue.append(y)
  assert reachable==set(local),(hex(start),'unreachable contiguous bytes')
  f=c['fresh_decoder'];assert f['exit_code']==0 and f['rows']==len(local)and f['canonical_bytes_opcodes_all_equal']
  edges.extend(localedges);external.extend(x for x in outgoing if 'target'in x)
  body_results.append(dict(start=start,end_exclusive=cursor,bytes=len(raw),instructions=len(local),raw_sha256=c['raw_scope_sha256'],
   CFG_nodes=len(local),CFG_edges=len(localedges),all_nodes_reachable_under_returning_call_abstraction=True,
   external_edges=outgoing,fresh_decode_retained_not_rerun=True))
 assert len(external)==len(q['direct_targets'])
 for x in q['direct_targets']:
  match=[r for r in external if r['pc']==x['site']and r['target']==x['target']and r['kind']==x['kind']];assert len(match)==1
  actual=known.get(x['target'],[])
  assert sorted(actual,key=repr)==sorted(x['known_definitions'],key=repr)
  covering=[a for a,c in bodies.items()if a<=x['target']<c['end_exclusive']]
  assert x['covered_by_admitted']==(covering[0]if covering else None)
  assert actual or covering,(x,'unclosed direct edge')
 # Selected semantics are checked as exact ordered instruction observations.
 def expect(pc,text):assert rows[pc]['opcode']==text,(hex(pc),rows[pc]['opcode'],text)
 checks={0x9e8e:'sb zero, 183(gp)',0x9e92:'ret',0xf714:'lhu a5, 2(a0)',0xf718:'addi sp, sp, -32',
  0xf738:'jal ra, 0x13b5c',0xf73c:'jal ra, 0x13a62',0xf740:'lbu a5, 277(gp)',0xf744:'lbu a4, 276(gp)',
  0xf7b2:'sw a5, 12(sp)',0xf7b4:'lbu a5, 280(gp)',0xf7be:'addi a2, sp, 16',0xf7c0:'add a5, a5, a2',0xf7c2:'lbu a5, -4(a5)',
  0xf7e8:'jal ra, 0xebbc',0xf7ec:'add a5, s0, s1',0xf7f0:'sb a0, 3(a5)',
  0xf33a:'sb a2, 0(a1)',0xf33e:'mv s0, a2',0xf342:'beqz a2, 0xf364',0xf34c:'jalr a5',
  0xf356:'lw s0, 24(sp)',0xf35c:'li a0, 0',0xf360:'j 0x13b5c',
  0xebce:'addi a3, a3, -1',0xebd2:'blt a4, a3, 0xebda',0xebe4:'andi a4, a4, 255',0xebea:'andi a5, a5, 255',
  0x135d4:'auipc a5, 0x1fff9',0x135dc:'bnez a5, 0x1395e',0x135e0:'addi sp, sp, -80',
  0x135e8:'lw a5, 72(s0)',0x135ec:'li a2, 33',0x135f8:'addi a0, sp, 12',0x135fa:'jalr a5',
  0x13724:'lw s2, 76(s0)',0x13736:'li a2, 4',0x13738:'addi a0, sp, 20',0x1373a:'jalr s2',
  0x137ee:'lw s0, 76(s0)',0x137f6:'li a2, 5',0x137f8:'addi a0, sp, 30',0x137fc:'jalr s0',
  0x13936:'lhu a0, 2(a5)',0x1393a:'li a3, 33',0x1393e:'addi a2, sp, 12',0x13940:'li a1, 176',0x13944:'jal ra, 0x8cfa',
  0x13948:'bne s0, s2, 0x1395a',0x1395a:'li s0, 1',0x1395c:'j 0x13916',0x1395e:'ret',
  0x13ab2:'jal ra, 0x81b0',0x13aba:'lw a5, 0(a5)',0x13ac0:'sub a5, a0, a5',0x13ac4:'bleu a5, a4, 0x13ad6',
  0x13aca:'sw a0, 340(gp)',0x13ad2:'j 0x135d4',0x13ada:'li a2, 35',0x13aea:'j 0x9102',0x13aee:'ret'}
 for pc,text in checks.items():expect(pc,text)
 # Original root's scheduled-reference witness is retained R73 code, not execution.
 caller=read(P/'callback-direct-closure-code.json');ac=next(x for x in caller['callbacks']if x['start']==0xa212)
 arows={x['addr']:x for x in ac['rows']}
 for pc,text in {0xa25a:'mul a2, s0, a2',0xa272:'sb a5, 183(gp)',0xa276:'li a3, 0',0xa278:'li a1, 0',0xa27a:'auipc a0, 0x0',0xa27e:'addi a0, a0, -1004',0xa284:'j 0x9102'}.items():assert arows[pc]['opcode']==text
 calltypes=collections.Counter((decoded[x['pc']].get('relocation'),decoded[x['pc']].get('rd'))for x in external)
 stats=dict(bodies=66,bytes=3400,instructions=1124,CFG_edges=len(edges),direct_edges=len(external),
  direct_edge_forms=[dict(relocation_type=k[0],rd=k[1],count=v)for k,v in sorted(calltypes.items())],
  pairs=len(pairs),I_pairs=sum(x['lo_type']==24 for x in pairs),S_pairs=sum(x['lo_type']==25 for x in pairs),
  indirect_calls=len(indirect),mask_operations=len(masks),GP_observations=len(gp),seed_entries=27,seed_incoming_sites=45)
 assert len(pairs)==101 and len(indirect)==4
 assert all(sha(p)==h for p,h in GUARDS.items())
 out=dict(schema='R74-independent-capture-code-contract',passed=True,sealed=False,findings=[],target_ready=False,
  scope='Capture-only CFG/immediate/edge/operand audit; old ELF metadata corroboration; no new original reads',
  source_guards=GUARDS,stats=stats,bodies=body_results,pairs=pairs,indirect=indirect,GP=gp,masks=masks,
  semantic_order_checks=[dict(pc=k,opcode=v)for k,v in sorted(checks.items())],
  seed_incoming=seed_refs,partial_preservation=dict(initial_bodies=1,partial32_bodies=32,partial32_passed=False,partial32_pending=4,
   partial48_bodies=48,partial48_passed=False,partial48_pending=18,rows_bytes_CFG_hashes_equal_to_final=True,old_producers_rerun=False),
  provider_unknowns=['ROM40048 and ROM4004C ABI/count units/effects/return/ownership unproved; raw operands only',
   'F34C indirect callback supplied by register a5; reference/dataflow does not prove callability or ABI',
   'F77E pair references opaque address; no lookup contents/length/allocation are admitted or selected',
   'RAM pointers, GP-provider values, buffer extents, physical timing, stack budget/interrupt and termination remain unproved',
   'All direct targets are already retained definitions or admitted code; this does not close indirect/data/physical providers'],
  safety=dict(original_BIN_canonical_data_ROM_or_payload_read=False,compiler_or_linker_invoked=False,target_executed=False,
   emulation=False,network=False,hardware=False,product_parentstage_or_oldseal_modified=False))
 p=OWN/'evidence.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(p),bytes=p.stat().st_size,sha256=sha(p),stats=stats),separators=(',',':')))

def seal():
 names=['analyze.py','evidence.json','README.md'];assert set(x.name for x in OWN.iterdir())==set(names)
 r=json.loads((OWN/'evidence.json').read_text());assert r['passed']and not r['target_ready']and not r['findings']
 for p,h in r['source_guards'].items():assert sha(p)==h,(p,'guard drift')
 out=dict(schema='R74-independent-code-final-audit',passed=True,sealed=True,findings=[],target_ready=False,
  scope=r['scope'],stats=r['stats'],source_guards=r['source_guards'],partial_preservation=r['partial_preservation'],
  limitations=r['provider_unknowns'],safety=r['safety'],members=[dict(file=n,path=str(OWN/n),bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names],
  non_build_files=4,seal_policy='Immediate readback, then stop directory writes; no delivery/physical success claim')
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(p.read_text())==out and all(sha(x['path'])==x['sha256']for x in out['members'])
 print(json.dumps(dict(sealed=True,target_ready=False,path=str(p),bytes=p.stat().st_size,sha256=sha(p),files=4)))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--seal',action='store_true');args=ap.parse_args();seal()if args.seal else analyze()
