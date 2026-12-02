"""R75 independent seed/source contract inventory, metadata only.
Never opens original firmware/canonical/payload or invokes target producers.
"""
import argparse,collections,hashlib,json,pathlib,re,runpy,sys
OWN=pathlib.Path(__file__).resolve().parent;R=OWN.parent;P=R.parent/'seventy-fourth-round'
GUARDS={}
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h,expected)
 GUARDS[str(p)]=h;return p
def read(p,h=None):return json.loads(pin(p,h).read_text('utf-8-sig'))
def pointer(q,p):
 for k in p.strip('/').split('/'):q=q[int(k)]if isinstance(q,list)else q[k.replace('~1','/').replace('~0','~')]
 return q
def analyze():
 pin(__file__);pin(sys.executable);scope=R/'SCOPE.md'
 # The parent appended a later phase. Only the exact original 2154B scope
 # prefix belongs to the frozen 173-body capture; do not endorse the suffix.
 with scope.open('rb')as f:scope_bytes=f.read(2154)
 scope_guard=dict(path=str(scope),selected_prefix_bytes=2154,
  sha256='5775f27b48518d3590cb50684d03f87cd6ec5f17c46cc75a7cc0c505086b85f8',later_scope_suffix_not_reviewed=True)
 assert hashlib.sha256(scope_bytes).hexdigest()==scope_guard['sha256']
 seeds=read(R/'code-seeds.json','c2ce6bd7785e6eba99fba0b13db043b6445c73e128e4020d9a22b6fc2621dc1c')
 sealed=read(P/'independent-implementation-review/final-audit.json','4ae82262bbabfa2b63d90fa607162ae45f55cbf3ea0bf474ab3285a968835f1a')
 for m in sealed['members']:pin(m['path'],m['sha256'])
 helper=P/'independent-implementation-review/auditor.py';h=runpy.run_path(str(helper))
 layout=read(P/'model-root/experiments/tsl9-contract-model/layout/known-runtime-layout.json')
 receipt=read(P/'platform-c.json');cpp=read(P/'platform-cpp.json')
 assert receipt['passed']and cpp['passed']and receipt['object_sha256']==cpp['object_sha256']==seeds['baseline_platform_sha256']
 for q in(receipt,cpp):pin(q['object'],q['object_sha256'])
 e=h['ELF'](receipt['object']);m=h['mapping'](e,layout);relocs=h['relocations'](e,m)
 ranges=[]
 for g in layout['groups']:
  if g['kind']=='code':
   for x in g['members']:ranges.append((x['original_va'],x['original_va']+x['bytes'],x['name']))
 assert len(ranges)==len(e.physical)==382 and len(e.functions)==433
 def compiled(pc,n):
  found=[x for x in ranges if x[0]<=pc and pc+n<=x[1]];assert len(found)==1,(hex(pc),found)
  a,b,name=found[0];return e.body(e.named(name))[pc-a:pc-a+n],name
 selected=seeds['selected'];assert seeds['passed']and seeds['baseline_UND']==175 and len(selected)==106
 assert not seeds['covered']and not seeds['missing_original_target_proof']
 assert len({x['entry']for x in selected})==106 and len({x['name']for x in selected})==106
 selected_names={x['name']for x in selected}
 assert len({s['name']for s in e.symbols if s['name']and not s['index']})==175
 verified=[];counts=collections.Counter();all_expected=[]
 for seed in selected:
  assert 0x8000<=seed['entry']<0x19a78 and seed['covered_by_current']is None
  assert not any(a<=seed['entry']<b for a,b,n in ranges)
  assert e.named(seed['name'])['index']==0
  expected=[]
  for check in seed['original_target_checks']:
   p=check['path'];parts=p.strip('/').split('/');body=receipt[parts[0]][int(parts[1])];proof=pointer(receipt,p)
   assert proof['original_target']==check['original_target']==seed['entry']and check['verified']
   assert proof['symbol']==seed['name']and proof.get('addend',0)==check['addend']==0
   if parts[2]=='symbolic_jumps':
    assert proof['verified'];pc=body['original_va']+proof['offset'];typ=proof['relocation_type']
   else:
    assert parts[2]=='pc_relative_pairs'and proof['anchor_verified'];pc=body['original_va']+proof['hi_offset'];typ=proof['hi_type']
   expected.append(dict(pc=pc,type=typ,addend=check['addend']))
   verified.append(dict(symbol=seed['name'],entry=seed['entry'],site=pc,relocation_type=typ,original_proof_JSON_pointer=p,caller=body['name']))
  assert sorted(expected,key=repr)==sorted(seed['all_sites'],key=repr)
  for site in seed['all_sites']:
   rr=(site['pc'],site['type'],('U',seed['name'],site['addend']));assert relocs.count(rr)==1
   all_expected.append(rr)
  direct=[x for x in seed['all_sites']if x['type']in(17,45)]
  assert direct==seed['direct_sites']
  for x in direct:
   width=4 if x['type']==17 else 2;b,caller=compiled(x['pc'],width);w=int.from_bytes(b,'little')
   if width==4:assert w&127==0x6f;rd=(w>>7)&31
   else:assert w&3==1 and w>>13 in(1,5);rd=1 if w>>13==1 else 0
   counts[x['type'],rd]+=1
  assert bool(seed['address_candidate'])==(seed['entry']in(0xd69a,0xef80,0xf384,0xf42c))
 actual_direct=[x for x in relocs if x[1]in(17,45)and x[2][0]=='U']
 selected_direct=[x for x in actual_direct if x[2][1]in selected_names]
 excluded=[x for x in actual_direct if x[2][1]not in selected_names]
 assert len(selected_direct)==177 and set(selected_direct)=={x for x in all_expected if x[1]in(17,45)}
 assert excluded==[(0x18484,17,('U','__tsl9_rom_entry',0))]
 assert len(verified)==len(all_expected)==183 and len([x for x in selected if x['direct_sites']])==103
 # Retained source witnesses; no new downstream code bodies are read.
 source=pin(P/'model-root/experiments/tsl9-contract-model/src/target_service_dispatch.c')
 assert receipt['source_sha256'][str(source)]==sha(source)
 rows=[]
 for lineno,line in enumerate(source.read_text('utf-8').splitlines(),1):
  match=re.search(r'"(.*) # original\s*([0-9a-f]+)\\n"',line)
  if match:rows.append(dict(pc=int(match[2],16),asm=match[1],source_line=lineno))
 bypc={r['pc']:r for r in rows};assert len(bypc)==len(rows)==1419
 fanout=[]
 for entry,n in((0xdd2a,19),(0xb57e,12),(0x8e64,7)):
  seed=next(s for s in selected if s['entry']==entry);assert len(seed['direct_sites'])==n
  windows=[]
  for site in seed['direct_sites']:
   i=next(i for i,x in enumerate(rows)if x['pc']==site['pc']);assert rows[i]['asm']=='j '+seed['name']
   b,caller=compiled(site['pc'],4);assert int.from_bytes(b,'little')&0xfff==0x6f
   assert rows[i-1]['asm']=='addi sp, sp, 16'
   windows.append(dict(tail_site=site['pc'],caller=caller,window=rows[max(0,i-10):i+1],
    source_file=str(source),transfer_bytes=4,rd=0,target_body_or_ABI_proved=False))
  fanout.append(dict(entry=entry,symbol=seed['name'],incoming=n,all_R17_rd0_tails=True,windows=windows))
 dd=[]
 for w in fanout[0]['windows']:
  assert w['window'][-3]['asm'].startswith('li a0, ');dd.append(int(w['window'][-3]['asm'].split(', ')[-1]))
 assert set(dd)==set(range(1,20))
 expected={0x15ddc:'lbu a0, 356(gp)',0x15de2:'addi a0, a0, -1',0x15dea:'andi a0, a0, 255',
  0x15dee:'li a5, 3',0x15df0:'sltu a0, a5, a0',0x15df4:'addi a0, a0, 13',
  0x153c6:'mv s0, a0',0x16058:'addi a0, s0, 28',0x16066:'andi a0, a0, 255'}
 for pc,asm in expected.items():assert bypc[pc]['asm']==asm
 # Capture status is a frozen partial, not full closure or supplied C code.
 closure=read(R/'code-closure-capture.json','6a1b9cada35d35351766e055af865f84e5db8f89de88098d627d127e964378de')
 assert not closure['passed']and closure['proven_candidates_valid']and closure['seed_sha256']==sha(R/'code-seeds.json')
 assert closure['scope_sha256']==scope_guard['sha256']and closure['baseline_platform_sha256']==receipt['object_sha256']
 assert closure['baseline_layout_sha256']==sha(P/'model-root/experiments/tsl9-contract-model/layout/known-runtime-layout.json')
 admitted={x['start']:x for x in closure['callbacks']};quarantine={x['entry']:x for x in closure['quarantined']}
 assert len(admitted)==173 and len(quarantine)==4 and not closure['pending_entries']and not closure['stop_conditions']
 assert sum(x['bytes']for x in admitted.values())==closure['total_code_bytes']==18542
 assert sum(x['instructions']for x in admitted.values())==closure['total_instructions']==6093
 assert quarantine.keys()=={0xbc1a,0xda56,0xe0aa,0x17e26}
 statuses=[]
 for seed in selected:
  a=seed['entry']in admitted;k=seed['entry']in quarantine;assert a!=k
  statuses.append(dict(symbol=seed['name'],entry=seed['entry'],capture_status='admitted'if a else'quarantined',
   original_C_or_hardware_implementation_proved=False))
 assert sum(x['capture_status']=='admitted'for x in statuses)==104
 assert{seed['entry']for seed in selected if seed['entry']in quarantine}=={0xbc1a,0xda56}
 diag=read(R/'failed-candidate-diagnostics.json','92d1ccdd764c458f633c3906a72b24ff80e4330ac3e85a135153b15749147270')
 assert diag['passed']and diag['source_capture_sha256']==sha(R/'code-closure-capture.json')
 assert{x['entry']for x in diag['candidates']}==set(quarantine)
 assert all(not x['issues']and x['gaps_without_reading_contents']for x in diag['candidates'])
 assert sum(len(x['indirect'])for x in diag['candidates'])==6
 assert not(e.payload_sections_selected&{'.tsl9_runtime_initializer','.rodata.tsl9_init_image'})
 assert all(sha(p)==h for p,h in GUARDS.items())
 with scope.open('rb')as f:assert hashlib.sha256(f.read(2154)).hexdigest()==scope_guard['sha256']
 stats=dict(seeds=106,seeds_with_direct_sites=103,pure_address_seeds=3,address_candidate_flags=4,direct_sites=177,
  R17=sum(v for(k,rd),v in counts.items()if k==17),R45=sum(v for(k,rd),v in counts.items()if k==45),
  rd_counts=[dict(type=k,rd=rd,count=v)for(k,rd),v in sorted(counts.items())],original_target_checks=183,
  missing_original_target_proof=0,current_code_coverage=0,baseline_UND=175,excluded_explicit_ROM_direct=excluded,
  admitted_seeds=104,quarantined_seeds=2,capture_bodies=173,capture_bytes=18542,capture_ops=6093,
  capture_passed=False,capture_proven_candidates_valid=True,capture_quarantined=4,capture_pending=0,capture_stop=0)
 out=dict(schema='R75-independent-seed-contract',passed=True,findings=[],target_ready=False,
  scope='Verified existing R74 ELF/receipt/source seed obligations only; frozen R75 partial capture status, no new payload/body selection',
  source_guards=GUARDS,scope_prefix_guard=scope_guard,stats=stats,selected_seeds=selected,verified_original_target_pointers=verified,
  seed_capture_status=statuses,fanout=fanout,caller_expression_checks=[dict(pc=k,asm=v)for k,v in expected.items()],
  quarantined=closure['quarantined'],retained_diagnostic_note='Four candidates have noncontiguous CFG/computed-JR context; six indirect sites retained. No table payload, table extent or new scope endorsed.',
  scope_phase_correction='First run rejected whole current SCOPE hash after a parent append; exact first2154B independently equals frozen capture scope SHA. Only this prefix is an input.',
  known_vs_unknown=['All177 direct sites are real unresolved R17 calls/tails with original numeric-target receipts, but static fanout is not runtime frequency',
   'EF80 is both address-candidate and one direct seed; the other three explicit addresses have no direct site',
   'DD2A19tails transmit immediate a0 values1..19; meanings/body/other register ABI and effects unknown',
   'B57E12tails include raw GP356 expression13+unsigned(3<((byte-1)&255)); do not omit -1 or wrap',
   '8E64 seven tails provide a0/a1 pairs and u8(saved-s0+28), but do not prove transport or success semantics',
   'Four address candidates do not prove callback invocation/callability or establish a prototype',
   'Capture is partial:173 valid candidates and four quarantines; none is certified compiled/deployed/hardware working by this review'],
  safety=dict(original_BIN_canonical_or_new_data_payload_read=False,compiler_or_linker_invoked=False,target_executed=False,
   emulation=False,network=False,hardware=False,product_parentstage_oldseal_modified=False))
 p=OWN/'evidence.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(p),bytes=p.stat().st_size,sha256=sha(p),stats=stats)))
def seal():
 names=['analyze.py','evidence.json','README.md'];assert set(x.name for x in OWN.iterdir())==set(names)
 r=json.loads((OWN/'evidence.json').read_text());assert r['passed']and not r['target_ready']and not r['findings']
 for p,h in r['source_guards'].items():assert sha(p)==h,(p,'drift')
 sg=r['scope_prefix_guard']
 with pathlib.Path(sg['path']).open('rb')as f:assert hashlib.sha256(f.read(sg['selected_prefix_bytes'])).hexdigest()==sg['sha256']
 out=dict(schema='R75-independent-seed-final-audit',passed=True,sealed=True,findings=[],target_ready=False,scope=r['scope'],stats=r['stats'],
  source_guards=r['source_guards'],scope_prefix_guard=sg,members=[dict(file=n,path=str(OWN/n),bytes=(OWN/n).stat().st_size,sha256=sha(OWN/n))for n in names],
  limitations=r['known_vs_unknown'],safety=r['safety'],non_build_files=4,seal_policy='Immediate readback then stop directory writes')
 p=OWN/'final-audit.json';assert not p.exists();p.write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 assert json.loads(p.read_text())==out and all(sha(x['path'])==x['sha256']for x in out['members'])
 print(json.dumps(dict(sealed=True,target_ready=False,path=str(p),bytes=p.stat().st_size,sha256=sha(p),files=4)))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--seal',action='store_true');a=ap.parse_args();seal()if a.seal else analyze()
