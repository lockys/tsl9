"""R56 existing-ELF/source-only link readiness inventory. No compiler, target, BIN, network or destination build."""
import ast,collections,hashlib,json,pathlib,re,struct
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';R55=FH/'fifty-fifth-round/independent-service-events-link';FINAL=R55/'final-audit.json';PROOF=R55/'platform-evidence.json';SNAP=R55/'platform-baseline-manifest.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9');MANIFEST=PRODUCT/'export-manifest.json';VERIFICATION=PRODUCT/'verification-local.json';HELPER=FH/'thirty-third-round/independent-native/audit.py';HPIN=FH/'thirty-third-round/independent-native/final-evidence.json';STAGE=FH/'fifty-fifth-round/platform-stage-c.json'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for q in iter(lambda:f.read(65536),b''):h.update(q)
 return h.hexdigest()
def safe_existing_elf(p):
 p=p.resolve();assert p.is_relative_to(ROOT) and not p.is_relative_to(PRODUCT);return p
assert sha(FINAL)=='eaa64bee46edca74cbf208049844c86e6fcb7c27e477025f1562efae68859d8b'
sealed=json.loads(FINAL.read_text('utf-8'));assert sha(PROOF)==next(x['sha256'] for x in sealed['package_files_excluding_generated_native_and_this_receipt'] if x['path']=='platform-evidence.json')
prior=json.loads(PROOF.read_text('utf-8'));assert sha(HELPER)==json.loads(HPIN.read_text('utf-8'))['source_sha256'][str(HELPER)]
ds=[x for x in ast.parse(HELPER.read_text('utf-8')).body if isinstance(x,ast.FunctionDef) and x.name in ('cstr','elf','sym')];exec(compile(ast.Module(body=ds,type_ignores=[]),str(HELPER),'exec'),globals())
assert sha(STAGE)==next(x['receipt_sha256'] for x in sealed['main_receipt_agreement'] if x['kind']=='platform' and x['language']=='c')
inputs=[FINAL,PROOF,SNAP,MANIFEST,VERIFICATION,HELPER,HPIN,STAGE,pathlib.Path(__file__).resolve()];manifest=json.loads(MANIFEST.read_text('utf-8'));assert manifest['round']==55 and len(manifest['files'])==310 and manifest['source_model_inputs']==221 and sha(MANIFEST)=='1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5';assert sha(VERIFICATION)=='f43cc57ba317264d1b04c9c1d48a5525131b97e876599eeb7083057274f90ba2'
sourceproof=[];texts={};model=FH/'fifty-fifth-round/model-root/experiments/tsl9-contract-model'
for item in json.loads(SNAP.read_text('utf-8'))['files']:
 source=pathlib.Path(item['source']);copy=pathlib.Path(item['copy']);rel=source.relative_to(model);p=PRODUCT/'experiments/tsl9-contract-model'/rel;assert 'build' not in rel.parts and sha(p)==sha(copy)==item['sha256'];inputs.append(p);sourceproof.append({'path':str(p),'sha256':item['sha256'],'bytes':p.stat().st_size})
 if p.suffix=='.c':texts[p.stem]={'path':str(p),'lines':p.read_text('utf-8').splitlines()}
before={str(p):sha(p) for p in inputs};meta=json.loads(STAGE.read_text('utf-8'));origins=collections.defaultdict(set);origins_proof=collections.defaultdict(list)
def walk(x):
 if isinstance(x,dict):
  if isinstance(x.get('symbol'),str) and isinstance(x.get('original_target'),int):
   value=x['original_target']-x.get('addend',0);origins[x['symbol']].add(value);origins_proof[x['symbol']].append({k:x[k] for k in ('symbol','original_target','addend','offset','hi_offset','lo_offset','relocation_type','hi_type','lo_type') if k in x})
  for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(meta)
LINKER={'__tsl9_data_load','__tsl9_data_start','__tsl9_data_end','__tsl9_bss_start','__tsl9_bss_end','__tsl9_rom_entry'}
OPAQUE={'tsl9_dispatch_reference_1051c','tsl9_control_reference_1041a','tsl9_mode_reference_104ae','tsl9_mode_reference_199fc'}
EXCLUDED={'tsl9_runtime_unported_935c','tsl9_runtime_unported_19736','tsl9_runtime_unported_87c4','tsl9_runtime_unported_85e2','tsl9_runtime_unported_16c6c','tsl9_runtime_unported_13b5c','tsl9_runtime_unported_170e2','tsl9_runtime_unported_11844'}
runs=[];all_entries=None;origin_conflicts={};artifacts=[]
for run in prior['runs']:
 o=elf(safe_existing_elf(pathlib.Path(run['platform']['path'])));assert o['sha256']==run['platform']['sha256'] and len(o['undefined'])==120 and len(o['relocations'])==878;artifacts.append({'path':o['path'],'sha256':o['sha256'],'bytes':o['bytes']})
 symbol_components={}
 for item in run['objects']:
  p=safe_existing_elf(pathlib.Path(item['path']));assert sha(p)==item['sha256'];raw=elf(p);component=p.stem;artifacts.append({'path':str(p),'sha256':item['sha256'],'bytes':p.stat().st_size})
  for s in raw['symbols']:
   if s['type']==2 and s['size']:symbol_components[s['name']]=component
 functions=[s for s in o['symbols'] if s['type']==2 and s['size']];grouped=collections.defaultdict(list)
 for s in functions:grouped[(s['section'],s['value'],s['size'])].append(s)
 canonical={key:sorted(ss,key=lambda s:(s['bind']!=0,s['name'].startswith('tsl9_internal_'),s['name']))[0] for key,ss in grouped.items()}
 def owner(r):
  hits=[(key,s) for key,s in canonical.items() if key[0]==r['section'] and key[1]<=r['offset']<key[1]+key[2]];assert len(hits)<=1
  return hits[0][1] if hits else None
 def site(r):
  s=owner(r);component=symbol_components[s['name']] if s else None;return {'caller':s['name'] if s else None,'caller_bytes':s['size'] if s else None,'offset_in_caller':r['offset']-s['value'] if s else None,'section':o['sections'][r['section']]['name'],'offset':r['offset'],'type':r['type'],'symbol':r['symbol'],'addend':r['addend'],'source':texts[component]['path'] if component else None,'component':component,'defined':r['defined']}
 entries=[]
 for name in sorted(o['undefined']):
  rr=[r for r in o['relocations'] if r['symbol']==name and not r['defined']];assert rr;types=collections.Counter(r['type'] for r in rr);direct=any(t in types for t in (17,18,19,45));address=23 in types or 1 in types;assert all(t in (1,17,18,19,23,45) for t in types)
  if name in LINKER:category='linker_contract'
  elif name in OPAQUE:category='opaque_address_contract';assert not direct
  elif name.startswith('__tsl9_'):category='original_numeric_data_identity';assert not direct
  elif direct and address:category='unreconstructed_code_direct_and_address'
  elif direct:category='unreconstructed_direct_code'
  else:category='unreconstructed_addressed_entry';assert address
  candidates=sorted(origins.get(name,set()))
  if len(candidates)>1:origin_conflicts[name]=candidates
  sources=[]
  for component in sorted({symbol_components[owner(r)['name']] for r in rr if owner(r)}):
   text=texts[component];lines=[{'line':i,'text':l.strip()} for i,l in enumerate(text['lines'],1) if name in l and l.lstrip().startswith('"')];assert lines
   sources.append({'path':text['path'],'component':component,'asm_lines':lines})
  data_subtype=None
  if category=='original_numeric_data_identity':
   data_subtype='original_0x2000_state_address' if candidates and all(0x20000000<=v<0x30000000 for v in candidates) else 'original_data_or_table_address'
  entries.append({'symbol':name,'category':category,'data_subtype':data_subtype,'direct_reference':direct,'address_reference':address,'references':len(rr),'unique_callers':len({owner(r)['name'] for r in rr if owner(r)}),'relocation_types':dict(types),'original_base_candidates':[hex(v) for v in candidates],'origin_metadata_consistent':len(candidates)<=1,'origin_metadata':origins_proof.get(name,[]),'HI_addends_observed':sorted({r['addend'] for r in rr if r['type']==23}),'protected_or_previously_deferred_body':name in EXCLUDED,'content_or_body_inspected':False,'allocated_native_storage':False,'sites':[site(r) for r in rr],'source_evidence':sources,'next_requirement':'final loader/ROM binding with authoritative evidence' if category=='linker_contract' else 'preserve exact numeric identity; prove extent/lifetime/initialization before allocation' if category=='original_numeric_data_identity' else 'retain address-only contract; do not invent role or contents' if category=='opaque_address_contract' else 'bounded full-body/ABI evidence in a later admitted scope; no dummy target'})
 edges=[];fnrefs=collections.defaultdict(list)
 for r in o['relocations']:
  s=owner(r)
  if not s:continue
  fnrefs[s['name']].append(r)
  if r['type'] not in (17,18,19,45):continue
  target=None
  if r['defined']:
   hits=[x for key,x in canonical.items() if key[0]==r['symbol_section'] and key[1]==r['symbol_value']+r['addend']];assert len(hits)==1;target=hits[0]['name']
  edges.append({'caller':s['name'],'target':target or r['symbol'],'defined':r['defined'],'type':r['type'],'offset_in_caller':r['offset']-s['value']})
 def reach(root):
  pending=[root];seen=set();unknown=set();data=set()
  while pending:
   n=pending.pop()
   if n in seen:continue
   seen.add(n)
   for e in edges:
    if e['caller']!=n:continue
    if e['defined']:pending.append(e['target'])
    else:unknown.add(e['target'])
   for r in fnrefs[n]:
    if not r['defined'] and r['type'] not in (17,18,19,45):data.add(r['symbol'])
  return {'root':root,'defined_directly_reachable':sorted(seen),'unresolved_direct_callees':sorted(unknown),'unresolved_address_or_data':sorted(data),'indirect_calls_excluded_from_graph':True}
 # Same-section local call resolution can remove a relocation. Decode only the
 # already authored native clock shim, never original BIN instructions.
 shim=sym(o,'sc_native_init');core=sym(o,'tsl9_sc_native_core');assert shim['section']==core['section'];section=o['sections'][shim['section']]
 with pathlib.Path(o['path']).open('rb') as f:f.seek(section['offset']+shim['value']);shim_bytes=f.read(shim['size'])
 clock_calls=[];pos=0
 while pos<len(shim_bytes):
  half=int.from_bytes(shim_bytes[pos:pos+2],'little');width=2 if half&3!=3 else 4
  if width==4 and pos+8<=len(shim_bytes):
   h,l=struct.unpack_from('<II',shim_bytes,pos)
   if h&127==0x17 and l&127==0x67 and (l>>7)&31==1 and (h>>7)&31==(l>>15)&31:
    upper=h&0xfffff000;upper-=1<<32 if upper&0x80000000 else 0;low=l>>20;low-=4096 if low&2048 else 0;target=(shim['value']+pos+upper+low)&0xffffffff
    if target==core['value']:clock_calls.append({'caller':shim['name'],'target':core['name'],'defined':True,'type':'resolved_same_section_AUIPC_JALR','offset_in_caller':pos,'bytes':8,'native_call_hex':shim_bytes[pos:pos+8].hex(),'no_remaining_relocation':not any(r['section']==shim['section'] and shim['value']+pos<=r['offset']<shim['value']+pos+8 for r in o['relocations'])})
  pos+=width
 assert len(clock_calls)==1 and clock_calls[0]['no_remaining_relocation'];edges.extend(clock_calls)
 roots=[reach(x) for x in ('tsl9_image_entry','tsl9_reset_entry','__tsl9_runtime_entry','tsl9_entry_init_922e','tsl9_entry_main_8180')]
 init=[e for e in edges if e['caller']=='tsl9_entry_init_922e'];assert len(init)==15 and all(e['defined'] for e in init)
 vector=sym(o,'__tsl9_vector_table');vr=[r for r in o['relocations'] if r['section']==vector['section'] and vector['value']<=r['offset']<vector['value']+vector['size']];assert vector['size']==328 and len(vr)==62 and all(r['type']==1 and r['defined'] for r in vr)
 backend=[s for s in o['symbols'] if s['type']==1 and s['size']==12];assert len(backend)==1;backend=backend[0];br=[r for r in o['relocations'] if r['section']==backend['section'] and backend['value']<=r['offset']<backend['value']+12];assert len(br)==2 and all(r['type']==1 and r['defined'] for r in br)
 simple=[{k:e[k] for k in ('symbol','category','data_subtype','references','unique_callers','relocation_types','original_base_candidates','HI_addends_observed')} for e in entries]
 if all_entries is None:all_entries=entries;reference=simple
 else:assert simple==reference
 runs.append({'language':run['language'],'path':o['path'],'sha256':o['sha256'],'bytes':o['bytes'],'undefined_count':len(entries),'relocations':len(o['relocations']),'FUNC_names':len(functions),'distinct_function_bodies':len(canonical),'public':53,'hidden':26,'readonly_bytes':441,'vector_words':82,'vector_defined_references':62,'all_120_UND_referenced':True,'direct_edges':edges,'SC_static_link_closure':{'resolved_internal_call':clock_calls[0],'native_backend_symbol':backend['name'],'defined_backend_references':br,'MMIO_or_physical_clock_success_proved':False},'root_direct_reachability':roots,'initializer_direct_edges':init,'vector_and_IRQ_preservation_from_sealed_R55':{'vector':run['vector_review'],'MEPC':run['reset_MEPC_entry_proof']}})
gp=[];indirect=[]
for component,text in texts.items():
 for i,l in enumerate(text['lines'],1):
  if not l.lstrip().startswith('"'):continue
  if re.search(r'\bgp\b',l):gp.append({'source':text['path'],'component':component,'line':i,'asm':l.strip()})
  if re.search(r'"(?:jalr|jr)\b',l):indirect.append({'source':text['path'],'component':component,'line':i,'asm':l.strip()})
counts=dict(collections.Counter(e['category'] for e in all_entries));subcounts=dict(collections.Counter(e['data_subtype'] for e in all_entries if e['data_subtype']));assert len(all_entries)==120 and counts['linker_contract']==6 and counts['original_numeric_data_identity']==36 and counts['opaque_address_contract']==4 and not origin_conflicts
ranked=sorted([e for e in all_entries if e['direct_reference']],key=lambda e:(-e['unique_callers'],-e['references'],e['symbol']))
assert before=={str(p):sha(p) for p in inputs};assert all(sha(pathlib.Path(x['path']))==x['sha256'] for x in artifacts)
print(json.dumps({'schema':'R56-independent-full-link-readiness','passed':True,'source_sha256':before,'unchanged':True,'product_identity':{'round':55,'files':310,'model_inputs':221,'manifest_sha256':sha(MANIFEST),'verification_sha256':sha(VERIFICATION),'native_source_identity_files':len(sourceproof)},'source_identity':sourceproof,'artifact_identity':artifacts,'counts':counts,'data_subcounts':subcounts,'entries':all_entries,'runs':runs,'highest_direct_fanin':[{'symbol':e['symbol'],'references':e['references'],'unique_callers':e['unique_callers'],'protected_or_deferred':e['protected_or_previously_deferred_body'],'callers':sorted({s['caller'] for s in e['sites']})} for e in ranked],'GP_source_uses':gp,'explicit_indirect_source_transfers':indirect,'metadata_only':True,'new_original_body_or_data_read':False,'destination_build_accessed':False,'native_producer_rerun':False,'compiled':False,'original_executed':False,'target_executed':False,'emulated':False,'network':False,'hardware':False,'final_link_or_BIN_ready':False},separators=(',',':')))

