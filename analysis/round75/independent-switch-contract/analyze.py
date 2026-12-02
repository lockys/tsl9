"""R75 independent switch closure: retained code/table captures, no target run.
Only three explicitly admitted canonical code windows are selected; original
BIN/ROM/identity/opaque payloads are never opened.
"""
import argparse,collections,hashlib,json,pathlib,re,struct,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;W=R.parents[2];GUARDS={}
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
def word(r):return int.from_bytes(bytes.fromhex(r['bytes']),'little')
def numeric_target(r):return int(r['opcode'].rsplit(' ',1)[-1],0)
def control(r):
 w=word(r);n=r['size'];pc=r['addr'];assert n in(2,4)and n==len(bytes.fromhex(r['bytes']))and bool(w&3==3)==(n==4)
 d=dict(kind='ordinary',fallthrough=True)
 if n==4:
  op=w&127;rd=(w>>7)&31;rs1=(w>>15)&31
  if op==0x6f:
   imm=((w>>31)<<20)|(((w>>12)&255)<<12)|(((w>>20)&1)<<11)|(((w>>21)&1023)<<1)
   d=dict(kind='call'if rd else'jmp',fallthrough=rd!=0,rd=rd,target=(pc+sx(imm,21))&0xffffffff)
   assert rd in(0,1)and d['target']==numeric_target(r)
  elif op==0x63:
   imm=((w>>31)<<12)|(((w>>7)&1)<<11)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1)
   d=dict(kind='cjmp',fallthrough=True,target=(pc+sx(imm,13))&0xffffffff,funct3=(w>>12)&7,rs1=REG[rs1],rs2=REG[(w>>20)&31])
   assert d['target']==numeric_target(r)
  elif op==0x67:
   imm=sx(w>>20,12);ret=rd==0 and rs1==1 and imm==0
   d=dict(kind='ret'if ret else'ucall'if rd else'rjmp',fallthrough=rd!=0,rd=rd,base=REG[rs1],offset=imm)
  elif op==0x73 and w==0x30200073:d=dict(kind='ret',fallthrough=False)
 else:
  q=w&3;f=w>>13
  if q==1 and f in(1,5):
   imm=(((w>>12)&1)<<11)|(((w>>11)&1)<<4)|(((w>>9)&3)<<8)|(((w>>8)&1)<<10)|(((w>>7)&1)<<6)|(((w>>6)&1)<<7)|(((w>>3)&7)<<1)|(((w>>2)&1)<<5)
   d=dict(kind='call'if f==1 else'jmp',fallthrough=f==1,rd=1 if f==1 else 0,target=(pc+sx(imm,12))&0xffffffff);assert d['target']==numeric_target(r)
  elif q==1 and f in(6,7):
   imm=(((w>>12)&1)<<8)|(((w>>5)&3)<<6)|(((w>>2)&1)<<5)|(((w>>10)&3)<<3)|(((w>>3)&3)<<1)
   d=dict(kind='cjmp',fallthrough=True,target=(pc+sx(imm,9))&0xffffffff,funct3=0 if f==6 else 1,rs1=REG[8+((w>>7)&7)],rs2='zero');assert d['target']==numeric_target(r)
  elif q==2 and f==4 and(w>>2)&31==0:
   rs1=(w>>7)&31;rd=1 if(w>>12)&1 else 0;assert rs1
   d=dict(kind='ret'if rd==0 and rs1==1 else'ucall'if rd else'rjmp',fallthrough=rd!=0,rd=rd,base=REG[rs1],offset=0)
 if r['type']in('call','jmp','cjmp','ucall','rjmp','ret'):assert d['kind']==r['type'],(r,d)
 return d
def immediate_li(r):
 w=word(r)
 if r['size']==2:
  assert w&3==1 and w>>13==2;rd=(w>>7)&31;imm=sx((((w>>12)&1)<<5)|((w>>2)&31),6)
 else:
  assert w&127==0x13 and(w>>12)&7==0 and(w>>15)&31==0;rd=(w>>7)&31;imm=sx(w>>20,12)
 assert r['opcode']==f'li {REG[rd]}, {imm}';return REG[rd],imm
def dominators(start,nodes,edges):
 pred={n:set()for n in nodes}
 for a,b in edges:pred[b].add(a)
 ds={n:({n}if n==start else set(nodes))for n in nodes};changed=True
 while changed:
  changed=False
  for n in sorted(nodes):
   if n==start:continue
   v={n}|(set.intersection(*(ds[p]for p in pred[n]))if pred[n]else set())
   if v!=ds[n]:ds[n]=v;changed=True
 return ds
def audit():
 pin(__file__);pin(sys.executable);scope=pin(R/'SCOPE.md','6a5f6de5d420ff3a1330d8fc002b1358df47da5008227b700b603706c8596ceb')
 initial=read(R/'code-closure-capture.json','6a1b9cada35d35351766e055af865f84e5db8f89de88098d627d127e964378de')
 prior=read(R/'code-complete-capture.json','64d37babd23c6d4972f29fa2f505e3e2ff5aec9da97b0adbfa1eac587b88b3e7')
 final=read(R/'code-final-capture.json','e610a3e4159c19c0f098e76aa10da3e00c0a92363f5a388d433bf335de27d472')
 seeds=read(R/'code-seeds.json','c2ce6bd7785e6eba99fba0b13db043b6445c73e128e4020d9a22b6fc2621dc1c')
 six=read(R/'validated-jump-tables.json','115f444236a62e01dd4bfa7ef4f3c9765b4f6da1f2deca068a01f59891183b61')
 nine=read(R/'validated-all-jump-tables.json','355776af5964d85995fb0569195cf5f1962c3f540fbe0499b03071d5ea94cea5')
 ten=read(R/'validated-final-jump-tables.json','e815ec24af772f816da15cb20926e0beb8f8b1ffc18049f98df99bbf73f59493')
 scopes=[read(R/n)for n in('jump-table-scope.json','additional-jump-table-scope.json','final-jump-table-scope.json')]
 assert [len(x['tables'])for x in scopes]==[6,3,1]and ten['passed']and final['passed']and final['proven_candidates_valid']
 assert final['scope_sha256']==ten['scope_sha256']==sha(scope)and final['switch_scope_sha256']==sha(R/'validated-final-jump-tables.json')
 assert final['prior_partial_capture_sha256']==sha(R/'code-complete-capture.json')and final['reused_code_bodies']==183
 assert not final['quarantined']and not final['pending_entries']and not final['stop_conditions']
 assert not prior['passed']and len(prior['callbacks'])==183 and len(prior['quarantined'])==1
 assert not initial['passed']and len(initial['callbacks'])==173
 tables={t['jump_pc']:t for t in ten['tables']};assert len(tables)==10 and sum(t['bytes']for t in tables.values())==1036 and sum(t['entries']for t in tables.values())==259
 for old in(six,nine):
  for t in old['tables']:assert t==tables[t['jump_pc']],'prior table dictionary changed'
 for s in scopes:
  for t in s['tables']:assert all(t[k]==tables[t['jump_pc']][k]for k in t),'proposal changed before validation'
 scopebytes=scope.read_bytes()
 for old,n in((six,4073),(nine,5252)):
  assert hashlib.sha256(scopebytes[:n]).hexdigest()==old['scope_sha256']
 assert nine['prior_table_capture_sha256']==sha(R/'validated-jump-tables.json')and ten['prior_table_capture_sha256']==sha(R/'validated-all-jump-tables.json')
 caps={c['start']:c for c in final['callbacks']};assert len(caps)==199
 assert sum(c['bytes']for c in caps.values())==final['total_code_bytes']==24500
 assert sum(c['instructions']for c in caps.values())==final['total_instructions']==8011
 for c in prior['callbacks']:assert c==caps[c['start']],(hex(c['start']),'old183 body changed')
 for c in initial['callbacks']:assert c==caps[c['start']],(hex(c['start']),'old173 body changed')
 # The explicitly admitted canonical selection is limited to these three windows.
 cp=pin(W/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json','82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8')
 spans=[(0xe0ea,0xe10a),(0xe692,0xe6b2),(0xe7d6,0xe800)]
 canonical=[{k:r[k]for k in('addr','size','opcode','bytes','type')}for r in json.loads(cp.read_text())if any(a<=r['addr']<b for a,b in spans)]
 assert len(canonical)==37
 allrows={r['addr']:r for c in caps.values()for r in c['rows']}
 for r in canonical:assert all(r[k]==allrows[r['addr']][k]for k in r),'selected canonical differs'
 body_results=[];external=[];raw_external_conditional=[];graphs={};decoded={}
 for start,c in sorted(caps.items()):
  local={r['addr']:r for r in c['rows']};cursor=start;raw=bytes.fromhex(''.join(r['bytes']for r in c['rows']))
  assert len(raw)==c['bytes']==c['end_exclusive']-start and hashlib.sha256(raw).hexdigest()==c['raw_scope_sha256']
  es=[];out=[]
  for r in c['rows']:
   assert r['addr']==cursor;cursor+=r['size'];d=control(r);decoded[r['addr']]=d
   if d['kind']in('call','jmp','cjmp'):
    target=d['target']
    if d['kind']=='call'or target not in local:
     x=dict(pc=r['addr'],target=target,kind=d['kind'],bytes=r['size']);out.append(x)
     if d['kind']=='cjmp':raw_external_conditional.append(x)
    else:es.append([r['addr'],target])
   elif d['kind']=='rjmp':
    if r['addr']in tables:
     t=tables[r['addr']];assert t['root']==start
     for case in t['case_targets']:assert case['target']in local;es.append([r['addr'],case['target']])
    else:out.append(dict(pc=r['addr'],kind='rjmp',opcode=r['opcode'],bytes=r['size']))
   elif d['kind']=='ucall':out.append(dict(pc=r['addr'],kind='ucall',opcode=r['opcode'],bytes=r['size']))
   if d['fallthrough']:assert cursor in local;es.append([r['addr'],cursor])
  assert cursor==c['end_exclusive']and len(local)==c['instructions']
  assert collections.Counter(map(tuple,es))==collections.Counter(map(tuple,c['edges'])),(hex(start),'CFG edges')
  assert sorted(out,key=repr)==sorted(c['external'],key=repr),(hex(start),'external edges')
  reached={start};queue=[start];succ=collections.defaultdict(set)
  for a,b in es:succ[a].add(b)
  while queue:
   for b in succ[queue.pop()]:
    if b not in reached:reached.add(b);queue.append(b)
  assert reached==set(local),(hex(start),'not contiguous complete reachable CFG')
  f=c['fresh_decoder'];assert f['exit_code']==0 and f['rows']==len(local)and f['canonical_bytes_opcodes_all_equal']
  external.extend(out);graphs[start]=(local,es)
  body_results.append(dict(start=start,end_exclusive=cursor,bytes=len(raw),instructions=len(local),raw_sha256=c['raw_scope_sha256'],
   CFG_nodes=len(local),edges_with_ordinal_multiplicity=len(es),unique_CFG_edges=len(set(map(tuple,es))),all_nodes_reached=True))
 assert not raw_external_conditional
 direct=[x for x in external if'target'in x];assert len(direct)==573
 assert collections.Counter(x['kind']for x in direct)=={'call':438,'jmp':135}
 assert len(final['direct_targets'])==573
 for t in final['direct_targets']:
  assert sum(x['pc']==t['site']and x['target']==t['target']and x['kind']==t['kind']for x in direct)==1
  if t['covered_by_admitted']is not None:
   c=caps[t['covered_by_admitted']];assert c['start']<=t['target']<c['end_exclusive']and t['target']in allrows
  else:assert t['known_definitions']
 proof=[];previous_end=0
 for t in sorted(tables.values(),key=lambda t:t['table_base']):
  assert t['table_base']>=previous_end;previous_end=t['end_exclusive']
  assert t['entries']==t['maximum_index']+1 and t['bytes']==t['entries']*4 and t['end_exclusive']==t['table_base']+t['bytes']
  assert t['encoding']=='little-endian32-relative-to-table-base'and len(t['case_targets'])==t['entries']
  words=[];duplicates=collections.defaultdict(list)
  root=caps[t['root']];local,es=graphs[t['root']]
  for i,x in enumerate(t['case_targets']):
   assert x['ordinal']==i and 0<=x['original_unsigned_word']<=0xffffffff
   target=(t['table_base']+sx(x['original_unsigned_word'],32))&0xffffffff
   assert target==x['target']==t['root']+x['case_offset']and target in local
   words.append(x['original_unsigned_word']);duplicates[target].append(i)
  serialized=struct.pack('<'+'I'*len(words),*words);assert hashlib.sha256(serialized).hexdigest()==t['raw_sha256']
  hi,lo=local[t['HI_pc']],local[t['LO_pc']];hw,lw=word(hi),word(lo)
  assert hi['size']==lo['size']==4 and hw&127==0x17 and lw&127==0x13 and(lw>>12)&7==0
  basereg=REG[(hw>>7)&31];assert((lw>>7)&31)==((lw>>15)&31)==((hw>>7)&31)
  assert(t['HI_pc']+(hw&0xfffff000)+sx(lw>>20,12))&0xffffffff==t['table_base']
  bound,value=immediate_li(local[t['bound_LI_pc']]);assert(bound,value)==(t['bound_register'],t['maximum_index'])
  gate=decoded[t['unsigned_guard_pc']];assert gate['kind']=='cjmp'and gate['funct3']==6 and(gate['rs1'],gate['rs2'])==(t['bound_register'],t['index_register'])
  # Preserve interleaved stack/argument instructions, notably E0CE/17E5A.
  # Check the ordered dataflow and prove no intervening clobber of live regs.
  order=sorted(local);chain=[local[p]for p in order if t['LO_pc']<p<=t['jump_pc']]
  def find(after,predicate):
   found=[(i,r,z)for i,r in enumerate(chain)if i>after and(z:=predicate(r['opcode']))]
   assert found,(hex(t['jump_pc']),'missing switch dataflow step');return found[0]
  si,sr,sm=find(-1,lambda a:re.fullmatch(r'slli (\w+), '+t['index_register']+r', 0x2',a))
  ai,ar,am=find(si,lambda a:(z if(z:=re.fullmatch(r'add (\w+), (\w+), (\w+)',a))and set(z.groups()[1:])=={sm[1],basereg}else None))
  li,lr,lm=find(ai,lambda a:re.fullmatch(r'lw (\w+), 0\('+am[1]+r'\)',a))
  pi,pr,plus=find(li,lambda a:(z if(z:=re.fullmatch(r'add (\w+), (\w+), (\w+)',a))and set(z.groups()[1:])=={lm[1],basereg}else None))
  assert chain[-1]['opcode']=='jr '+plus[1]and decoded[t['jump_pc']]['kind']=='rjmp'
  def no_clobber(begin,end,protected):
   for rr in chain[begin:end]:
    assert decoded[rr['addr']]['kind']=='ordinary','control change inside switch chain'
    op=rr['opcode'].split()[0]
    if op not in('sb','sh','sw'):
     dest=rr['opcode'].split()[1].rstrip(',');assert dest not in protected,(rr,protected)
  no_clobber(0,si,{t['index_register'],basereg})
  no_clobber(si+1,ai,{sm[1],basereg});no_clobber(ai+1,li,{am[1],basereg})
  no_clobber(li+1,pi,{lm[1],basereg});no_clobber(pi+1,len(chain)-1,{plus[1]})
  ds=dominators(t['root'],set(local),es)
  assert t['unsigned_guard_pc']in ds[t['jump_pc']]and t['bound_LI_pc']in ds[t['unsigned_guard_pc']]
  proof.append(dict(root=t['root'],jump_pc=t['jump_pc'],table_base=t['table_base'],end_exclusive=t['end_exclusive'],
   entries=t['entries'],bytes=t['bytes'],maximum_index=t['maximum_index'],unsigned_default=gate['target'],
   guard_dominates_JR=True,LI_dominates_guard=True,guard=local[t['unsigned_guard_pc']],bound_LI=local[t['bound_LI_pc']],
   HI=hi,LO=lo,load_add_JR_chain=chain,interleaved_live_registers_preserved=True,raw_sha256=t['raw_sha256'],
   ordinal_targets=t['case_targets'],duplicate_ordinal_groups=[dict(target=k,ordinals=v)for k,v in duplicates.items()if len(v)>1],
   expected_future_table_relocations=dict(ADD32_type35=t['entries'],SUB32_type39=t['entries'],literal_absolute_offsets_safe=False)))
 assert all(s['entry']in caps for s in seeds['selected'])and len(seeds['selected'])==106
 refs=final['reference_entry_names'];assert len(refs)==5
 assert all(int(a)in caps and caps[int(a)]['bytes']>0 for a in refs)
 unknown=collections.Counter(x['kind']for x in external if'target'not in x)
 assert unknown=={'ucall':8,'rjmp':4}
 assert all(sha(p)==h for p,h in GUARDS.items())
 stats=dict(bodies=199,bytes=24500,instructions=8011,prior183_exact_JSON_equal=True,prior173_exact_JSON_equal=True,
  tables=10,table_entries=259,table_bytes=1036,prior9_tables_exact_JSON_equal=True,prior6_tables_exact_JSON_equal=True,
  table_ordinal_duplicates=sum(t['entries']-len(set(x['target']for x in t['case_targets']))for t in tables.values()),
  direct_edges=573,calls=438,tails=135,external_conditional_edges=0,unknown_indirect_calls=8,unknown_indirect_tails=4,
  exact_seed_entries=106,exact_reference_entries=5,quarantined=0,pending=0,stop=0,full_application_or_hardware_closed=False)
 out=dict(schema='R75-independent-switch-final-code-contract',passed=True,findings=[],target_ready=False,
  scope='Ten explicitly admitted relative-switch tables and retained final code captures only; no raw BIN/provider/other data read',
  source_guards=GUARDS,stats=stats,tables=proof,bodies=body_results,external_conditional_edges=raw_external_conditional,
  canonical_selected_windows=spans,canonical_selected_rows=canonical,code_reference_exact_entries=refs,
  checker_correction='An initial last-five-contiguous-instructions assumption failed at E0CE; corrected to ordered index/address/LW/add/JR dataflow with all interleaved instructions and no-live-register-clobber checks. No parent input changed.',
  limits=['Successful bounded code closure is not complete firmware, final linking, ROM/provider callability or hardware/OTA evidence',
   'Table source words are retained validated captures; this audit reconstructs/checks encoding/hash/targets without reopening original BIN',
   'Canonical selection restricted to the three admitted E0AA code windows; no other canonical rows were analyzed',
   'Raw CFG uses returning-call abstraction and all ordinal edges; semantic feasibility/termination and actual provider values remain unknown',
   'Eight indirect calls/four indirect tails remain opaque; computed table JR resolution does not close them'],
  safety=dict(original_BIN_ROM_identity_or_other_opaque_payload_read=False,compiled=False,target_executed=False,
   emulation=False,network=False,hardware=False,product_stage_oldseal_or_helpers_modified=False))
 p=OWN/'evidence.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(p),bytes=p.stat().st_size,sha256=sha(p),stats=stats)))
def seal():
 names=['analyze.py','evidence.json','README.md'];assert set(x.name for x in OWN.iterdir())==set(names)
 r=json.loads((OWN/'evidence.json').read_text());assert r['passed']and not r['findings']and not r['target_ready']
 for p,h in r['source_guards'].items():assert sha(p)==h,(p,'drift')
 out=dict(schema='R75-independent-switch-final-audit',passed=True,sealed=True,findings=[],target_ready=False,scope=r['scope'],stats=r['stats'],
  members=[dict(file=n,path=str(OWN/n),bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names],
  audit_self_hash_excluded=True,source_guards=r['source_guards'],limitations=r['limits'],safety=r['safety'],non_build_files=4,
  seal_policy='Immediate readback; final-audit self hash is reported outside the file; stop writes')
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(p.read_text())==out and all(sha(x['path'])==x['sha256']for x in out['members'])
 print(json.dumps(dict(sealed=True,target_ready=False,path=str(p),bytes=p.stat().st_size,sha256=sha(p),files=4,members=out['members'])))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--seal',action='store_true');a=ap.parse_args();seal()if a.seal else audit()
