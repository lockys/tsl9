"""R58 bounded source-expression audit of the three critical provider cells.

This is a static expression recognizer, not an interpreter, emulator, CFG proof,
ABI proof, or execution of target code. It never reads an original BIN/data span.
The legacy expressions are reproduced independently to account for the prior
651 unresolved store sites. Added expressions retain call/control-flow caveats.
"""
import collections, hashlib, json, pathlib, re

OWN=pathlib.Path(__file__).resolve().parent
FH=OWN.parents[1]
PRIOR=FH/'fifty-seventh-round/independent-provider-witness'
MEMORY=FH/'fifty-seventh-round/independent-memory-witness'
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
MODEL=PRODUCT/'experiments/tsl9-contract-model'
MANIFEST_SHA='f62bb982ff840bfeb212910ce1dcf40ddc482df941ec219a67844cc0c0b55c45'
TEMPS={'ra',*[f't{i}' for i in range(7)],*[f'a{i}' for i in range(8)]}
REGS={'zero','gp','sp','tp',*TEMPS,*[f's{i}' for i in range(12)]}
GUARDS={}

def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h,expected)
 GUARDS[str(p)]=h;return p
def read(p,expected=None):return json.loads(pin(p,expected).read_text('utf-8'))
def number(s):
 try:return int(s,0)
 except ValueError:return None
def value(kind,n=0,line=0,calls=0,branches=0,**extra):return dict(kind=kind,value=n&0xffffffff,line=line,calls=calls,branches=branches,**extra)
def shift(v,n):return {**v,'value':(v['value']+n)&0xffffffff}
def fixed(v):return v and v['kind'] in ('constant','gp-relative','symbol-relative')
def numeric(v):
 if v is None:return None
 if v['kind']=='constant':return v['value']
 if v['kind']=='gp-relative':return (0x20004000+v['value'])&0xffffffff
 if v['kind']=='symbol-relative':return (v['original_base']+v['value'])&0xffffffff
 return None

def instructions(text):
 aliases=dict(re.findall(r'\bvoid\s+(\w+)\s*\([^;{}]*?\)\s*__asm__\("([^"\n]+)"\)',text))
 for blockno,block in enumerate(re.finditer(r'__asm__\s+volatile\s*\((.*?)\);',text,re.S)):
  defs=list(re.finditer(r'\bvoid\s+(\w+)\s*\([^;{}]*?\)\s*\{',text[:block.start()]))
  fn=defs[-1][1] if defs else 'unknown-source-function'
  rows=[]
  for lit in re.finditer(r'"(?:\\.|[^"\\])*"',block[1]):
   try:decoded=json.loads(lit[0])
   except json.JSONDecodeError:continue
   line=text.count('\n',0,block.start(1)+lit.start())+1
   for ins in decoded.splitlines():
    pc=re.search(r'# original ((?:0x)?[0-9a-fA-F]+)',ins);ins=ins.split('#',1)[0].strip()
    if ins:rows.append(dict(instruction=ins,line=line,original_pc=int(pc[1],16) if pc else None))
  yield blockno,aliases.get(fn,fn),rows

def process(rows,bases,file,fn,blockno):
 # The first environment intentionally matches the old restricted recognizer.
 old={'zero':value('constant'),'gp':value('gp-relative')}
 env={'zero':value('constant'),'gp':value('gp-relative'),'sp':value('stack-relative')}
 callno=branchno=0;lastlabel=None;stores=[];gaps=[];handoffs=[]
 for row in rows:
  ins=row['instruction'];line=row['line'];label=re.match(r'^[.\w]+:\s*',ins)
  if label:
   lastlabel=label[0].split(':')[0];branchno+=1;ins=ins[label.end():].strip()
  if not ins:continue
  words=ins.replace(',',' ').split();op=words[0];args=words[1:]
  meta=dict(file=file,function=fn,asm_block=blockno,line=line,original_pc=row['original_pc'],instruction=ins)
  if op.startswith('.'):
   if op=='.insn' and ',1,' in ins.replace(' ',''):
    callno+=1
    for r in TEMPS:old.pop(r,None);env.pop(r,None)
   continue
  if op in ('li','lui') and len(args)==2:
   n=number(args[1])
   for e in (old,env):
    e.pop(args[0],None)
    if n is not None:e[args[0]]=value('constant',n<<(12 if op=='lui' else 0),line,callno,branchno)
   continue
  if op=='mv' and len(args)==2:
   for e in (old,env):
    src=e.get(args[1]);e.pop(args[0],None)
    if src:e[args[0]]=dict(src)
   continue
  if op=='la' and len(args)==2:
   old.pop(args[0],None);env.pop(args[0],None)
   if args[1]in bases:env[args[0]]=value('symbol-relative',0,line,callno,branchno,symbol=args[1],original_base=bases[args[1]],linker_bound=False)
   continue
  if op=='auipc' and len(args)>=2:
   old.pop(args[0],None);env.pop(args[0],None)
   m=re.fullmatch(r'%pcrel_hi\((\w+)([+-]\d+)?\)',args[1])
   if m:
    sym=m[1];add=int(m[2] or '0')
    env[args[0]]=value('pending-HI',add,line,callno,branchno,symbol=sym,original_base=bases.get(sym),anchor=lastlabel)
   elif number(args[1]) is not None:
    env[args[0]]=value('internal-PC-relative',number(args[1])<<12,line,callno,branchno,original_pc=row['original_pc'])
   continue
  if op=='addi' and len(args)==3:
   n=number(args[2]);base=old.get(args[1]);old.pop(args[0],None)
   if base and n is not None and base['kind'] in ('constant','gp-relative'):old[args[0]]=shift(base,n)
   base=env.get(args[1]);env.pop(args[0],None)
   lo=re.fullmatch(r'%pcrel_lo\(([^)]+)\)',args[2])
   if base and lo and base['kind']=='pending-HI' and base.get('anchor')==lo[1] and base.get('original_base')is not None:
    env[args[0]]={**base,'kind':'symbol-relative'}
   elif base and n is not None and base['kind'] in ('constant','gp-relative','stack-relative','symbol-relative','internal-PC-relative'):env[args[0]]=shift(base,n)
   continue
  if op in ('add','sub') and len(args)==3:
   old.pop(args[0],None);left=env.get(args[1]);right=env.get(args[2]);env.pop(args[0],None)
   if left and right:
    if right['kind']=='constant' and left['kind'] in ('constant','gp-relative','stack-relative','symbol-relative','internal-PC-relative'):
     env[args[0]]=shift(left,right['value'] if op=='add' else -right['value'])
    elif op=='add' and left['kind']=='constant' and right['kind'] in ('gp-relative','stack-relative','symbol-relative','internal-PC-relative'):
     env[args[0]]=shift(right,left['value'])
   continue
  if op in ('ori','andi','xori','slli','srli','srai','mul') and len(args)==3:
   old.pop(args[0],None);base=env.get(args[1]);other=env.get(args[2]) if op=='mul' else None;n=other['value'] if other and other['kind']=='constant' else number(args[2]);env.pop(args[0],None)
   if base and base['kind']=='constant' and n is not None:
    a=base['value'];n32=n&0xffffffff
    vals={'ori':lambda:a|n32,'andi':lambda:a&n32,'xori':lambda:a^n32,'slli':lambda:a<<(n&31),'srli':lambda:a>>(n&31),'srai':lambda:(a-(1<<32)if a&0x80000000 else a)>>(n&31),'mul':lambda:a*n}
    env[args[0]]={**base,'value':vals[op]()&0xffffffff}
   continue
  if op in ('lw','lh','lhu','lb','lbu','sw','sh','sb') and len(args)==2:
   plain=re.fullmatch(r'(-?(?:0x[0-9a-fA-F]+|\d+))\((\w+)\)',args[1]);lo=re.fullmatch(r'%pcrel_lo\(([^)]+)\)\((\w+)\)',args[1]);oldaddr=None;addr=None
   if plain:
    n=int(plain[1],0);v=old.get(plain[2]);x=env.get(plain[2])
    if v and v['kind']in('constant','gp-relative'):oldaddr=shift(v,n)
    if x and x['kind']in('constant','gp-relative','stack-relative','symbol-relative','internal-PC-relative'):addr=shift(x,n)
   elif lo:
    x=env.get(lo[2])
    if x and x['kind']=='pending-HI' and x.get('anchor')==lo[1] and x.get('original_base')is not None:addr={**x,'kind':'symbol-relative'}
   writing=op in ('sw','sh','sb');width=4 if op in ('lw','sw') else 2 if op in ('lh','lhu','sh') else 1
   if writing:
    address=numeric(addr);hits=[]
    if address is not None:
     for label,start in [('GP384',0x20004180),('RAM0',0x20000000),('RAM4',0x20000004)]:
      if address<start+4 and address+width>start:hits.append(label)
    stores.append({**meta,'bytes':width,'legacy_resolved':oldaddr is not None,'legacy_address':oldaddr,'expression':addr,'numeric_original_candidate':address,'address_assumption':'original numeric symbol identity only; final native binding not proved' if addr and addr['kind']=='symbol-relative' else 'entry GP matches original' if addr and addr['kind']=='gp-relative' else 'entry/call SP and ABI unproved' if addr and addr['kind']=='stack-relative' else 'source expression only','opaque_calls_since_expression':callno-addr['calls'] if addr else None,'label_or_branch_barriers_since_expression':branchno-addr['branches'] if addr else None,'value_expression':env.get(args[0]),'critical_cell_overlap_candidates':hits,'proof':'bounded source-linear expression, not CFG/ABI/physical execution'})
   else:
    old.pop(args[0],None);env.pop(args[0],None)
   continue
  if op in ('jalr','jr') or op in ('jal','call') or (op=='j' and args and not args[0].startswith(('.L','1','2','3','4','5'))):
   arguments={r:env[r]for r in [f'a{i}'for i in range(8)]if r in env}
   critical_args={r:v for r,v in arguments.items()if numeric(v)in(0x20004180,0x20000000,0x20000004)}
   if critical_args or any(s in ins for s in('8518','19944')):handoffs.append({**meta,'known_arguments':arguments,'critical_address_arguments':critical_args,'argument_passing_proves_callee_writer':False})
   callno+=1
   if op in ('jr','jalr'):gaps.append({**meta,'gap':'opaque indirect transfer; effects and return/register retention unproved'})
   for r in TEMPS:old.pop(r,None);env.pop(r,None)
   continue
  if op.startswith('b') or op in ('j','ret','mret'):branchno+=1
  if args and args[0]in REGS and op not in ('ret','mret') and not op.startswith('b') and op not in ('csrw','csrs','csrc'):
   old.pop(args[0],None);env.pop(args[0],None)
 return stores,gaps,handoffs

def main():
 pin(__file__)
 manifest=read(PRODUCT/'export-manifest.json',MANIFEST_SHA);assert manifest['round']==57 and len(manifest['files'])==319 and manifest['source_model_inputs']==225
 summary=read(PRIOR/'source-summary.json','6e216984614b786e9b3f52435ce720fea57c751b9548a6b50f6f24b81b73a9fa')
 read(PRIOR/'source-gp.json','9e02f38ddf895603e34827b357247f9ec8f24a3b6f6bae1d9cf3c98bbe53c0c1')
 read(PRIOR/'critical-witnesses.json','8d71651942a667f3203d8f6b5d52ec90eed11a3a3b31873e8503c5246a665762')
 memory=read(MEMORY/'witness.json','e3b61c015566d2763a32d979d2f692011f5c48480b7b8a309473de376a67d682')
 bases={e['symbol']:e['original_base'] for e in memory['numeric_identities']}
 for e in memory['linker_contracts']:bases[e['symbol']]=e['original_values']['runtime']
 sources=[(pathlib.Path(p),h) for p,h in summary['guards'].items()if pathlib.Path(p).suffix=='.c'];assert len(sources)==26
 stores=[];gaps=[];blocks=0;handoffs=[]
 for p,h in sources:
  text=pin(p,h).read_text('utf-8-sig')
  for no,fn,rows in instructions(text):
   blocks+=1;s,g,h=process(rows,bases,str(p),fn,no);stores+=s;gaps+=g;handoffs+=h
 legacy=collections.Counter(r['legacy_resolved']for r in stores)
 assert legacy=={True:180,False:651},legacy
 unresolved=[r for r in stores if not r['legacy_resolved']]
 groups=collections.Counter(r['expression']['kind']if r['expression']else 'unresolved-base' for r in unresolved)
 critical=[r for r in stores if r['critical_cell_overlap_candidates']]
 # Synthetic metadata only: partial-overlap aliases must be visible; a load
 # cannot be treated as a known provider address; caller-saved values expire.
 fixtures=[('partial GP alias',['addi a5, gp, 383','sh zero, 0(a5)'],['GP384']),('loaded unknown',['lw a5, 0(gp)','sw zero, 0(a5)'],[]),('call clobbers alias',['addi a5, gp, 384','jal ra, opaque','sw zero, 0(a5)'],[])]
 countercases=[]
 for name,ops,want in fixtures:
  out,_,_=process([dict(instruction=x,line=i+1,original_pc=None)for i,x in enumerate(ops)],{},'<synthetic>',name,0)
  actual=out[-1]['critical_cell_overlap_candidates'];assert actual==want
  countercases.append(dict(name=name,synthetic=True,instructions=ops,overlap_candidates=actual,expected=want))
 assert all(sha(p)==h for p,h in GUARDS.items())
 runtime=memory['layouts']['runtime'];assert runtime['bss_start']<=0x20004180 and 0x20004184<=runtime['bss_end']
 reset_window=dict(function='tsl9_reset_entry',source_file=str(MODEL/'src/target_reset.c'),source_lines=[28,29,30,31,32,33,34],start=runtime['bss_start'],end_exclusive=runtime['bss_end'],step=4,store_bytes=4,value=0,critical_cells_covered=['GP384'],RAM0_or_RAM4_covered=False,conditional_on_original_Runtime_linker_bounds=True,execution_or_physical_access_proved=False,callable_pointer_initialization=False)
 functions=collections.Counter(s['function']for s in unresolved if s['expression']is None)
 result=dict(schema='R58-critical-provider-writer-static-expressions',passed=True,product_identity=dict(round=57,files=319,model_inputs=225,manifest_sha256=MANIFEST_SHA),legacy_scope=dict(source_units=26,asm_blocks=blocks,stores=len(stores),resolved180=180,unresolved651=651,old_parser_counts_reproduced=True),former_unresolved_classification=dict(groups),remaining_unknown_base_functions=dict(functions),critical_writer_candidates=critical,conditional_reset_zero_window=reset_window,known_argument_handoffs=handoffs,stores=stores,opaque_indirect_gaps=gaps,synthetic_countercases=countercases,source_sha256=GUARDS,limits=['Not CFG or ABI proof; linear expressions across labels/calls retain explicit gaps.','Original numeric data symbols are conditional identities, not native allocation or final binding.','Unknown loaded/argument/dynamic-index pointers may alias any critical cell; negative search is bounded to these 26 source units.','The new original14B admission is separate prefix-evidence.json: RAM8 is now an observed source for the GP384 writer; it was only synthetic in the historical26-unit scope.','ROM40000, external/unported routines, initialized data and opaque payloads remain uninspected by this source scanner.'],original_body_or_data_read=False,target_compiled=False,target_executed=False,emulated=False,network=False,hardware=False)
 p=OWN/'writer-evidence.json';p.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,output=str(p),bytes=p.stat().st_size,sha256=sha(p),former_unresolved=dict(groups),critical_candidates=len(critical),stores=len(stores),asm_blocks=blocks)))

if __name__=='__main__':main()
