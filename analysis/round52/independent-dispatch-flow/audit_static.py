"""R52 complete dispatcher static CFG; original code is never executed or emulated."""
import hashlib,json,pathlib,re,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe');MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
SCOPES=(('mode',0x8294,0x829e,3),('dispatch',0x14af8,0x1524e,654));TABLES=((0x1a33c,28),(0x1a358,32))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def allowed(start,size):
 assert any(lo<=start<start+size<=hi for _,lo,hi,_ in SCOPES) or (start,size) in TABLES
 with BIN.open('rb') as f:f.seek(start-0x8000);return f.read(size)
def canonical():
 out={};buf=[];depth=0;quoted=False;escaped=False
 with CANON.open(encoding='utf-8-sig') as f:
  for chunk in iter(lambda:f.read(4096),''):
   for ch in chunk:
    if not depth:
     if ch=='{':depth=1;buf=[ch];quoted=False;escaped=False
     continue
    buf.append(ch)
    if quoted:
     if escaped:escaped=False
     elif ch=='\\':escaped=True
     elif ch=='"':quoted=False
    elif ch=='"':quoted=True
    elif ch=='{':depth+=1
    elif ch=='}':
     depth-=1
     if not depth:
      raw=''.join(buf);m=re.search(r'"addr"\s*:\s*(\d+)',raw);assert m;addr=int(m.group(1))
      if addr>=0x1524e:return out
      if any(lo<=addr<hi for _,lo,hi,_ in SCOPES):out[addr]=json.loads(raw)
 return out
def cjump(w):return sx(((w>>12&1)<<11)|((w>>11&1)<<4)|((w>>9&3)<<8)|((w>>8&1)<<10)|((w>>7&1)<<6)|((w>>6&1)<<7)|((w>>3&7)<<1)|((w>>2&1)<<5),12)
def cbranch(w):return sx(((w>>12&1)<<8)|((w>>10&3)<<3)|((w>>5&3)<<6)|((w>>3&3)<<1)|((w>>2&1)<<5),9)
def main():
 candidate=ROUND/'candidate-evidence.json';guard=[BIN,CANON,R2,MANIFEST,ROUND/'plan.md',candidate,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and before[str(CANON)]=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8' and before[str(MANIFEST)]=='89cb782202a78cb13aee7a226ff0ddc9f4cf5aba0b9da6ce5fc0e61e87f79a50'
 product=json.loads(MANIFEST.read_text(encoding='utf-8-sig'));assert len(product['files'])==290 and product['source_model_inputs']==209;root=MANIFEST.parent.resolve()
 for row in product['files']:
  p=(root/row['file']).resolve();assert p.is_relative_to(root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
 source=json.loads(candidate.read_text(encoding='utf-8-sig'));canon=canonical();bodies=[];commands=[];ops={}
 for name,start,end,count in SCOPES:
  argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {end-start} @ {start}',str(BIN)];r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True);fresh=json.loads(r.stdout);up=next(f['ops'] for f in source['functions'] if f['start']==start);old=[canon[k] for k in sorted(canon) if start<=k<end]
  assert len(fresh)==len(up)==len(old)==count and fresh[0]['addr']==start and fresh[-1]['addr']+fresh[-1]['size']==end and all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]))
  for a,b,c in zip(fresh,old,up):
   assert all(a.get(k)==b.get(k)==c.get(k) for k in ('addr','size','bytes','opcode','type')) and allowed(a['addr'],a['size']).hex()==a['bytes'];ops[a['addr']]=a
  raw=allowed(start,end-start);bodies.append({'name':name,'start':hex(start),'end_exclusive':hex(end),'instructions':count,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':[{k:o[k] for k in ('addr','size','bytes','opcode','type')} for o in fresh]});commands.append({'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()})
 table_rows=[]
 for base,size in TABLES:
  raw=allowed(base,size);entries=[]
  for i,(value,) in enumerate(struct.iter_unpack('<i',raw)):
   target=(base+value)&0xffffffff;assert 0x14af8<=target<0x1524e and target in ops;entries.append({'ordinal':i,'offset':value,'target':target})
  p=next(t for t in source['tables'] if t['base']==base);assert raw.hex()==p['raw_hex'] and entries==p['entries'];table_rows.append({'base':base,'bytes':size,'raw_hex':raw.hex(),'entries':entries})
 table_jr={0x14b1a:table_rows[0],0x15112:table_rows[1]};pairs=[]
 for body in bodies:
  for i,o in enumerate(body['body']):
   if not o['opcode'].startswith('auipc '):continue
   site=o['addr'];a,b=struct.unpack('<II',allowed(site,8));rd=a>>7&31;assert a&127==0x17 and b>>15&31==rd
   assert b&0x707f in (0x13,0x4003) and b>>7&31==rd
   target=(site+sx(a&0xfffff000,32)+sx(b>>20,12))&0xffffffff
   role='mode-data' if site==0x8294 else ('branch-table' if target in (0x1a33c,0x1a358) else 'opaque-address')
   assert target in (0x2000bfb1,0x1a33c,0x1a358,0x1051c)
   pairs.append({'hi_site':hex(site),'lo_site':hex(site+4),'original_target':hex(target),'symbol_base_original':'0x2000bfb4' if role=='mode-data' else hex(target),'addend':-3 if role=='mode-data' else 0,'role':role,'high_register':rd,'lo_opcode_kind':'lbu' if site==0x8294 else 'addi','hi_type':23,'lo_type':24,'target_data_or_body_inspected':False})
 assert len(pairs)==6 and sum(p['role']=='opaque-address' for p in pairs)==3
 external=[];flows={};leaders={0x14af8};root_ops=[o for a,o in sorted(ops.items()) if 0x14af8<=a<0x1524e];unsigned=[]
 for o in root_ops:
  addr=o['addr'];size=o['size'];nxt=addr+size;w=int.from_bytes(bytes.fromhex(o['bytes']),'little');out=[];terminator=False
  if size==4 and w&127==0x6f:
   imm=((w>>31)<<20)|((w>>21&1023)<<1)|((w>>20&1)<<11)|((w>>12&255)<<12);dest=(addr+sx(imm,21))&0xffffffff;rd=w>>7&31;assert rd in (0,1) and o.get('jump')==dest
   if not 0x14af8<=dest<0x1524e:
    external.append({'site':hex(addr),'target':hex(dest),'bytes':4,'rd':rd,'type':17,'tail':rd==0,'target_category':'new-private-mode' if dest==0x8294 else ('existing-shared-C544' if dest==0xc544 else 'unreconstructed-direct-address')})
    out.append({'kind':'external-call' if rd else 'external-tail','target':hex(dest),'callee_return_unknown':True})
    if rd:out.append({'kind':'call-return-continuation','target':hex(nxt),'conditional_on_callee_return':True})
   else:out.append({'kind':'internal-direct','target':hex(dest)})
   terminator=True
  elif size==4 and w&127==0x63:
   imm=((w>>31)<<12)|((w>>7&1)<<11)|((w>>25&63)<<5)|((w>>8&15)<<1);dest=(addr+sx(imm,13))&0xffffffff;assert o.get('jump')==dest
   out=[{'kind':'conditional-taken','target':hex(dest)},{'kind':'conditional-fallthrough','target':hex(nxt)}];terminator=True
   if w>>12&7 in (6,7):unsigned.append({'site':hex(addr),'opcode':o['opcode'],'target':hex(dest),'raw_funct3':w>>12&7})
  elif size==2 and w&0xe003 in (0xc001,0xe001):
   dest=(addr+cbranch(w))&0xffffffff;assert o.get('jump')==dest;out=[{'kind':'conditional-taken','target':hex(dest)},{'kind':'conditional-fallthrough','target':hex(nxt)}];terminator=True
  elif size==2 and w&0xe003 in (0xa001,0x2001):
   dest=(addr+cjump(w))&0xffffffff;assert o.get('jump')==dest and w&0xe003==0xa001
   out=[{'kind':'internal-compressed-jump','target':hex(dest)}];terminator=True
  elif o['opcode']=='ret':out=[{'kind':'external-return','raw_RA_unknown':True}];terminator=True
  elif o['opcode']=='jr a5':
   t=table_jr[addr];out=[{'kind':'relative-table-target','target':hex(x['target']),'table':hex(t['base']),'ordinal':x['ordinal']} for x in t['entries']];terminator=True
  else:
   assert o['type'] not in ('call','ucall','jmp','ujmp','cjmp','ret'),o['opcode']
   if nxt<0x1524e:out=[{'kind':'fallthrough','target':hex(nxt)}]
  for x in out:
   if x['kind'] not in ('external-call','external-tail','external-return'):
    dest=int(x['target'],16);assert dest in ops and 0x14af8<=dest<0x1524e
    if terminator:leaders.add(dest)
  if terminator and nxt<0x1524e:leaders.add(nxt)
  flows[addr]=out
 assert len(external)==79 and len({x['target'] for x in external})==69 and sum(x['target_category']=='unreconstructed-direct-address' for x in external)>=67
 bounds=sorted(leaders)+[0x1524e];blocks=[]
 for a,b in zip(bounds,bounds[1:]):
  rows=[o for o in root_ops if a<=o['addr']<b];assert rows and rows[0]['addr']==a and rows[-1]['addr']+rows[-1]['size']==b
  blocks.append({'start':hex(a),'end_exclusive':hex(b),'instructions':len(rows),'exit_site':hex(rows[-1]['addr']),'out':flows[rows[-1]['addr']]})
 assert sum(b['instructions'] for b in blocks)==654
 reach={0x14af8};lookup={int(b['start'],16):b for b in blocks};pending=[0x14af8]
 while pending:
  a=pending.pop()
  for x in lookup[a]['out']:
   if x['kind'] in ('external-call','external-tail','external-return'):continue
   d=int(x['target'],16);assert d in lookup
   if d not in reach:reach.add(d);pending.append(d)
 gp=[{'site':hex(o['addr']),'opcode':o['opcode']} for o in root_ops if '(gp)' in o['opcode']]
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({'schema':'R52-independent-dispatch-static-CFG','pass':True,'instructions':657,'body_bytes':1888,'bodies':bodies,'canonical_and_parent_fresh_match_independent_r2':True,'PC_pairs':pairs,'external_edges':external,'external_edge_count':79,'external_distinct_targets':69,'external_rd1':sum(x['rd']==1 for x in external),'external_rd0_tails':sum(x['rd']==0 for x in external),'unreconstructed_distinct_direct_targets':len({x['target'] for x in external if x['target_category']=='unreconstructed-direct-address'}),'tables':table_rows,'CFG':{'blocks':blocks,'block_count':len(blocks),'conservative_reachable_with_any_branch_and_returning_callees':len(reach),'this_is_structural_graph_not_observed_execution':True,'all_internal_destinations_are_instruction_boundaries':True,'raw_jump_and_branch_operands_match_r2':True},'unsigned_guards':unsigned,'GP_accesses':gp,'input_length_or_pointer_validation_observed':False,'opaque1051C_reference_count':3,'opaque1051C_role_proven':False,'mode':{'raw_LBU_address':'0x2000bfb1','existing_symbol_base':'0x2000bfb4','addend':-3,'raw_byte_return':True,'greater_than6_guard_unsigned':True},'raw_return_notes':['common14B6C does not overwrite a0','initial table indexing overwrites a0 with actual table-entry address','mode>6 sets a0=0 then tails105C8, not local return0','15070 tail1835A receives live a0 without input-pointer move'],'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':commands,'initial_product_baseline':{'files':290,'model_inputs':209,'all_member_sizes_hashes_verified':True,'manifest_sha256':before[str(MANIFEST)]},'new_original_code_ranges_read':[['0x8294','0x829e'],['0x14af8','0x1524e']],'only_new_data_contents_read':[['0x1a33c','0x1a358'],['0x1a358','0x1a378']],'downstream_callee_bodies_inspected':False,'protected_or_opaque_contents_inspected':False,'vehicle_effect_asserted':False,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'operation_on_device':False},separators=(',',':')))
if __name__=='__main__':main()

