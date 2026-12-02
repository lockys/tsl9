"""R48 bounded settings/default bodies and shared-page evidence; no data payload reads."""
import hashlib,json,pathlib,re,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
PRIOR_CONTRACT=ROOT/'apk-analysis/tsl9-function-hardware/thirty-ninth-round/independent-storage/contract.md'
SCOPES=(('write_c490',0x12c5e,0x12c90,16),('default_c490',0x12c90,0x12d06,38),('write_c308',0x12d06,0x12d38,16),('default_c308',0x12d38,0x12d68,17),('write_c590',0x12d68,0x12d9a,16),('default_c590',0x12d9a,0x12e72,75),('write_c690',0x12e72,0x12ea4,16),('default_c690',0x12ea4,0x12ef6,28),('write_c408',0x12ef6,0x12f28,16),('default_c408',0x12f28,0x12f58,17),('write_c298',0x12f58,0x12f8a,16),('default_c298',0x12f8a,0x12fdc,31))
EDGES=((0x12c84,0x9b6c,1),(0x12d02,0x12c5e,0),(0x12d2c,0x9b6c,1),(0x12d64,0x12d06,0),(0x12d8e,0x9b6c,1),(0x12e6e,0x12d68,0),(0x12e98,0x9b6c,1),(0x12ef2,0x12e72,0),(0x12f1c,0x9b6c,1),(0x12f54,0x12ef6,0),(0x12f7e,0x9b6c,1),(0x12fd8,0x12f58,0))
PAIR_SPECS=((0x12c70,0x2000c490),(0x12c9a,0x2000c490),(0x12d18,0x2000c308),(0x12d42,0x2000c308),(0x12d7a,0x2000c590),(0x12da4,0x2000c590),(0x12e84,0x2000c690),(0x12eae,0x2000c690),(0x12f08,0x2000c408),(0x12f32,0x2000c408),(0x12f6a,0x2000c298),(0x12f96,0x2000c298),(0x12fc4,0x1a334))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(65536),b''):h.update(chunk)
 return h.hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def code(start,size):
 assert any(lo<=start and start+size<=hi for _,lo,hi,_ in SCOPES) or 0x9b6c<=start and start+size<=0x9bac
 with BIN.open('rb') as f:f.seek(start-0x8000);return f.read(size)
def selected_canonical():
 selected={};buf=[];depth=0;quoted=False;escaped=False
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
      if addr>=0x12fdc:return selected
      if any(lo<=addr<hi for _,lo,hi,_ in SCOPES) or 0x9b6c<=addr<0x9bac:
       row=json.loads(raw);assert row['addr']==addr;selected[addr]=row
 return selected
def main():
 guard=[BIN,CANON,R2,MANIFEST,ROUND/'plan.md',PRIOR_CONTRACT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and before[str(CANON)]=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8' and before[str(MANIFEST)]=='f2e1354567887ed5b10645abbf727b55910c9ee653f214e6ed04f9959a4c4b69'
 product=json.loads(MANIFEST.read_text(encoding='utf-8-sig'));assert len(product['files'])==269 and product['source_model_inputs']==196;root=MANIFEST.parent.resolve()
 for row in product['files']:
  p=(root/row['file']).resolve();assert p.is_relative_to(root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
 canon=selected_canonical();records=[];commands=[];by={}
 for name,start,end,count in SCOPES+(('shared_page',0x9b6c,0x9bac,23),):
  argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {count} @ {start}',str(BIN)]
  r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True);fresh=json.loads(r.stdout);old=[canon[k] for k in sorted(canon) if start<=k<end]
  assert len(fresh)==len(old)==count and fresh[0]['addr']==start and fresh[-1]['addr']+fresh[-1]['size']==end and all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]))
  for a,b in zip(fresh,old):
   assert all(a.get(k)==b.get(k) for k in ('addr','size','bytes','opcode','type')) and code(a['addr'],a['size']).hex()==a['bytes'];by[a['addr']]=a
  raw=code(start,end-start);records.append({'name':name,'start':hex(start),'end_exclusive':hex(end),'instructions':count,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':[{k:o[k] for k in ('addr','size','bytes','opcode','type')} for o in fresh]});commands.append({'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()})
 shared=records.pop();assert sum(x['instructions'] for x in records)==302 and sum(x['bytes'] for x in records)==894;pairs=[]
 for site,dest in PAIR_SPECS:
  a,b=struct.unpack('<II',code(site,8));assert a&127==0x17 and b&0x707f==0x13 and a>>7&31==b>>7&31==b>>15&31
  assert (site+sx(a&0xfffff000,32)+sx(b>>20,12))&0xffffffff==dest
  pairs.append({'hi_site':hex(site),'lo_site':hex(site+4),'original_target':hex(dest),'role':'protected_address_only' if dest==0x1a334 else 'settings_RAM','addend':0,'high_register':a>>7&31,'hi_type':23,'lo_type':24,'constant_content_not_inspected':True if dest==0x1a334 else None})
 edges=[]
 for site,dest,rd in EDGES:
  w=struct.unpack('<I',code(site,4))[0];assert w&127==0x6f and w>>7&31==rd;imm=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12);assert (site+sx(imm,21))&0xffffffff==dest
  edges.append({'site':hex(site),'target':hex(dest),'bytes':4,'rd':rd,'type':17,'tail':rd==0,'callee_semantics_in_deep_scope':dest!=0x9b6c})
 rom=[]
 for load,call,offset,length,role in ((0x12c62,0x12c78,76,256,'copy_to_stack'),(0x12c96,0x12cac,72,256,'clear_RAM'),(0x12d0a,0x12d20,76,256,'copy_to_stack'),(0x12d3e,0x12d54,72,256,'clear_RAM'),(0x12d6c,0x12d82,76,256,'copy_to_stack'),(0x12da0,0x12db6,72,256,'clear_RAM'),(0x12e76,0x12e8c,76,256,'copy_to_stack'),(0x12eaa,0x12ec0,72,256,'clear_RAM'),(0x12efa,0x12f10,76,133,'copy_to_stack'),(0x12f2e,0x12f44,72,133,'clear_RAM'),(0x12f5c,0x12f72,76,112,'copy_to_stack'),(0x12f92,0x12fa8,72,112,'clear_RAM'),(0x12fc0,0x12fce,76,4,'protected_address_copy')):
  assert by[load]['opcode'] in (f'lw a5, {offset}(a5)',f'lw a5, {offset}(s1)') and by[call]['opcode']=='jalr a5';rom.append({'pointer_load':hex(load),'call':hex(call),'pointer_address':hex(0x40000+offset),'raw_length':length,'role':role,'fresh_pointer_read':True,'physical_binding_or_effect_proven':False})
 writes=[]
 for name,_,_,_ in SCOPES:
  if not name.startswith('write_'):continue
  group={'write_c490':('0x2000c490',256,'0x08077900'),'write_c308':('0x2000c308',256,'0x08077800'),'write_c590':('0x2000c590',256,'0x08077700'),'write_c690':('0x2000c690',256,'0x08077600'),'write_c408':('0x2000c408',133,'0x08077500'),'write_c298':('0x2000c298',112,'0x08077a00')}[name]
  writes.append({'function':name,'RAM_source':group[0],'copy_raw_operand':group[1],'page_destination':group[2],'frame_bytes':272,'saved_ra_offset':268,'page_consumes_bytes':256,'stack_tail_not_initialized_by_this_body':None if group[1]==256 else [group[1],255],'tail_unknown_bytes':256-group[1],'copy_or_page_success_proven':False})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({'schema':'R48-independent-settings-defaults-static','pass':True,'instructions':302,'body_bytes':894,'bodies':records,'shared_page_body_separate_scope':shared,'shared_page_prior_contract':{'path':str(PRIOR_CONTRACT),'sha256':sha(PRIOR_CONTRACT),'source_read_bytes':256,'source_read_width':4,'source_offsets':[0,252],'status_waits_unbounded':True,'CSR_clear_then_set_mask':136,'not_saved_state_restore':True,'normal_a0':'destination & 0xffffff00, not success'},'canonical_matches_fresh_r2':True,'binary_bytes_match':True,'PC_pairs':pairs,'direct_edges':edges,'ROM_calls':rom,'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':commands,'initial_product_baseline':{'files':269,'model_inputs':196,'all_member_sizes_hashes_verified':True,'manifest_sha256':before[str(MANIFEST)]},'writers':writes,'default_c590_preserved_masks':{'0':'0x200','8':'0x2','12':'0x2000000','20':'0x20000','28':'0x200','36':'0x2','40':'0x2000000'},'default_c690_preserved_mask':'0x200','protected_constant':{'address':'0x1a334','reference_site':'0x12fc4','raw_length':4,'destination':'fresh RAM[gp+84]+12; alias to C298 not presumed','content_inspected_or_retained':False,'standalone_content_digest_computed':False,'data_allocation_permitted':False},'native_normalization_bytes':152,'native_literal_bytes_required':742,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'Flash_operation':False,'identity_chain_inspected':False,'excluded_callback_bodies_inspected':False,'peer_loader_semantics_independently_reviewed':False},indent=2))
if __name__=='__main__':main()
