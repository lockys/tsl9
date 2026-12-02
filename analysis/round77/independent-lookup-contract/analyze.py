"""R77 retained-code lookup-bound proposal. No original data or target execution.

The exhaustive loop below checks only two explicitly written integer formulas
over uint8 domains. It is neither an RV32 interpreter nor a firmware execution.
"""
import collections,hashlib,json,pathlib,re,runpy,struct,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;P=R.parent/'seventy-sixth-round';W=R.parents[2]
M=P/'model-root/experiments/tsl9-contract-model';GUARDS={}
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p,h=None,prefix=None):
 p=pathlib.Path(p);b=p.read_bytes();selected=b if prefix is None else b[:prefix];actual=hashlib.sha256(selected).hexdigest()
 if h is not None:assert actual==h,(str(p),actual,h)
 GUARDS[str(p)]=dict(bytes=len(selected),sha256=actual,mode='whole-file'if prefix is None else'exact-append-only-prefix')
 return b
def read(p,h=None):return json.loads(pin(p,h).decode('utf-8-sig'))
def selected_source(name,intervals):
 p=M/'src'/name;t=pin(p).decode('utf-8-sig');rows={}
 for line,s in enumerate(t.splitlines(),1):
  m=re.search(r'"(.*?) # original\s*(?:0x)?([0-9a-f]+)\\n"',s)
  if m and any(a<=int(m[2],16)<b for a,b in intervals):
   pc=int(m[2],16);assert pc not in rows
   rows[pc]=dict(pc=pc,opcode=m[1],source_path=str(p),source_line=line)
 return rows
def expect(rows,ops):
 for pc,op in ops.items():assert rows[pc]['opcode']==op,(hex(pc),rows.get(pc),op)
 return[rows[pc]for pc in ops]
def reachable(body,removed=()):
 graph=collections.defaultdict(set);removed=set(removed)
 for a,b in body['edges']:
  if(a,b)not in removed:graph[a].add(b)
 seen={body['start']};pending=[body['start']]
 while pending:
  for nxt in graph[pending.pop()]:
   if nxt not in seen:seen.add(nxt);pending.append(nxt)
 return graph,seen
def dominators(body,removed=()):
 graph,seen=reachable(body,removed);pred=collections.defaultdict(set)
 for a in seen:
  for b in graph[a]:pred[b].add(a)
 entry=body['start'];dom={pc:({pc}if pc==entry else set(seen))for pc in seen}
 changed=True
 while changed:
  changed=False
  for pc in seen-{entry}:
   value={pc}|set.intersection(*(dom[p]for p in pred[pc]))
   if value!=dom[pc]:dom[pc]=value;changed=True
 return dom
def audit():
 GUARDS.clear();pin(pathlib.Path(__file__).resolve());pin(sys.executable)
 pin(R/'SCOPE.md','84057995263b799d5b34362c7cb50c66b94e42d130ea5f42d92bb47ddefe97fa',2241)
 initial_frontier=read(R/'prior-metadata/frontier-before-prefix-fields.json','7bd2d28aa890653155162fea7d8f75bd02cea271e1ac98ae492914215044d1af')
 frontier=read(R/'unresolved-frontier.json','ac0a2be8f780b331fb95c111322dc4332574ce6c8bc4acc108097e46ca5db87e')
 assert{k:v for k,v in frontier.items()if k not in('scope_prefix_bytes','scope_binding')}==initial_frontier
 assert frontier['scope_prefix_bytes']==2241
 cap=read(R.parent/'seventy-fifth-round/code-final-capture.json','e610a3e4159c19c0f098e76aa10da3e00c0a92363f5a388d433bf335de27d472')
 body=next(b for b in cap['callbacks']if b['start']==0xC7C0)
 assert(body['end_exclusive'],body['bytes'],len(body['rows']))==(0xCAC0,768,237)
 raw={r['addr']:r for r in body['rows']}
 critical={
  0xC966:'lbu a5, 4(s0)',0xC96A:'addi a3, a5, 1',0xC96E:'andi a3, a3, 15',
  0xC970:'andi a5, a5, -16',0xC972:'or a5, a5, a3',0xC974:'sb a5, 4(s0)',
  0xC978:'andi a4, a5, 192',0xC97C:'andi a2, a5, 48',0xC980:'bnez a4, 0xcaaa',
  0xC984:'beqz a2, 0xc988',0xC986:'li a4, 10',0xC988:'lbu a5, 5(s0)',
  0xC98C:'andi a5, a5, 15',0xC98E:'add a4, a4, a5',0xC990:'slli a4, a4, 0x4',
  0xC992:'auipc a5, 0xd',0xC996:'addi a5, a5, 478',
  0xC99A:'add a5, a5, a4',0xC99C:'add a5, a5, a3',0xC99E:'lbu a5, 0(a5)',
  0xCAAA:'li a4, 0',0xCAAC:'beqz a2, 0xcab0',0xCAAE:'li a4, 3',
  0xCAB0:'srli a5, a5, 0x6',0xCAB2:'add a5, a5, a4',0xCAB4:'slli a5, a5, 0x4',
  0xCAB6:'auipc a4, 0xd',0xCABA:'addi a4, a4, 506',0xCABE:'j 0xc99a'}
 for pc,op in critical.items():assert raw[pc]['opcode']==op
 source=selected_source('target_dependency_closure.c',[(0xC7C0,0xCAC0),(0xCD3A,0xCDF4),(0x104AE,0x1051C),(0x9F6E,0xA128)])
 for pc,op in critical.items():
  if pc not in(0xC992,0xC996,0xCAB6,0xCABA)and raw[pc]['type']not in('cjmp','jmp'):
   assert source[pc]['opcode']==op
 assert '__tsl9_opaque_address_19b70'in source[0xC992]['opcode']and '__tsl9_opaque_address_19cb0'in source[0xCAB6]['opcode']
 # Both paths first truncate the counter and split on already-masked high bits.
 common=dominators(body)[0xC99E]
 required={0xC966,0xC96A,0xC96E,0xC970,0xC972,0xC974,0xC978,0xC97C,0xC980,0xC99A,0xC99C}
 assert required<=common
 left=dominators(body,[(0xC980,0xCAAA)])[0xC99E]
 right=dominators(body,[(0xC980,0xC984)])[0xC99E]
 assert{0xC984,0xC988,0xC98C,0xC98E,0xC990,0xC992,0xC996}<=left
 assert{0xCAAA,0xCAAC,0xCAB0,0xCAB2,0xCAB4,0xCAB6,0xCABA,0xCABE}<=right
 graph,_=reachable(body);pending=[0xC966];index_region=set()
 while pending:
  pc=pending.pop()
  if pc in index_region:continue
  index_region.add(pc)
  if pc!=0xC99E:pending.extend(graph[pc])
 assert index_region==set(critical)
 assert not any(raw[pc]['type']in('call','ucall')for pc in index_region)
 domain_a=set();domain_b=set();counts=collections.Counter()
 for byte4 in range(256):
  counter=(byte4+1)&15
  packed=(byte4&240)|counter
  assert 0<=packed<=255
  top=packed>>6;mid=packed&48
  for byte5 in range(256):
   if top==0:
    offset=16*((byte5&15)+(10 if mid else 0))+counter
    domain_a.add(offset);counts['A']+=1
   else:
    offset=16*(top+(3 if mid else 0))+counter
    domain_b.add(offset);counts['B']+=1
 assert domain_a==set(range(416))and domain_b==set(range(16,112))
 actual_union={0x19B70+x for x in domain_a}|{0x19CB0+x for x in domain_b}
 assert actual_union==set(range(0x19B70,0x19D20))and len(actual_union)==432
 prefix=set(range(0x19CB0,0x19CC0));assert prefix<={0x19B70+x for x in domain_a}
 # Independent actual-ELF reference enumeration; metadata sections only.
 priorseal=read(P/'independent-implementation-review/final-audit.json','4325c429b59541ca7cf353ff0f5058e719786c93f36dd923035c06fd4d5b8c69')
 helper=P/'independent-implementation-review/auditor.py'
 pin(helper,next(x['sha256']for x in priorseal['members']if x['file']=='auditor.py'))
 h=runpy.run_path(str(helper));ELF,mapping,relocations=(h[k]for k in('ELF','mapping','relocations'))
 q=read(P/'memory-c.json');pin(q['object'],'a10baf49edd4e2389616a8545af068a5e8467b7c89e569567e1067f88fb30251')
 layout=read(M/'layout/known-runtime-layout.json');memory=read(M/'layout/runtime-memory.json')
 e=ELF(q['object']);m=mapping(e,layout,True,memory);rs=relocations(e,m)
 assert len(rs)==4591 and len({s['name']for s in e.symbols if s['name']and not s['index']})==13
 references=[]
 for name,hi,lo,target in[('__tsl9_opaque_address_19b70',0xC992,0xC996,0x19B70),('__tsl9_opaque_address_19cb0',0xCAB6,0xCABA,0x19CB0)]:
  s=next(s for s in frontier['symbols']if s['name']==name)
  assert s['original_targets']==[target]and[(x['site'],x['type'],x['addend'])for x in s['sites']]==[(hi,23,0)]
  actual=[r for r in rs if r[2][0]=='U'and r[2][1]==name]
  assert actual==[(hi,23,('U',name,0))]and(lo,24,('D',hi))in rs
  a,b=(int.from_bytes(bytes.fromhex(raw[pc]['bytes']),'little')for pc in(hi,lo))
  assert a&127==0x17 and b&0x707F==0x13 and((a>>7)&31)==((b>>15)&31)==((b>>7)&31)
  imm=b>>20;imm-=4096 if imm&2048 else 0
  assert(hi+(a&0xFFFFF000)+imm)&0xFFFFFFFF==target
  references.append(dict(name=name,hi=hi,lo=lo,hi_type=23,lo_type=24,addend=0,
      original_target=target,current_undefined=True,all_current_symbolic_references=actual,
      own_LO_anchor=True,frontier_pointer=f"/symbols/{frontier['symbols'].index(s)}",
      original_target_checks=s['original_target_checks']))
 assert not any(x.startswith('.tsl9_ro_')or x=='.tsl9_runtime_initializer'for x in e.payload_sections_selected)
 # Remaining five are conditional leads, explicitly not payload proposals.
 other_sources={
  'rf':selected_source('target_rf_queue.c',[(0x17606,0x17640)]),
  'event':selected_source('target_ble_event_handler.c',[(0x11EA2,0x11F2C)]),
  'startup':selected_source('target_startup_callbacks.c',[(0xA25E,0xA26C)])}
 escape=selected_source('target_can_transmit.c',[(0x8214,0x821E),(0x12864,0x12872)])
 expect(escape,{0x8214:'addi a5, gp, 84',0x8218:'lw a5, 0(a5)',0x821A:'lbu a4, 4(a5)',
    0x12864:'addi sp, sp, -48',0x12866:'sw s0, 40(sp)',0x12868:'mv s0, a0',
    0x1286A:'li a0, 0',0x1286C:'sw ra, 44(sp)',0x1286E:'jal ra, tsl9_tx_gate_8214'})
 expect(source,{0xC9A2:'j .Ldependency75_caa4',0xCAA4:'sb a5, 3(s0)',
    0xCAA8:'j .Ldependency75_c810',0xC810:'mv a0, s0',0xC812:'jal ra, tsl9_runtime_unported_12864'})
 preliminary=[
  dict(name='__tsl9_opaque_address_19d10',target=0x19D10,pair=[0xCDAC,0xCDB0],first_use=0xCDB8,
    status='unresolved-writer-invariant',raw_local_index_max=4095,raw_byte_width=1,
    needed_small_view_condition='a4<=5 before CD9C; CDDA masks a3, not the actual a4 row index',
    exact_safe_branch='CD7C/7E fallthrough fixes a4=5 and reads offsets80..95; the first16B overlap cannot satisfy this path',
    countercase=dict(state_byte=255,counter_nibble=15,effective_offset=4095),
    wrong_register_mask_is_not_an_index_bound=True,full_data_binding_proposed=False),
  dict(name='__tsl9_opaque_address_1a18c',target=0x1A18C,pair=[0x104D0,0x104D4],first_uses=[0x104EC,0x104FA],
    status='conditional-entry-index',needed_small_view_condition='LBU(GP+328)<=15 before104F4; then two17-byte rows need34B',
    first_byte_offset=[0,17],raw_local_second_byte_offset_max=273,
    post_read_writer=dict(pc=0x1050E,value='(old_index+1)&15'),
    countercase=dict(boolean_row=1,entry_index=255,second_byte_offset=273),full_data_binding_proposed=False),
  dict(name='__tsl9_opaque_address_1a7c8',target=0x1A7C8,pair=[0xA074,0xA078],first_use=0xA07E,
    status='conditional-closed-writer-invariant',needed_small_view_condition='GP+184<=3 beforeA06C; then four halfwords need8B',
    known_direct_GP_writers=[dict(pc=0xA01E,value='(old+1)&3'),dict(pc=0xA268,value='(old+1)&3')],
    bypass_lead='A11A/A106 may reachA03A without traversingA01E on this invocation',
    countercase=dict(entry_index=255,halfword_offset=510,exclusive_endpoint=512),full_data_binding_proposed=False),
  dict(name='__tsl9_ble_event_ro_1a2d0',target=0x1A2D0,pair=[0x11EB8,0x11EBC],first_operand_use=0x11EE0,
    status='conditional-quiescent-state-and-ROM-operand',needed_small_view_condition='Each entry counter GP332..335 is0/1 before11EC8; then raw6-unit operand windows fit48B if units are bytes',
    outer_index_range=[0,3],raw_counter_range=[0,255],raw_operand_offset_max=1566,raw_operand_count=6,
    post_use_writers=[0x11EF4,0x11F12,0x11F1E],
    transient='Incremented value2 is stored at11EF4 then cleared11F12 before the normal subsequent call; reentry/interrupt/provider effects are unproved',
    actual_ROM_read_width_or_units_proved=False,full_data_binding_proposed=False),
  dict(name='__tsl9_rf_queue_lookup',target=0x1A76C,pair=[0x1760E,0x17612],first_use=0x17618,
    status='conditional-closed-writer-invariant',needed_small_view_condition='GP+370<=6 before17606; then seven words need28B',
    post_read_writer=dict(pc=0x1763C,value='signed REM((LBU+1),7), nonnegative dividend1..256'),
    countercase=dict(entry_index=255,word_offset=1020,exclusive_endpoint=1024),full_data_binding_proposed=False)]
 host=read(P/'host-c.json');rt=host['result']['runtime']
 assert(rt['gp'],rt['bss_start'],rt['bss_end'])==(0x20004000,0x20004088,0x2000C950)
 for off in(184,328,332,333,334,335,370):assert rt['bss_start']<=rt['gp']+off<rt['bss_end']
 return dict(schema='r77-independent-local-lookup-proposal/v1',passed=True,sealed=False,target_ready=False,
    phase='initial-SCOPE2241-byte-prefix; proposal only; no new data admission or selection',
    findings=[],references=references,
    frontier_phase_provenance=dict(initial_bytes=68104,initial_sha256='7bd2d28aa890653155162fea7d8f75bd02cea271e1ac98ae492914215044d1af',
      exact_initial_preimage=str(R/'prior-metadata/frontier-before-prefix-fields.json'),
      current_sha256='ac0a2be8f780b331fb95c111322dc4332574ce6c8bc4acc108097e46ca5db87e',
      only_added_keys=['scope_prefix_bytes','scope_binding'],all_other_JSON_objects_exact_equal=True),
    primary_contract=dict(function_start=0xC7C0,function_end_exclusive=0xCAC0,body_bytes=768,instructions=237,
      actual_load_pc=0xC99E,actual_load_width=1,common_dominators=sorted(required),
      zero_high_branch_required_dominators=sorted({0xC984,0xC988,0xC98C,0xC98E,0xC990,0xC992,0xC996}),
      nonzero_high_branch_required_dominators=sorted({0xCAAA,0xCAAC,0xCAB0,0xCAB2,0xCAB4,0xCAB6,0xCABA,0xCABE}),
      critical_retained_rows=[raw[pc]for pc in critical],critical_source_rows=[source[pc]for pc in critical],
      no_intervening_call_between_fresh_index_construction_and_load=True,
      post_read_pointer_lifetime=dict(
        caller_rows=[source[pc]for pc in(0xC99E,0xC9A2,0xCAA4,0xCAA8,0xC810,0xC812)],
        callee_prefix_rows=[escape[pc]for pc in sorted(escape)],
        B70_pointer_in_a5_overwritten_by_loaded_byte_at=0xC99E,
        CB0_base_in_a4_killed_before_its_first_use_in_first_direct_callee_chain_at=0x821A,
        interpretation='C812 ->12864 ->8214 prefixes do not consume incoming a4 as a lookup pointer; this is not a universal provider or internal-entry proof',
        memory_validity_precondition='record/output/stack/provider pointers must remain valid and noninterfering; arbitrary pointer aliases or external asynchronous writes are not excluded')),
    integer_contract=dict(domain='uint8 byte4 x uint8 byte5',pairs=65536,branch_cases=dict(counts),
       counter='(uint32(byte4)+1)&15',packed='(uint32(byte4)&240)|counter',
       A=dict(precondition='(packed&192)==0',offset='16*((byte5&15)+((packed&48)!=0?10:0))+counter',
              minimum=0,maximum=415,all_integer_domain_offsets_contiguous=True,offset_count=416),
       B=dict(precondition='(packed&192)!=0',offset='16*((packed>>6)+((packed&48)!=0?3:0))+counter',
              minimum=16,maximum=111,all_integer_domain_offsets_contiguous=True,offset_count=96),
       interpretation='Exhaustive algebra-domain check; not target execution or proof that every state is dynamically feasible'),
    proposed_view=dict(start=0x19B70,end_exclusive=0x19D20,bytes=432,
       source_backed_local_domain_union_contiguous=True,numeric_carrier_extra_bytes=0,
       provider_whitelist=[dict(name='__tsl9_opaque_address_19b70',offset=0,bytes=416,actual_read_offsets=[0,415]),
                           dict(name='__tsl9_opaque_address_19cb0',offset=320,bytes=112,actual_read_offsets=[16,111])],
       original_object_boundaries_or_allocation_proved=False,requires_explicit_new_data_scope=True,
       do_not_bind=['__tsl9_opaque_address_19d10'],reason='Only its first16B are inside this union; its known row5 path requires offsets80..95'),
    remaining_five=preliminary,retained_other_source_rows=other_sources,
    reset_coverage=dict(gp=rt['gp'],bss_start=rt['bss_start'],bss_end=rt['bss_end'],
       numeric_fields_covered=[184,328,332,333,334,335,370],physical_initial_values_or_closed_writer_world_proved=False),
    limitations=['No new original BIN/canonical/data/identity/ROM selected. Current ELF reads are metadata-only.',
       'All current symbolic UND references are enumerated; unknown literal addresses, unadmitted code and external providers are not excluded.',
       'Dominance uses the retained standard-entry CFG with returning calls abstracted; no internal-entry or provider ABI assumptions are added.',
       'Local uint8 index bounds are independent of writers. Exact integer-domain union is not an execution trace or original object-size proof.',
       'The other five remain conditional leads; no exhaustive alias-aware writer closure or external memory-effect proof is claimed.',
       'Numeric reset BSS coverage and known masked writers do not prove a pre-read physical invariant under unknown calls, aliases, IRQ/reentry or startup failure.',
       'No native producer, compiler/linker, original/rebuilt target, network or hardware was invoked.'],
    input_guards=GUARDS.copy())
def save():
 assert not(OWN/'final-audit.json').exists(),'sealed package is read-only'
 j=audit();p=OWN/'proposal.json';p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,bytes=432,references=2,payload_selected=False,proposal_bytes=p.stat().st_size,sha256=sha(p))))
def seal():
 existing=json.loads((OWN/'proposal.json').read_text());assert existing==json.loads(json.dumps(audit()))
 members=[]
 for name in('analyze.py','proposal.json','README.md'):
  p=OWN/name;members.append(dict(file=name,path=str(p),bytes=p.stat().st_size,sha256=sha(p)))
 result=dict(schema='r77-independent-lookup-seal/v1',passed=True,sealed=True,target_ready=False,findings=[],
   phase=existing['phase'],members=members,non_generated_files=4,no_self_hash=True,
   proposal=dict(start=0x19B70,end_exclusive=0x19D20,bytes=432,provider_whitelist=['__tsl9_opaque_address_19b70','__tsl9_opaque_address_19cb0'],
      other5_full_binding_proved=False,new_original_payload_selected=False),input_guards=existing['input_guards'])
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 for x in json.loads(p.read_text())['members']:assert pathlib.Path(x['path']).stat().st_size==x['bytes']and sha(x['path'])==x['sha256']
 assert len(list(OWN.iterdir()))==4
 print(json.dumps(dict(sealed=True,files=4,bytes=p.stat().st_size,sha256=sha(p))))
if __name__=='__main__':seal()if'--seal'in sys.argv else save()
