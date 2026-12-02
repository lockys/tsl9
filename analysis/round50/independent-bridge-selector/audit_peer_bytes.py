"""R50 peer framing bytes/relocations only; no queue semantics or target execution."""
import hashlib,json,pathlib,re,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def code(start,size):
 assert 0x8cfa<=start<start+size<=0x8e12
 with BIN.open('rb') as f:f.seek(start-0x8000);return f.read(size)
def canonical():
 out=[];buf=[];depth=0;quoted=False;escaped=False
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
      if addr>=0x8e12:return out
      if 0x8cfa<=addr<0x8e12:out.append(json.loads(raw))
 return out
def main():
 parent=ROUND/'fresh-8cfa.json';ledger=ROUND/'canonical-comparison.json';notes=ROUND/'capture-notes.md';guard=[BIN,CANON,R2,parent,ledger,notes,ROUND/'plan.md',pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and before[str(CANON)]=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
 argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c','pDj 280 @ 0x8cfa',str(BIN)];r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True)
 fresh=json.loads(r.stdout);old=canonical();up=json.loads(parent.read_text(encoding='utf-8-sig'));assert len(fresh)==len(old)==len(up)==96 and fresh[0]['addr']==0x8cfa and fresh[-1]['addr']+fresh[-1]['size']==0x8e12
 assert all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]))
 rows=[];pairs=[]
 for a,b,c in zip(fresh,old,up):
  assert all(a.get(k)==b.get(k)==c.get(k) for k in ('addr','size','bytes','opcode','type')) and code(a['addr'],a['size']).hex()==a['bytes'];rows.append({k:a[k] for k in ('addr','size','bytes')})
  if a['opcode'].startswith('auipc '):
   w,v=struct.unpack('<II',code(a['addr'],8));assert w&127==0x17 and v&0x707f==0x13 and w>>7&31==v>>7&31==v>>15&31
   dest=(a['addr']+sx(w&0xfffff000,32)+sx(v>>20,12))&0xffffffff;assert dest==0x2000b18c
   pairs.append({'hi_site':hex(a['addr']),'lo_site':hex(a['addr']+4),'original_target':hex(dest),'addend':0,'high_register':w>>7&31,'hi_type':23,'lo_type':24,'target_data_read':False})
 assert len(pairs)==1;raw=code(0x8cfa,280);assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({'schema':'R50-independent-peer-frame-byte-binding','pass':True,'scope':'byte/binding only; deep queue semantics delegated','instructions':96,'body_bytes':280,'bodies':[{'name':'framer','start':'0x8cfa','end_exclusive':'0x8e12','instructions':96,'bytes':280,'sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':rows}],'PC_pairs':pairs,'direct_edges':[],'canonical_complete_direct_file_verified':True,'canonical_records':96,'canonical_byte_opcode_width_matches':True,'canonical_gap_observed':False,'canonical_modified':False,'prior_preview_gap_inference_rejected':True,'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':[{'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()}],'native_normalization_bytes':8,'native_literal_bytes_required':272,'peer_semantics_independently_reviewed':False,'protected_constant_contents_read_or_hashed':False,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'operation_on_device':False},indent=2))
if __name__=='__main__':main()

