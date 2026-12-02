"""R79 source/ELF static constant-flow review. No target emulator/producer.

One-register finite-set dataflow joins all branches and abstracts calls as
unknown; it is a compiler-style metadata analysis, not an RV32 interpreter.
"""
import collections,hashlib,json,pathlib,re,runpy,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;P=R.parent/'seventy-eighth-round';W=R.parents[2]
M=P/'model-root/experiments/tsl9-contract-model';EX=P/'model-root/experiments/tsl9-lookup-domain-closure';GUARDS={}
ROW=0x2000BF35
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,h=None,prefix=None):
 p=pathlib.Path(p).resolve();b=p.read_bytes();b=b if prefix is None else b[:prefix];s=sha(b)
 if h is not None:assert s==h,(str(p),s,h)
 GUARDS[str(p)]=dict(bytes=len(b),sha256=s,mode='whole-file'if prefix is None else'exact-append-only-prefix');return b
def read(p,h=None):return json.loads(pin(p,h).decode('utf-8-sig'))
def target(s):
 m=re.search(r'(?:_|0x)([0-9a-f]+)$',s.strip());return int(m[1],16)if m else None
def graph(rows,start,end,capture=None):
 pcs=sorted(p for p in rows if start<=p<end);assert pcs and pcs[0]==start
 nxt={p:(pcs[i+1]if i+1<len(pcs)else end)for i,p in enumerate(pcs)}
 assert all(nxt[p]-p in(2,4)for p in pcs)
 if capture is not None:
  assert set(pcs)=={x['addr']for x in capture['rows']}
  edges=capture['edges'];assert all(a in pcs and b in pcs for a,b in edges)
 else:
  edges=[]
  for p in pcs:
   op=rows[p]['opcode'];mn=op.split()[0];dest=target(op.split(',')[-1])
   if mn.startswith('b'):
    assert dest in pcs;edges.append((p,dest))
    if nxt[p]<end:edges.append((p,nxt[p]))
   elif mn=='j'or(mn=='jal'and op.startswith('jal zero,')):
    if dest in pcs:edges.append((p,dest))
   elif mn in('ret','mret','jr'):pass
   elif nxt[p]<end:edges.append((p,nxt[p]))
  assert not any(rows[p]['opcode'].startswith('jr ')for p in pcs),'need retained switch CFG for computed JR'
 return pcs,edges
def constants(rows,start,end,reg,site,capture=None):
 pcs,edges=graph(rows,start,end,capture);succ=collections.defaultdict(set)
 for a,b in edges:succ[a].add(b)
 # (unknown flag, finite constants); no concrete machine state or path replay.
 state={start:(True,frozenset())};pending=[start]
 while pending:
  pc=pending.pop();unknown,values=state[pc];s=rows[pc]['opcode'];mn=s.split()[0]
  args=s[len(mn):].strip().split(',');args=[a.strip()for a in args]
  if mn in('jal','jalr')and not s.startswith('jal zero,'):unknown,values=True,frozenset()
  elif args and args[0]==reg and not mn.startswith('b'):
   if mn=='li':unknown,values=False,frozenset({int(args[1],0)&0xFFFFFFFF})
   elif mn=='lui':unknown,values=False,frozenset({(int(args[1],0)<<12)&0xFFFFFFFF})
   elif mn=='addi'and args[1]==reg:
    try:delta=int(args[2],0)
    except ValueError:unknown,values=True,frozenset()
    else:values=frozenset((x+delta)&0xFFFFFFFF for x in values)
   elif mn not in('sb','sh','sw'):unknown,values=True,frozenset()
  for b in succ[pc]:
   old=state.get(b,(False,frozenset()));v=(old[0]or unknown,old[1]|values)
   if v!=old:
    state[b]=v;pending.append(b)
 assert site in state
 return dict(unknown=state[site][0],values=sorted(state[site][1]),entry=start,end_exclusive=end,
    register=reg,at_pc=site,CFG_nodes=len(pcs),CFG_edges=len(edges),returning_call_abstraction=True,
    internal_arbitrary_entry_proved=False,retained_computed_switch_CFG=capture is not None)
def audit():
 GUARDS.clear();pin(__file__);pin(sys.executable)
 pin(R/'SCOPE.md','f7d0802c8c18720944d50d008a86264a86c41ccd7cc93e8266b79959298c498d',2977)
 # The selected prior review is not rerun. Its receipts identify the current ELF.
 seal=read(P/'independent-migration-review/final-audit.json');assert seal['passed']and seal['sealed']
 evpath=P/'independent-migration-review/evidence.json';member=next(x for x in seal['members']if x['path']=='evidence.json')
 ev=read(evpath,member['sha256']);assert len(pin(evpath))==member['bytes']
 o=ev['languages']['c']['objects']['memory'];assert o['sha256']=='f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8'
 helper=R.parent/'seventy-seventh-round/independent-preservation-review/auditor.py'
 pin(helper,'5ba5a32919cf76cf849514a0c43ea1f0b54135bfd45734dc5f9889cd3adae08d')
 H=runpy.run_path(str(helper))['tools']();pin(o['path'],o['sha256']);e=H['ELF'](o['path'])
 contract=read(EX/'layout/closure.json');m={}
 for g in contract['output_groups']:
  i=e.section_names.index(g['output_section']);m[i]=[(0,g['bytes'],g['original_va'])]
 i=e.section_names.index('.tsl9_runtime_ram');m[i]=[(0,35152,0x20004000)]
 rs=H['relocations'](e,m);assert len(rs)==4591
 assert len({x['name']for x in e.symbols if x['name']and not x['index']})==8
 oldlayout=read(R.parent/'seventy-seventh-round/model-root/experiments/tsl9-contract-model/layout/known-runtime-layout.json',contract['baseline_layout_sha256'])
 base=read(R.parent/'seventy-seventh-round/platform-c.json');rows={};files=[]
 for p,h in base['source_sha256'].items():
  if not p.endswith('.c'):continue
  f=M/'src'/pathlib.Path(p).name;b=pin(f,h);files.append(dict(path=str(f),bytes=len(b),sha256=h))
  for line,s in enumerate(b.decode('utf-8-sig').splitlines(),1):
   z=re.search(r'"(.*?) # original\s*(?:0x)?([0-9a-f]+)\\n"',s)
   if z:
    pc=int(z[2],16);assert pc not in rows,(hex(pc),str(f));rows[pc]=dict(pc=pc,opcode=z[1],source_file=str(f),source_line=line)
 assert len(files)==37
 def at(pc):return rows[pc]
 def fn(pc):
  a=[z for g in oldlayout['groups']if g['kind']=='code'for z in g['members']if z['original_va']<=pc<z['original_va']+z['bytes']]
  assert a and len({(z['original_va'],z['bytes'])for z in a})==1
  return next((z for z in a if not z['name'].startswith('__')),a[0])
 def expect(pc,s):assert at(pc)['opcode']==s,(hex(pc),at(pc),s)
 expect(0xCECC,'sb a0, 1(a5)');expect(0xCEBA,'auipc a5, %pcrel_hi(__tsl9_feature_state_bf34)')
 expect(0xCF26,'sw a5, %pcrel_lo(.Ldependency75_cf22)(a4)')
 expect(0xCF54,'li a2, 16');expect(0xCF56,'li a1, 0');expect(0xCF60,'jr t1');expect(0xCF50,'lw t1, 72(a5)')
 anchors=[(pc,k,t)for pc,k,t in rs if k==23 and t[0]=='D'and 0x2000BF34<=t[1]<0x2000BF3C]
 assert len(anchors)==12
 assert[(pc,t[1])for pc,k,t in anchors if t[1]==ROW]==[(0xCD64,ROW)]
 calls=[(pc,k,t)for pc,k,t in rs if k in(17,45)and t==('D',0xCEBA)]
 assert{pc for pc,k,t in calls}=={0xA148,0xAB90,0xD3D0,0xE074,0xE572}
 noncalls=[r for r in rs if r[2]==('D',0xCEBA)and r[1]not in(17,45)]
 assert noncalls==[(0xCEBE,24,('D',0xCEBA))]
 capture=read(R.parent/'seventy-fifth-round/code-final-capture.json','e610a3e4159c19c0f098e76aa10da3e00c0a92363f5a388d433bf335de27d472')
 caps={b['start']:b for b in capture['callbacks']};arg=[]
 for pc,k,t in calls:
  f=fn(pc);root=f['original_va'];arg.append(constants(rows,root,root+f['bytes'],'a0',pc,caps.get(root)))
 assert{a['at_pc']:a['values']for a in arg}=={0xA148:[3],0xAB90:[1,3],0xD3D0:[5],0xE074:[3],0xE572:[3]}
 assert not any(x['unknown']for x in arg)
 f=fn(0xCF26);words=constants(rows,f['original_va'],f['original_va']+f['bytes'],'a5',0xCF26,caps.get(f['original_va']))
 assert not words['unknown']and words['values']==[0x01000201,0x01000401,0x01000501]
 byte_values=sorted({(v>>8)&255 for v in words['values']});assert byte_values==[2,4,5]
 expect(0x18442,'sw zero, 0(a0)');expect(0x18484,'jal zero, __tsl9_rom_entry')
 mem=read(M/'layout/runtime-memory.json');assert(mem['ram']['origin'],mem['ram']['bytes'])==(0x20004000,35152)
 for name,expected in(('__tsl9_data_start',0x20004000),('__tsl9_bss_end',0x2000C950)):
  f=e.named(name);assert H['origin'](e,m,f['index'],f['value'])==expected
 assert 0x20004088<=ROW<0x2000C950 and (ROW&~3)==0x2000BF34
 # Any full-word original write whose known target includes the byte is caught.
 direct_stores=[]
 hi={pc:t[1]for pc,k,t in rs if k==23 and t[0]=='D'}
 for pc,k,t in rs:
  if k not in(24,25)or t[0]!='D'or t[1]not in hi or pc not in rows:continue
  op=at(pc)['opcode'];mm=re.match(r'(sb|sh|sw) ',op)
  if mm:
   width={'sb':1,'sh':2,'sw':4}[mm[1]];addr=hi[t[1]]
   if addr<=ROW<addr+width:direct_stores.append(dict(pc=pc,width=width,address=addr,opcode=op))
 assert direct_stores==[dict(pc=0xCF26,width=4,address=0x2000BF34,opcode=at(0xCF26)['opcode'])]
 selected=[0xA140,0xA142,0xA144,0xA146,0xA148,0xAB2A,0xAB2E,0xAB30,0xAB32,0xAB34,0xAB36,0xAB88,0xAB8A,0xAB8C,0xAB8E,0xAB90,
  0xD3C8,0xD3CA,0xD3CC,0xD3CE,0xD3D0,0xE06E,0xE070,0xE072,0xE074,0xE078,0xE56C,0xE56E,0xE570,0xE572,0xE576,
  0xCEBA,0xCEBE,0xCEC2,0xCEC4,0xCEC8,0xCECC,0xCED0,0xCED4,0xCED8,
  0xCF10,0xCF14,0xCF18,0xCF1A,0xCF1E,0xCF22,0xCF26,0xCF2A,0xCF30,0xCF32,0xCF36,0xCF3A,
  0xCF4C,0xCF50,0xCF54,0xCF56,0xCF58,0xCF5C,0xCF60,
  0xCD22,0xCD26,0xCD36,0xCD64,0xCD68,0xCD7E,0xCD9C,0xCDA2,0xCDAC,0xCDB0,0xCDB4,0xCDB6,0xCDB8,0xCDC0,0xCDDA,
  0xEA3C,0xEA42,0xEA58,0xEA78,0xEA8A,0xEA8E,0xEA92,0xEA98,0xEA9C,0xEAA0,0xEAA6,
  0xEAD0,0xEAD4,0xEAFC,0xEB08,0xEB0C,0xEB28,0xEB2C,
  0x18432,0x18436,0x1843A,0x1843E,0x18442,0x18446,0x18448,0x18474,0x18484]
 return dict(schema='r79-independent-d10-invariant/v1',passed=True,target_ready=False,
   phase='initial R79 retained-code-only contract; no new payload/binding',current_ELF=o,
   native_source_files=files,native_annotated_instructions=len(rows),source_rows=[at(pc)for pc in selected],
   address_identity=dict(row=ROW,anchor_name='__tsl9_feature_state_bf34',anchor=0x2000BF34,
     alias_type='zero-size NOTYPE address point inside35152B NOBITS; not an allocation/type contract'),
   all_current_HI23_references_in_BF34_to_BF3C=anchors,only_direct_relocation_store_covering_row=direct_stores,
   setter=dict(entry=0xCEBA,metadata=fn(0xCECC),store_pc=0xCECC,width=1,raw_input='a0 low8, no local guard/mask',
     full_entry_integer_contract=[0,255],actual_direct_calls=calls,no_observed_function_address_escape=True,
     noncall_self_LO_anchor=noncalls,caller_constant_flow=arg,observed_direct_caller_row_values=[1,3,5],
     returned_register_escape='a5=BF34 survivesRET; A148/AB90/D3D0 tail calls propagate to caller. Caller-saved convention does not erase value or prove external use absent.'),
   word_writer=dict(store_pc=0xCF26,address=0x2000BF34,width=4,constant_flow=words,little_endian_row_values=byte_values,
     returned_register_escape='a4=BF34 survivesCF26->CF2A epilogue->CF30 RET'),
   initialization=dict(original_BSS=[0x20004088,0x2000C950],zero_SW_pc=0x18442,row_zero_word=0x2000BF34,
     reset_path_numeric_initial_row=0,physical_reset_execution_or_persistent_memory_proved=False,
     subsequent_unknown_ROM_handoff=0x18484,ROM_entry=0x40000),
   provider_escape=dict(entry=0xCF4C,tail_pc=0xCF60,fresh_function_load_pc=0xCF50,ROM_slot=0x40048,
     a0=0x2000BF34,a1=0,a2=16,count_units_or_memset_semantics_proved=False,
     conditional_zero_effect_only_if_actual_provider_contract='faithful zero-fill of at least the first2bytes, no other alias effects'),
   interior_alias=dict(entry=0xCD1E,a2_original=0x2000BF38,tail_pc=0xCD36,callee=0xEA36,
     known_local_helper_access_offsets=[0,1,2,4],known_local_helper_max_width=4,
     direct_ranges_do_not_overlap_BF35=True,ABI_or_unknown_callee_effects_not_closed=True),
   conditional_induction=dict(assumptions=['Original reset zero loop runs with observed numeric bounds.',
     'Only standard entries and enumerated caller paths invokeCEBA; all callees follow the assumed register/return contracts.',
     'ROM40048 implements zero-fill and all other opaque/native pointer effects, interrupts/DMA/external writes preserve this state invariant.',
     'No unobserved alias, internal entry, pointer escape consumer or hardware/provider writes BF35 outside the enumerated stores.'],
     row_values=[0,1,2,3,4,5],D10_view_bytes=96,source_coverage=True,
     independent_unconditional_evidence_for_assumptions=False,therefore_provider_admission=False),
   preserved_raw_domain=dict(formula='16*rawLBUrow+((record4+1)&15)',row=[0,255],counter=[0,15],bytes=4096,
     source=[0x8000,0x1AC00],required=[0x19D10,0x1AD10],missing_bytes=272,
     counterexample=dict(enable=1,phase=255,countdown=2,row=255,record4=14,address=0x1AD0F),
     counterexample_kind='Metadata-consistent provider/entry countermodel; not an observed execution or claim hardware corruption occurs'),
   provider_countermodel=dict(known_call_pc=0xD3D0,known_setter_args=dict(a0=5,a1=10,a2=1),
     resulting_known_bytes=dict(enable=1,row=5,phase=255,countdown=10),
     unconstrained_effect='An opaque-provider contract currently does not exclude writing onlyBF35=255; this is hypothetical, not observed.',
     subsequent_native_path='CD3A enabled, phase255, countdown becomes9, row255 passes toD10, record4 low14 gives address1AD0F',
     demonstrates='The current weak provider contract does not logically entail row<=5 even after an observed bounded setter call'),
   conclusion=dict(unconditional_static_domain_reduction_proved=False,new_provider_admissible=False,
     useful_source_only_invariant='0..5 under explicit unproved closed-world/provider premises',
     why='Raw setter has U8 input; only present direct callers are bounded. ROM pointer escape/global effects and returned pointers are not closed by actual resident-provider evidence.',
     next_evidence='Prove actual resident ROM/register/memory-effect and callback-entry contracts or supply the original missing source extent; do not patch masks/guards or fabricate bytes.'),
   limitations=['All current relocation aliases intoBF34..3B and direct incomingCEBA sites are enumerated, not a complete alias-aware RAM write proof.',
     'Computed/input pointers, escaped volatile return registers, unadmitted code and unknown ROM/global hardware effects cannot be excluded by absence of matchingHI symbols.',
     'Abstract finite-set CFG analysis is static, joining both branches and treating calls as unknown; it is not original/rebuilt target execution/emulation.',
     'No new original/canonical/data/identity/ROM/BOOT content or compilation/network/hardware/product writes occurred.'],input_guards=GUARDS.copy())
def save():
 assert not(OWN/'final-audit.json').exists();j=audit();p=OWN/'evidence.json';p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,unconditional_reduction=False,admission=False,conditional_rows=[0,1,2,3,4,5],missing_bytes=272,bytes=p.stat().st_size,sha256=sha(p.read_bytes()))))
def seal():
 f=OWN/'evidence.json';j=json.loads(f.read_text());assert j==json.loads(json.dumps(audit()))
 members=[]
 for n in('analyze.py','evidence.json','README.md'):
  p=OWN/n;members.append(dict(file=n,path=str(p),bytes=p.stat().st_size,sha256=sha(p.read_bytes())))
 result=dict(schema='r79-independent-d10-seal/v1',passed=True,sealed=True,target_ready=False,findings=[],phase=j['phase'],
   members=members,non_generated_files=4,no_self_hash=True,actual_checker_exit=0,input_guards=j['input_guards'])
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(sealed=True,files=4,bytes=p.stat().st_size,sha256=sha(p.read_bytes()))))
if __name__=='__main__':seal()if'--seal'in sys.argv else save()
