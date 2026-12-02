"""R69 retained ELF/relocation startup frontier. No original-image reads.

Only ELF metadata, retained initializer order and receipt pair records are used.
The few instruction bits examined belong to already-built ELF call sites and
only distinguish rd/width. No target, compiler, linker or old producer is run.
"""
import collections,hashlib,json,pathlib,runpy,struct,sys
OWN=pathlib.Path(__file__).resolve().parent
W=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
S=W/'apk-analysis/tsl9-function-hardware/sixty-eighth-round'
D=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
F=D/'analysis/round64/independent-startup-frontier'
GUARDS={}

def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h)
 GUARDS[str(p)]=h;return p
def read(p,expected=None):return json.loads(pin(p,expected).read_text('utf-8-sig'))

def main():
 pin(__file__);pin(sys.executable)
 for p in(W/'exports/re-tsl9-r68/audit-native.py',W/'exports/re-tsl9-r56/audit-native.py'):pin(p)
 U=runpy.run_path(str(W/'exports/re-tsl9-r68/audit-native.py'));ELF=U['ELF']
 manifest=read(D/'export-manifest.json','0e93499f6914548845ea72c443f6161003236d0e7ffa97170add6a0911e354ad')
 assert(manifest['round'],len(manifest['files']),manifest['source_model_inputs'])==(68,386,259)
 verification=read(D/'verification-local.json','0ba4e3341d29db45ee8999bdb120f44bba2dcebf8cc1534b02e5748b853e5058')
 assert verification['passed']and verification['product_manifest_sha256']==GUARDS[str(D/'export-manifest.json')]
 old=read(F/'startup-frontier.json');olddeps=read(F/'dependency-evidence.json');read(F/'final-audit.json');pin(F/'README.md')
 contract=read(S/'model-root/experiments/tsl9-contract-model/layout/known-runtime-layout.json')
 assert read(D/'experiments/tsl9-contract-model/layout/known-runtime-layout.json')==contract
 rows=[r for g in contract['groups']if g['kind']=='code'for r in g['members']]
 by={r['original_va']:r for r in rows};assert len(by)==len(rows)==283
 oldroles={r['symbol']:r['role']for r in olddeps['symbols']}
 def owner(pc):
  q=[r for r in rows if r['original_va']<=pc<r['original_va']+r['bytes']]
  assert len(q)<=1
  return q[0]['original_va']if q else None
 def pairs(receipt):
  out={}
  for key,rs in receipt.items():
   if not(key.endswith('_bodies')and isinstance(rs,list)):continue
   for j,r in enumerate(rs):
    if not isinstance(r,dict)or'original_va'not in r:continue
    for k,pair in enumerate(r.get('pc_relative_pairs',[])):
     hi=r['original_va']+pair['hi_offset']
     q=dict(hi_pc=hi,lo_pc=r['original_va']+pair['lo_offset'],symbol=pair['symbol'],addend=pair.get('addend',0),
      original_numeric_target=pair['original_target'],receipt_pointer=f'/{key}/{j}/pc_relative_pairs/{k}')
     if hi in out:assert out[hi]==q
     out[hi]=q
  return out
 def parse(receipt,layout_receipt):
  assert receipt['passed']and layout_receipt['passed']and not receipt['linked_image']and not receipt['native_bin']
  p=pin(receipt['object'],receipt['object_sha256']);e=ELF(p)
  le=ELF(pin(layout_receipt['object'],layout_receipt['object_sha256']))
  assert len(e.physical)==len(le.physical)==283 and len(e.functions)==len(le.functions)==327
  assert len(receipt['components'])==34 and len(receipt['undefined_symbols'])==219
  assert receipt['relocations']==1824
  maps=[]
  for obj,output in((e,False),(le,True)):
   m=U['code_map'](obj,rows)
   for g in contract['groups']:
    if g['kind']=='readonly':
     r=g['members'][0];idx=obj.section_names.index(g['output_section']if output else r['input_section'])
     m[idx]=[(0,r['bytes'],r['original_va'])]
   rr=U['relocs'](obj,m);assert len(rr)==1824;maps.append(rr)
  assert maps[0]==maps[1]
  und=sorted(s['name']for s in e.symbols if not s['index']and s['name'])
  assert und==sorted(receipt['undefined_symbols'])and len(und)==219
  ro_bytes=sum(s[5]for s in e.sections if s[2]&2 and not s[2]&5)
  assert ro_bytes==1441
  adj=collections.defaultdict(list);direct_all=[]
  for pc,t,target in maps[0]:
   if t not in(17,45,19):continue
   base=owner(pc);assert base is not None
   r=by[base];f=e.named(r['name']);sec=e.sections[f['index']]
   off=sec[4]+f['value']+pc-base
   if t==17:
    w=struct.unpack_from('<I',e.raw,off)[0];assert w&127==111;rd=(w>>7)&31;width=4
   elif t==45:
    h=struct.unpack_from('<H',e.raw,off)[0];assert h&3==1 and h>>13 in(1,5);rd=1 if h>>13==1 else 0;width=2
   else:raise AssertionError('Unexpected CALL_PLT requires a separately justified two-instruction schema')
   q=dict(owner_va=base,owner=by[base]['name'],pc=pc,relocation_type=t,rd=rd,bytes=width,target=list(target))
   direct_all.append(q)
   if target[0]=='D'and base<=target[1]<base+r['bytes']:continue
   if target[0]=='D':assert target[1]in by,(hex(pc),target)
   adj[base].append(q)
  def closure(root):
   paths={};todo=[(root,[])]
   while todo:
    a,path=todo.pop()
    if a in paths:continue
    paths[a]=path
    for q in sorted(adj[a],key=lambda x:x['pc'],reverse=True):
     if q['target'][0]=='D':todo.append((q['target'][1],path+[q['pc']]))
   return paths
  paths=closure(0x922e);edges=[q for a in sorted(paths)for q in adj[a]]
  trueund=[q for q in edges if q['target'][0]=='U']
  refs=[];pm=pairs(receipt)
  for pc,t,target in maps[0]:
   base=owner(pc)
   if base not in paths or target[0]!='U'or t in(17,45,19):continue
   assert t==23 and pc in pm
   pair=pm[pc];assert(pair['symbol'],pair['addend'])==(target[1],target[2])
   refs.append(dict(owner_va=base,owner=by[base]['name'],pc=pc,relocation_type=t,symbol=target[1],addend=target[2],
    retained_R64_role=oldroles.get(target[1],'not classified in retained R64'),**{k:v for k,v in pair.items()if k not in('symbol','addend')}))
  init=sorted(adj[0x922e],key=lambda q:q['pc']);assert len(init)==15
  ordinal=[]
  for i,(q,prior)in enumerate(zip(init,old['ordered_init_edges']),1):
   assert(q['pc'],q['target'],q['bytes'],q['relocation_type'])==(int(prior['pc'],16),['D',int(prior['target'],16)],prior['bytes'],prior['relocation_type'])
   reach=closure(q['target'][1]);rs=[r for r in refs if r['owner_va']in reach]
   ordinal.append(dict(ordinal=i,**q,defined=True,closure_physical_bodies=len(reach),
    transitive_direct_UND=[x for a in reach for x in adj[a]if x['target'][0]=='U'],
    address_UND_symbols=sorted({r['symbol']for r in rs}),address_UND_sites=len(rs),
    address_reference_evidence=rs))
  assert len(paths)==120 and len(edges)==159 and not trueund
  assert next(q['ordinal']for q in ordinal if q['address_UND_symbols'])==5
  earliest=min((r for r in ordinal[4]['address_reference_evidence']if r['owner_va']==0x12fdc),key=lambda q:q['pc'])
  assert(earliest['pc'],earliest['symbol'])==(0x12ff2,'__tsl9_settings_c298')
  reset_refs=[q for q in direct_all if q['owner_va']==0x183fe and q['target'][0]=='U']
  assert len(reset_refs)==1 and(reset_refs[0]['pc'],reset_refs[0]['rd'],reset_refs[0]['target'])==(0x18484,0,['U','__tsl9_rom_entry',0])
  reset_pairs=[dict(owner_va=0x183fe,**r)for r in pm.values()if 0x183fe<=r['hi_pc']<0x18488 and r['symbol']in und]
  assert {r['symbol']for r in reset_pairs}=={'__tsl9_data_start','__tsl9_stack_top','__tsl9_data_load','__tsl9_bss_end'}
  return dict(physical=283,FUNC_names=327,components=34,UND=219,relocations=1824,readonly_bytes=1441,
   platform_object=dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p)),layout_object=dict(path=str(le.path),bytes=le.path.stat().st_size,sha256=sha(le.path)),
   closure_physical_bodies=120,closure_cross_function_direct_sites=159,direct_UND=trueund,
   reachable_nodes=[dict(original_va=a,name=by[a]['name'],bytes=by[a]['bytes'],witness_direct_site_path=paths[a])for a in sorted(paths)],
   direct_edges=edges,ordered_init=ordinal,address_UND_sites=refs,address_UND_symbols=sorted({r['symbol']for r in refs}),
   earliest_linker_visible_address_UND=earliest,pre_runtime_direct_UND=reset_refs,reset_address_UND=reset_pairs,
   pair_or_direct_normalization_equal_in_platform_and_layout=True)
 allresults=[]
 for lang in('c','cpp'):
  p=read(S/f'platform-{lang}.json');l=read(S/f'layout-green-{lang}.json')
  result=parse(p,l);result['language']=lang;allresults.append(result)
 a,b=allresults
 for k in a:
  if k not in('language','platform_object','layout_object'):assert a[k]==b[k],k
 assert all(sha(p)==h for p,h in GUARDS.items())
 evidence=dict(schema='R69-retained-ordered-initializer-frontier',passed=True,
  baseline=dict(round=68,files=386,model_inputs=259,manifest_sha256=GUARDS[str(D/'export-manifest.json')],verification_sha256=GUARDS[str(D/'verification-local.json')]),
  sources_sha256=GUARDS,source_kind='retained ELF/relocation/layout/receipt metadata and R64 order; no original-code reads',
  languages=allresults,R64_historical_direct_frontier_now_defined=['tsl9_runtime_unported_18caa','tsl9_runtime_unported_935c'],
  metadata_query_correction=dict(initial_issue='RO relocation sites passed to a code-only owner assertion in an exploratory in-memory query',
   correction='code owner returns None for non-code sites; filter these before traversing code graph',
   source_or_producer_modified=False,initial_query_wrote_files=False),
  interpretation_limits=['direct-call graph is a static returning-call overapproximation, not execution or boot success',
   'MMIO/ROM/GPRAM indirect effects and waits are outside this graph, even where no ELF UND occurs',
   'ordinal order is retained straight-line initializer order; within a callee PC order is not a complete dynamic order',
   'no target of an address-only reference was followed as an edge',
   'a function-typed address is still not proved to be called or have an ABI',
   'lowest original PC of an address relocation is not a proved earliest real memory operation',
   'original numeric address and minimum observed addend do not establish allocation/extent/provider contents'],
  safety=dict(new_original_BIN_or_canonical_or_data_read=False,target_or_reconstructed_target_executed=False,emulated=False,
   compiled=False,linked=False,network=False,hardware=False,product_parentstage_oldseal_or_helper_modified=False))
 out=OWN/'startup-frontier.json';assert not out.exists();out.write_text(json.dumps(evidence,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(out),sha256=sha(out),bytes=out.stat().st_size,
  closure_bodies=120,direct_sites=159,direct_UND=0,address_UND_symbols=len(a['address_UND_symbols']),address_UND_sites=len(a['address_UND_sites']),earliest_address_ordinal=5)))

if __name__=='__main__':main()
