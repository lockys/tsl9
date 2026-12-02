"""R66 ELF metadata-only placement audit. No compiler/linker/original reads.
All historical input references are absolute guarded paths, not fragile links.
"""
import collections,hashlib,json,pathlib,struct
OWN=pathlib.Path(__file__).resolve().parent
WORKSPACE=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
R65=WORKSPACE/'apk-analysis/tsl9-function-hardware/sixty-fifth-round'
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
GUARDS={}

def sha(path):
 h=hashlib.sha256()
 with pathlib.Path(path).open('rb')as f:
  for part in iter(lambda:f.read(1048576),b''):h.update(part)
 return h.hexdigest()

def pin(path,expected=None):
 p=pathlib.Path(path);v=sha(p)
 if expected is not None:assert v==expected,(str(p),v,expected)
 GUARDS[str(p)]=v;return p

def z(data,start):return data[start:data.index(0,start)].decode('utf-8')

def elf(path):
 raw=pathlib.Path(path).read_bytes();assert raw[:6]==b'\x7fELF\x01\x01'
 h=struct.unpack_from('<HHIIIIIHHHHHH',raw,16)
 assert(h[0],h[1])==(1,243)and h[10]==40
 sh=[struct.unpack_from('<IIIIIIIIII',raw,h[5]+i*h[10])for i in range(h[11])]
 s=sh[h[12]];strings=raw[s[4]:s[4]+s[5]];sections=[]
 for i,v in enumerate(sh):
  sections.append(dict(index=i,name=z(strings,v[0]),type=v[1],flags=v[2],address=v[3],
   offset=v[4],bytes=v[5],link=v[6],info=v[7],alignment=v[8],entry_bytes=v[9]))
 symbols=[];relocs=[]
 for s in sections:
  if s['type']==2:
   t=sections[s['link']];names=raw[t['offset']:t['offset']+t['bytes']]
   assert s['entry_bytes']==16
   for i,pos in enumerate(range(s['offset'],s['offset']+s['bytes'],16)):
    n,v,size,info,other,ndx=struct.unpack_from('<IIIBBH',raw,pos)
    symbols.append(dict(index=i,name=z(names,n),value=v,bytes=size,binding=info>>4,
     type=info&15,visibility=other&3,section=ndx))
 for s in sections:
  if s['type']in(4,9):
   assert s['type']==4 and s['entry_bytes']==12
   for pos in range(s['offset'],s['offset']+s['bytes'],12):
    off,info,add=struct.unpack_from('<IIi',raw,pos)
    relocs.append(dict(section=s['info'],offset=off,type=info&255,symbol=info>>8,addend=add))
 return raw,sections,symbols,relocs

def inspect(record,atlas):
 p=pin(record['object'],record['object_sha256']);raw,sections,symbols,relocs=elf(p)
 assert len(raw)==record['object_bytes']and len(relocs)==record['relocations']==1818
 byname={s['name']:s for s in symbols if s['name']}
 funcs=[s for s in symbols if s['type']==2 and s['section']and s['bytes']]
 physical=collections.defaultdict(list)
 for f in funcs:physical[(f['section'],f['value'],f['bytes'])].append(f)
 assert len(funcs)==321 and len(physical)==278
 exports=[s for s in symbols if s['name']and s['section']and s['binding']==1 and s['visibility']==0]
 hidden=[s for s in symbols if s['name']and s['section']and s['binding']==1 and s['visibility']==2]
 undef=[s['name']for s in symbols if s['name']and not s['section']]
 assert len(exports)==67 and len(hidden)==43 and len(undef)==221
 assert set(undef)==set(record['undefined_symbols'])and set(s['name']for s in exports)==set(record['exports'])
 rows=[];keys={};groups=collections.defaultdict(list)
 for a in atlas['rows']:
  f=byname[a['name']];s=sections[f['section']]
  assert(f['type'],f['bytes'],s['name'])==(2,a['bytes'],a['section'])
  key=(f['section'],f['value'],f['bytes']);assert key not in keys;keys[key]=a['name']
  assert s['flags']&6==6 and f['value']+f['bytes']<=s['bytes']
  native=raw[s['offset']+f['value']:s['offset']+f['value']+f['bytes']]
  q=dict(name=a['name'],original_va=a['original_va'],bytes=a['bytes'],section=s['name'],
   section_index=s['index'],symbol_offset=f['value'],required_section_VMA=a['original_va']-f['value'],
   input_section_bytes=s['bytes'],input_alignment=s['alignment'],code_sha256=hashlib.sha256(native).hexdigest(),
   binding=f['binding'],visibility=f['visibility'],alias_names=sorted(x['name']for x in physical[key]if x['name']!=a['name']))
  rows.append(q);groups[s['index']].append(q)
 assert set(keys)==set(physical)
 plans=[];contradictions=[];padding=[]
 for ndx,body in sorted(groups.items()):
  s=sections[ndx];body=sorted(body,key=lambda q:q['symbol_offset']);base={q['required_section_VMA']for q in body}
  covered=[];cursor=0
  for q in body:
   assert q['symbol_offset']>=cursor
   if q['symbol_offset']>cursor:covered.append(dict(start=cursor,end_exclusive=q['symbol_offset']))
   cursor=q['symbol_offset']+q['bytes']
  if cursor<s['bytes']:covered.append(dict(start=cursor,end_exclusive=s['bytes']))
  if covered:padding.append(dict(section=s['name'],ranges=covered))
  possible=len(base)==1
  if not possible:contradictions.append(dict(section=s['name'],required_bases=sorted(base),
   functions=[dict(name=q['name'],original_va=q['original_va'],offset=q['symbol_offset'])for q in body]))
  else:assert next(iter(base))%max(1,s['alignment'])==0
  plans.append(dict(input_section=s['name'],input_section_bytes=s['bytes'],input_alignment=s['alignment'],
   physical_bodies=len(body),body_names=[q['name']for q in body],input_offsets=[q['symbol_offset']for q in body],
   exact_single_section_placement_possible=possible,required_section_VMA=next(iter(base))if possible else None,
   proposed_output_section='.tsl9.code.'+format(min(q['original_va']for q in body),'08x')if possible else None,
   KEEP_required=True,symbol_assertions=[dict(name=q['name'],expected_original_va=q['original_va'],
    input_offset=q['symbol_offset'],bytes=q['bytes'])for q in body],padding_ranges=covered))
 exec_sections=[s for s in sections if s['bytes']and s['flags']&6==6]
 assert {s['index']for s in exec_sections}==set(groups)
 ordered=sorted(rows,key=lambda q:q['original_va']);holes=[]
 for left,right in zip(ordered,ordered[1:]):
  end=left['original_va']+left['bytes'];assert end<=right['original_va']
  if end<right['original_va']:holes.append(dict(start=end,end_exclusive=right['original_va'],bytes=right['original_va']-end))
 alias=[]
 for f in hidden:
  key=(f['section'],f['value'],f['bytes']);assert key in keys and f['type']==2
  root=next(q for q in rows if q['name']==keys[key])
  alias.append(dict(name=f['name'],physical_owner=root['name'],section=root['section'],input_offset=f['value'],
   bytes=f['bytes'],original_va=root['original_va'],binding=f['binding'],visibility=f['visibility']))
 assert len(alias)==43
 return dict(object=str(p),object_sha256=GUARDS[str(p)],object_bytes=len(raw),ELF_type='ET_REL',
  physical_entries=len(rows),function_names=len(funcs),exports=sorted(exports,key=lambda q:q['name']),
  hidden_aliases=sorted(alias,key=lambda q:q['name']),undefined_names=sorted(undef),relocations=len(relocs),
  relocation_types=dict(sorted(collections.Counter(r['type']for r in relocs).items())),
  code_sections=len(exec_sections),rows=rows,section_plans=plans,section_placement_contradictions=contradictions,
  section_padding=padding,code_overlap_count=0,original_code_holes=holes,
  literal_image_or_final_relocation_proof=False),plans

def main():
 pin(__file__)
 atlaspath=pin(R65/'original-code-atlas.json','82aa2818db9acdde2b94534ae551c8674b0a715995516a435e730ba304311f97')
 atlas=json.loads(atlaspath.read_text('utf-8'));assert atlas['passed']and len(atlas['rows'])==atlas['physical_entries']==278
 mp=pin(PRODUCT/'export-manifest.json','5de9d7a75fd8d18293eaff79809d02842aa0cf3a669ba507a48a2937abc7bdba')
 manifest=json.loads(mp.read_text('utf-8'));assert(manifest['round'],len(manifest['files']),manifest['source_model_inputs'])==(65,367,249)
 members={x['file']:x for x in manifest['files']};runs=[];not_read=[]
 for receipt in('platform-c.json','platform-cpp.json'):
  rp=pin(R65/receipt);r=json.loads(rp.read_text('utf-8'));assert r['passed']
  for source,h in r['source_sha256'].items():
   p=pathlib.Path(source)
   if p.suffix=='.bin':
    not_read.append(dict(path=str(p),retained_expected_sha256=h,read_or_hashed_this_round=False,
     reason='R66 forbids original firmware reads, including a new whole-file identity pass'))
    continue
   assert p.suffix in('.c','.h','.ps1');pin(p,h)
   marker='model-root/experiments/tsl9-contract-model/'
   normalized=p.as_posix();assert marker in normalized
   rel=normalized.split(marker,1)[1];current='experiments/tsl9-contract-model/'+rel
   assert members[current]['sha256']==h;pin(PRODUCT/current,h)
  run,plans=inspect(r,atlas);assert run['object_sha256']==atlas['platform_sha256'];run['receipt_path']=str(rp);runs.append(run)
 assert runs[0]['rows']==runs[1]['rows']and runs[0]['section_plans']==runs[1]['section_plans']
 assert runs[0]['hidden_aliases']==runs[1]['hidden_aliases']and runs[0]['undefined_names']==runs[1]['undefined_names']
 contradictions=runs[0]['section_placement_contradictions']
 assert len(contradictions)==1 and contradictions[0]['section']=='.text'
 assert contradictions[0]['required_bases']==[0x8294,0x14aee]
 reset=[q for q in runs[0]['rows']if 0x183fe<=q['original_va']<0x18492]
 assert[(q['original_va'],q['bytes'])for q in reset]==[(0x183fe,138),(0x18488,4),(0x1848c,4),(0x18490,2)]
 assert sum(q['bytes']for q in reset)==148 and all(q['symbol_offset']==0 for q in reset)
 assert all(sha(p)==h for p,h in GUARDS.items())
 result=dict(schema='R66-independent-code-layout-evidence',passed=True,
  product_identity=dict(round=65,files=367,model_inputs=249,manifest_sha256=GUARDS[str(mp)]),
  source_sha256=GUARDS,atlas_path=str(atlaspath),atlas_sha256=GUARDS[str(atlaspath)],runs=runs,
  reset_composite=reset,existing_single_section_mapping_feasible=False,
  blocker='Two physically distinct .text bodies demand incompatible section VMAs; source section split needed',
  historical_original_inputs_not_read=not_read,original_raw_or_canonical_or_data_or_ROM_read=False,
  compiled=False,linker_invoked=False,target_executed=False,emulated=False,network=False,hardware=False,
  product_or_parentstage_or_oldseal_or_helper_modified=False)
 constraints=dict(schema='R66-independent-link-placement-constraints',source_atlas_sha256=GUARDS[str(atlaspath)],
  current_platform_sha256=runs[0]['object_sha256'],current_mapping_blocked=True,
  required_source_splits=[dict(symbol='tsl9_dispatch_mode_8294',old_section='.text',old_offset=0,
    proposed_new_input_section='.text.tsl9_dispatch_mode_8294',original_va=0x8294,bytes=10),
   dict(symbol='tsl9_runtime_unported_14af8',old_section='.text',old_offset=10,
    proposed_new_input_section='.text.tsl9_runtime_unported_14af8',original_va=0x14af8,bytes=1878)],
  existing_input_section_plans=plans,reset_composite_expected=[dict(symbol=q['name'],original_va=q['original_va'],bytes=q['bytes'])for q in reset],
  preserve=dict(exports=[s['name']for s in runs[0]['exports']],hidden_aliases=runs[0]['hidden_aliases'],
   undefined_names=runs[0]['undefined_names'],relocation_count=1818,physical_entries=278,function_names=321),
  output_symbol_formula='For ET_REL, section.sh_addr + symbol.st_value must equal original VA; st_value alone is a section offset',
  partial_stage_only=True,final_relocated_instruction_or_Binary_or_device_proof=False,
  holes_are_unknown_not_zero_fill=True,source_split_requires_fresh_parent_native_and_atlas_section_binding=True)
 out=OWN/'layout-evidence.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 cp=OWN/'placement-constraints.json';cp.write_text(json.dumps(constraints,separators=(',',':'))+'\n',encoding='utf-8')
 first=runs[0]
 print(json.dumps(dict(passed=True,evidence_bytes=out.stat().st_size,evidence_sha256=sha(out),
  constraints_bytes=cp.stat().st_size,constraints_sha256=sha(cp),physical=278,FUNC_names=321,
  code_sections=first['code_sections'],multi_body_sections=len(contradictions),
  padding_sections=len(first['section_padding']),holes=len(first['original_code_holes']),
  exports=67,hidden=43,UND=221,relocations=1818,relocation_types=first['relocation_types'])))

if __name__=='__main__':main()
