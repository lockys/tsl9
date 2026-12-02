"""R49 bounded RAM-clear wrapper audit; no original/target execution."""
import hashlib,json,pathlib,re,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
SCOPES=(('clear_a936',0xa936,0xa94c),('clear_aed6',0xaed6,0xaeec),('clear_b46a',0xb46a,0xb480),('clear_c25a',0xc25a,0xc270),('clear_c516',0xc516,0xc544),('clear_cd08',0xcd08,0xcd1e),('clear_cf4c',0xcf4c,0xcf62),('clear_d0cc',0xd0cc,0xd0e2),('clear_d39c',0xd39c,0xd3b2),('clear_df2e',0xdf2e,0xdf44),('clear_ef6a',0xef6a,0xef80),('clear_f6fe',0xf6fe,0xf714),('clear_1000a',0x1000a,0x10020),('clear_10a9a',0x10a9a,0x10ab0),('clear_1836c',0x1836c,0x18384))
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(65536),b''):h.update(chunk)
 return h.hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def code(start,size):
 assert any(lo<=start and start+size<=hi for _,lo,hi in SCOPES)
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
      if addr>=0x18384:return selected
      if any(lo<=addr<hi for _,lo,hi in SCOPES):
       row=json.loads(raw);assert row['addr']==addr;selected[addr]=row
 return selected
def main():
 guard=[BIN,CANON,R2,MANIFEST,ROUND/'plan.md',pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and before[str(CANON)]=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8' and before[str(MANIFEST)]=='c7a1feb9890de244496474650b448ea2fa5c0b531a92291762bd135e9b1cd823'
 product=json.loads(MANIFEST.read_text(encoding='utf-8-sig'));assert len(product['files'])==274 and product['source_model_inputs']==199;root=MANIFEST.parent.resolve()
 for row in product['files']:
  p=(root/row['file']).resolve();assert p.is_relative_to(root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
 canon=selected_canonical();records=[];commands=[];by={};pairs=[];rom=[]
 for name,start,end in SCOPES:
  argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {end-start} @ {start}',str(BIN)]
  r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True);fresh=json.loads(r.stdout);old=[canon[k] for k in sorted(canon) if start<=k<end]
  assert len(fresh)==len(old) and fresh[0]['addr']==start and fresh[-1]['addr']+fresh[-1]['size']==end and all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]))
  for a,b in zip(fresh,old):
   assert all(a.get(k)==b.get(k) for k in ('addr','size','bytes','opcode','type')) and code(a['addr'],a['size']).hex()==a['bytes'];by[a['addr']]=a
  for i,a in enumerate(fresh):
   if a['opcode'].startswith('auipc '):
    b=fresh[i+1];w,v=struct.unpack('<II',code(a['addr'],8));assert w&127==0x17 and v&0x707f==0x13 and w>>7&31==v>>7&31==v>>15&31
    target=(a['addr']+sx(w&0xfffff000,32)+sx(v>>20,12))&0xffffffff
    pairs.append({'hi_site':hex(a['addr']),'lo_site':hex(b['addr']),'original_target':hex(target),'symbol_base_original':'0x2000bfb4' if target==0x2000bfb0 else hex(target),'addend':-4 if target==0x2000bfb0 else 0,'high_register':w>>7&31,'hi_type':23,'lo_type':24,'target_data_read':False})
   if a['opcode'].startswith('lw ') and '72(' in a['opcode']:rom.append({'function':name,'load_site':hex(a['addr']),'opcode':a['opcode'],'pointer_address':'0x40048','fresh_pointer_read':True,'physical_binding_or_effect_proven':False})
  raw=code(start,end-start);records.append({'name':name,'start':hex(start),'end_exclusive':hex(end),'instructions':len(fresh),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':[{k:o[k] for k in ('addr','size','bytes','opcode','type')} for o in fresh]});commands.append({'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()})
 assert len(pairs)==15 and len(rom)==16 and sum(r['bytes'] for r in records)==356
 assert sum(p['addend']==-4 for p in pairs)==1
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({'schema':'R49-independent-feature-state-static','pass':True,'instructions':sum(r['instructions'] for r in records),'body_bytes':356,'bodies':records,'canonical_matches_fresh_r2':True,'binary_bytes_match':True,'PC_pairs':pairs,'direct_edges':[],'ROM_pointer_reads':rom,'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':commands,'initial_product_baseline':{'files':274,'model_inputs':199,'all_member_sizes_hashes_verified':True,'manifest_sha256':before[str(MANIFEST)]},'native_normalization_bytes':120,'native_literal_bytes_required':236,'clear_effect_or_success_proven':False,'protected_constant_contents_read_or_hashed':False,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'operation_on_device':False,'identity_chain_inspected':False,'excluded_callback_bodies_inspected':False,'peer_orchestrator_GP_registration_semantics_independently_reviewed':False},indent=2))
if __name__=='__main__':main()

