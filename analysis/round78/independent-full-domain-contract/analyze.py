"""R78 raw integer lookup domains from retained code/ELF metadata only.

Integer enumeration checks written formulas, not RV32 execution/emulation.
No original BIN/data, compiler, target, network, hardware, or product writes.
"""
import collections,hashlib,json,pathlib,re,runpy,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;P=R.parent/'seventy-seventh-round';W=R.parents[2]
M=P/'model-root/experiments/tsl9-contract-model';GUARDS={}
NAMES={'D10':'__tsl9_opaque_address_19d10','A18C':'__tsl9_opaque_address_1a18c',
 'A7C8':'__tsl9_opaque_address_1a7c8','RF':'__tsl9_rf_queue_lookup','A2D0':'__tsl9_ble_event_ro_1a2d0'}
ORIGINS={'D10':0x19D10,'A18C':0x1A18C,'A7C8':0x1A7C8,'RF':0x1A76C,'A2D0':0x1A2D0}
HIS={'D10':0xCDAC,'A18C':0x104D0,'A7C8':0xA074,'RF':0x1760E,'A2D0':0x11EB8}
def digest(b):return hashlib.sha256(b).hexdigest()
def pin(p,h=None,prefix=None):
 p=pathlib.Path(p).resolve();b=p.read_bytes();b=b if prefix is None else b[:prefix];actual=digest(b)
 if h is not None:assert actual==h,(str(p),actual,h)
 GUARDS[str(p)]=dict(bytes=len(b),sha256=actual,mode='whole-file'if prefix is None else'exact-append-only-prefix');return b
def read(p,h=None):return json.loads(pin(p,h).decode('utf-8-sig'))
def source(name,intervals):
 p=M/'src'/name;t=pin(p).decode('utf-8-sig');out={}
 for line,s in enumerate(t.splitlines(),1):
  m=re.search(r'"(.*?) # original\s*(?:0x)?([0-9a-f]+)\\n"',s)
  if m and any(a<=int(m[2],16)<b for a,b in intervals):
   pc=int(m[2],16);assert pc not in out;out[pc]=dict(pc=pc,opcode=m[1],source_file=str(p),source_line=line)
 return out
def expect(rows,values):
 for pc,v in values.items():assert rows[pc]['opcode']==v,(hex(pc),rows.get(pc),v)
def merged(intervals):
 out=[]
 for a,b in sorted(intervals):
  assert a<=b
  if a==b:continue
  if out and a<=out[-1][1]:out[-1][1]=max(out[-1][1],b)
  else:out.append([a,b])
 return out
def width(intervals):return sum(b-a for a,b in merged(intervals))
def intersect(a,b):return merged((max(x,u),min(y,v))for x,y in a for u,v in b if max(x,u)<min(y,v))
def diff(a,b):
 out=[]
 for x,y in merged(a):
  at=x
  for u,v in merged(b):
   if v<=at or u>=y:continue
   if at<u:out.append([at,min(u,y)])
   at=max(at,v)
   if at>=y:break
  if at<y:out.append([at,y])
 return out
def coverage(a,b):
 inside=intersect([[a,b]],[[0x8000,0x1AC00]])
 return dict(start=a,end_exclusive=b,bytes=b-a,inside_source=inside,inside_bytes=width(inside),
   outside_source=diff([[a,b]],[[0x8000,0x1AC00]]),outside_bytes=b-a-width(inside))
def audit():
 GUARDS.clear();pin(__file__);pin(sys.executable)
 pin(R/'SCOPE.md','f227897d4b97fb35508bb78d5692c3dfcfb26c13d4cc37d608dfaf08a6b3f7a2',2373)
 seal=read(P/'independent-preservation-review/final-audit.json','c7e6b6ee93a2eafcefc97aeaf0c35faf490d42bbfdc4bb48c1cbb352db76d4c3')
 hpath=P/'independent-preservation-review/auditor.py';pin(hpath,next(x['sha256']for x in seal['members']if x['file']=='auditor.py'))
 H=runpy.run_path(str(hpath))['tools']()
 q=read(P/'memory-c.json');qp=read(P/'memory-cpp.json')
 assert qp['passed']and qp['object_sha256']==q['object_sha256']and qp['object_bytes']==q['object_bytes']
 pin(q['object'],q['object_sha256']);pin(qp['object'],qp['object_sha256']);e=H['ELF'](q['object'])
 assert q['passed']and q['strict_final_link_rejected']and q['strict_undefined_fatal']==11
 layout=read(M/'layout/known-runtime-layout.json');mem=read(M/'layout/runtime-memory.json')
 m=H['mapping'](e,layout,True,mem);relocs=H['relocations'](e,m)
 assert len(relocs)==4591
 runtime_guards=[dict(path=p,**g)for p,g in seal['input_guards'].items()if p.endswith('TSL9-runtime-api-payload.bin')]
 assert runtime_guards and all(g['bytes']==0x12C00 and g['sha256']=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'for g in runtime_guards)
 refs=[]
 for key,name in NAMES.items():
  f=e.named(name);assert not f['index']
  rs=[r for r in relocs if r[2][0]=='U'and r[2][1]==name]
  assert rs==[(HIS[key],23,('U',name,0))]
  lo=(HIS[key]+4,24,('D',HIS[key]));assert lo in relocs
  consumers=[]
  for g in layout['groups']:
   if g['kind']=='code':
    for z in g['members']:
     if z['original_va']<=HIS[key]<z['original_va']+z['bytes']:
      fn=e.named(z['name']);consumers.append(dict(name=z['name'],original_va=z['original_va'],bytes=z['bytes'],compiled_code_sha256=digest(e.body(fn))))
  assert consumers
  refs.append(dict(lookup=key,name=name,original_base=ORIGINS[key],all_current_undefined_references=rs,
    own_LO_anchor=lo,consumer_bodies=consumers,other_literal_alias_or_external_references_excluded=False))
 dep=source('target_dependency_closure.c',[(0xCD3A,0xCDF4),(0x104AE,0x1051C),(0xA04E,0xA0DA)])
 rf=source('target_rf_queue.c',[(0x175FA,0x17650)])
 event=source('target_ble_event_handler.c',[(0x11EA2,0x11F2C)])
 gate=source('target_can_transmit.c',[(0x8214,0x821E),(0x12864,0x12872)])
 expect(dep,{0xCD50:'lbu a5, 4(a0)',0xCD54:'bne a4, a3, .Ldependency75_cdc4',
  0xCD60:'lbu a3, 3(a3)',0xCD68:'lbu a4, %pcrel_lo(.Ldependency75_cd64)(a4)',
  0xCD7C:'li a3, 5',0xCD7E:'bne a4, a3, .Ldependency75_cdda',0xCD9C:'slli a4, a4, 0x4',
  0xCD9E:'addi a3, a5, 1',0xCDA2:'andi a3, a3, 15',0xCDB4:'add a4, a4, a5',
  0xCDB6:'add a4, a4, a3',0xCDB8:'lbu a5, 0(a4)',0xCDBC:'sb a5, 3(a0)',
  0xCDC0:'jal zero, tsl9_runtime_unported_12864',0xCDDA:'andi a3, a4, 7',
  0x104C6:'snez a4, a4',0x104CA:'li a5, 17',0x104CC:'mul a5, a4, a5',
  0x104EA:'add a4, a4, a5',0x104EC:'lbu a5, 0(a4)',0x104F4:'lbu a5, 0(a3)',
  0x104F8:'add a4, a4, a5',0x104FA:'lbu a4, 1(a4)',0x10504:'andi a5, a5, 15',
  0xA06C:'lbu a5, 184(gp)',0xA070:'slli a4, a5, 0x1',0xA07C:'add a5, a5, a4',
  0xA07E:'lhu a5, 0(a5)',0xA082:'lui a4, 0x1'})
 expect(rf,{0x17606:'lbu a5, 370(gp)',0x1760A:'slli a2, a5, 0x2',0x17616:'add a3, a3, a2',
  0x17618:'lw a3, 0(a3)',0x1761A:'lui a2, 0x10',0x1762E:'rem a5, a5, a4',
  0x17632:'srli a3, a3, 0x10',0x1764E:'j .Ltsl9_r43_174cc_175fa',0x17602:'jalr a4'})
 expect(event,{0x11EB0:'addi s5, gp, 332',0x11EB4:'li s4, 0',0x11EC0:'li s9, 6',
  0x11EC6:'li s7, 4',0x11EC8:'lbu a5, 0(s5)',0x11ECC:'slli a1, s4, 0x1',
  0x11ED0:'li a2, 6',0x11ED2:'add a1, a1, a5',0x11ED4:'mul a1, a1, s9',
  0x11ED8:'lw a5, 60(s10)',0x11EDE:'add a1, a1, s8',0x11EE0:'jalr a5',
  0x11EE8:'lbu a5, 0(a4)',0x11EF4:'sb a5, 0(a4)',0x11F22:'addi s4, s4, 1',
  0x11F24:'addi s5, s5, 1',0x11F26:'bne s4, s7, .Levent60_11ec8'})
 expect(gate,{0x1286E:'jal ra, tsl9_tx_gate_8214',0x8214:'addi a5, gp, 84',0x8218:'lw a5, 0(a5)',0x821A:'lbu a4, 4(a5)'})
 # Algebra-domain enumeration only; no instruction interpreter or payload access.
 a18=set();a7=set();rfd=set();d10=set();p2=set()
 for state in range(256):
  for row in(0,17):a18.update((row,row+state+1))
  a7.update(range(2*state,2*state+2));rfd.update(range(4*state,4*state+4))
  for record4 in range(256):d10.add(16*state+((record4+1)&15))
  for i in range(4):p2.add(6*(2*i+state))
 assert a18==set(range(274))and a7==set(range(512))and rfd==set(range(1024))and d10==set(range(4096))
 assert p2==set(range(0,1567,6))
 candidates=[coverage(0x1A18C,0x1A18C+274),coverage(0x1A7C8,0x1A7C8+512),coverage(0x1A76C,0x1A76C+1024)]
 assert not any(x['outside_bytes']for x in candidates)
 proposed=merged((x['start'],x['end_exclusive'])for x in candidates);assert proposed==[[0x1A18C,0x1A29E],[0x1A76C,0x1AB6C]]
 old_ro=[(g['original_va'],g['original_va']+g['bytes'])for g in layout['groups']if g['kind']=='readonly']
 assert width(old_ro)==3455
 old_matches=[dict(section=g['output_section'],start=max(g['original_va'],a),end_exclusive=min(g['original_va']+g['bytes'],b))
  for g in layout['groups']if g['kind']=='readonly'for a,b in proposed if max(g['original_va'],a)<min(g['original_va']+g['bytes'],b)]
 oi=intersect(proposed,old_ro);init=mem['initializer'];ii=intersect(proposed,[(init['origin'],init['origin']+init['bytes'])])
 assert width(proposed)==1298 and width(oi)==180 and width(ii)==136 and not intersect(oi,ii)
 assert width(diff(proposed,old_ro))==1118 and width(diff(proposed,old_ro+[(init['origin'],init['origin']+init['bytes'])]))==982
 bad=coverage(0x19D10,0x19D10+4096);assert bad['outside_bytes']==272 and bad['inside_bytes']==3824
 inherited=0
 for p,g in GUARDS.items():
  if p in seal['input_guards']:
   old=seal['input_guards'][p];assert(g['bytes'],g['sha256'])==(old['bytes'],old['sha256']);inherited+=1
 assert inherited>=10
 return dict(schema='r78-retained-code-raw-domain-contract/v1',passed=True,target_ready=False,
   phase='initial R78 retained-code-only proposal; SCOPE exact2373B prefix; no new payload admission/binding',
   source_artifact=dict(base=0x8000,end_exclusive=0x1AC00,bytes=0x12C00,
     retained_identity_guards=runtime_guards,whole_original_file_not_read_by_this_checker=True),
   current_ELF=dict(path=q['object'],bytes=q['object_bytes'],sha256=q['object_sha256'],relocations=4591,strict_UND=11),
   inherited_frozen_R77_guards_revalidated=inherited,
   references=refs,source_rows=dict(dependency=dep,rf=rf,event=event,callee_gate=gate),
   raw_domains=dict(
    A18C=dict(inputs='nonzero boolean byte ->row0/17; fresh GP328 LBU index0..255',formula='first row; second row+index+1',
     integer_cases=512,read_width=1,read_sites=[0x104EC,0x104FA],offsets=[0,273],distinct_bytes=274,
     no_call_between_bounded_arithmetic_and_reads=True,coverage=candidates[0],
     pointer_lifetime='a4 table pointer becomes loaded byte at104FA before10512 call; a3 remains GP328 state pointer, not table base'),
    A7C8=dict(inputs='fresh GP184 LBU index0..255',formula='2*index',integer_cases=256,read_width=2,
     read_sites=[0xA07E],start_offsets=[0,510],distinct_bytes=512,coverage=candidates[1],
     no_call_between_fresh_index_and_read=True,pointer_lifetime='a5 address becomes LHU value atA07E; a4 offset overwritten atA082 before later calls'),
    RF=dict(inputs='fresh GP370 LBU index0..255',formula='4*index',integer_cases=256,read_width=4,
     read_sites=[0x17618],start_offsets=[0,1020],distinct_bytes=1024,coverage=candidates[2],
     post_read_REM7_not_used_as_bound=True,pointer_lifetime='a3 address becomes LW value at17618; a2 offset killed1761A; a3 reduced to upper16 before ROM call17602. Data-derived fields are forwarded, not the source pointer',
     ROM_consumer_slot=0x40058,ROM_ABI_or_data_semantics_verified=False),
    D10=dict(inputs='fresh stateBf35 LBU row0..255; record4 low counter ->0..15',formula='16*row+((record4+1)&15)',
     integer_cases=65536,read_width=1,read_sites=[0xCDB8],offsets=[0,4095],distinct_bytes=4096,coverage=bad,
     concrete_metadata_path=dict(enable=1,phase=255,countdown=2,row=255,record4=14,offset=4095,address=0x1AD0F),
     path='CD42 nonzero ->CD54 phase255 ->CD7A countdown-1 nonzero ->CD7E row!=5 ->CDDA(mask onlya3) ->CD94 ->CDB8',
     first_outside_row=239,first_outside_offset=3824,wrong_register_mask_at=0xCDDA,
     pointer_lifetime='a4 pointer survives into tailCDC0->12864->8214 but821A overwrites a4 before any old-a4 use; ordinary valid/noninterfering memory premise remains',
     full_provider_from_artifact_possible=False,missing_bytes_must_not_be_fabricated=True),
    A2D0=dict(inputs='first ROM call i=0 and fresh GP332 byte0..255; later i0..3 requires provider preserve loop sregs',
     first_call_pointer_offsets=[0,1530],first_call_pointer_stride=6,
     conditional_formula='6*(2*i+counter), i0..3/counter0..255',conditional_integer_cases=1024,
     conditional_pointer_offsets=[0,1566],conditional_distinct_pointer_points=262,
     provider_call_pc=0x11EE0,fresh_function_pointer_load_pc=0x11ED8,ROM_slot=0x4003C,
     raw_count_a2=6,actual_read_width_or_units=None,ownership_retention_unknown=True,
     conditional_if_units_bytes6=coverage(0x1A2D0,0x1A2D0+1572),
     post_call_fresh_counter_read=0x11EE8,post_use_increment=0x11EF4,
     unconditional_full_read_domain_proved=False,do_not_select_payload_or_bind_from_hypothetical_span=True)),
   finite_proposal=dict(names=[NAMES[k]for k in('A18C','A7C8','RF')],source_views=candidates,physical_union=proposed,union_bytes=1298,
     A7C8_view_fully_contained_in_RF=True,old_admitted_RO_intersections=old_matches,old_RO_overlap_bytes=180,
     new_bytes_if_consider_only_RO=1118,opaque_initializer_overlap=ii,initializer_overlap_bytes=136,
     new_bytes_after_existing_RO_and_initializer_roles=982,
     initializer_content_not_read=True,no_allocation_or_original_object_extent_claim=True,
     integration_obligation='Preserve existing views/size/type/VA/bytes; allocate physical source bytes once. Existing initializer LMA role overlaps136B and cannot silently remain an overlapping independent fixed-output section.',
     explicit_new_scope_and_marker_screen_still_required=True,bindings_or_payload_selected=False),
   remaining=dict(D10='full raw range exceeds artifact by272B; cannot supply absent bytes or move post-read masks',
     A2D0='ROM read units/extent and sreg preservation/retention unknown; raw6 is not a proved byte count'),
   limitations=['All current symbolic references enumerated; unadmitted code, literal aliases and external accesses are not excluded.',
     'Integer-domain coverage is a static formula lemma, not proof every state executes or that physical out-of-artifact addresses fault.',
     'No new original BIN/canonical/data/identity/ROM/BOOT content was selected, no target/producer/compiler executed, no network/hardware.',
     'The three finite candidates bound current explicit native loads; they do not bound arbitrary external/provider reads or indirect computations.',
     'Finite backing views do not prove object allocation, physical mappings, callability, ABI, stack/IRQ or final OTA compatibility.'],
   input_guards=GUARDS.copy())
def save():
 assert not(OWN/'final-audit.json').exists();j=audit();p=OWN/'proposal.json';p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,views=3,union_bytes=1298,old_RO_overlap=180,initializer_overlap=136,new_unknown_bytes=982,
   D10_missing_bytes=272,A2D0_unknown=True,payload_selected=False,bytes=p.stat().st_size,sha256=digest(p.read_bytes()))))
def seal():
 p=OWN/'proposal.json';j=json.loads(p.read_text());assert j==json.loads(json.dumps(audit()))
 members=[]
 for n in('analyze.py','proposal.json','README.md'):
  f=OWN/n;members.append(dict(file=n,path=str(f),bytes=f.stat().st_size,sha256=digest(f.read_bytes())))
 j=dict(schema='r78-independent-full-domain-seal/v1',passed=True,sealed=True,target_ready=False,findings=[],
   phase=j['phase'],members=members,non_generated_files=4,no_self_hash=True,checker_exit_code=0,input_guards=j['input_guards'])
 f=OWN/'final-audit.json';assert not f.exists();f.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 for x in members:assert pathlib.Path(x['path']).stat().st_size==x['bytes']and digest(pathlib.Path(x['path']).read_bytes())==x['sha256']
 assert len(list(OWN.iterdir()))==4
 print(json.dumps(dict(sealed=True,files=4,bytes=f.stat().st_size,sha256=digest(f.read_bytes()))))
if __name__=='__main__':seal()if'--seal'in sys.argv else save()
