"""R50 exact selector audit; bounded code reads and streaming whole-input digests."""
import hashlib,json,pathlib,re,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
START=0x82c8;END=0x8386
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for c in iter(lambda:f.read(65536),b''):h.update(c)
 return h.hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def code(start,size):
 assert START<=start<start+size<=END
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
      if addr>=END:return out
      if START<=addr<END:out.append(json.loads(raw))
 return out
def main():
 parent=ROUND/'fresh-82c8.json';guard=[BIN,CANON,R2,MANIFEST,ROUND/'plan.md',parent,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and before[str(CANON)]=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8' and before[str(MANIFEST)]=='c34eecf0c4d7b7191b4a09e357e5f7f99a4f9267c72f2ab398098a4b96e817be'
 product=json.loads(MANIFEST.read_text(encoding='utf-8-sig'));assert len(product['files'])==279 and product['source_model_inputs']==202;root=MANIFEST.parent.resolve()
 for row in product['files']:
  p=(root/row['file']).resolve();assert p.is_relative_to(root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
 argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c','pDj 190 @ 0x82c8',str(BIN)]
 r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True);fresh=json.loads(r.stdout);old=canonical();up=json.loads(parent.read_text(encoding='utf-8-sig'))
 assert len(fresh)==len(old)==len(up)==69 and fresh[0]['addr']==START and fresh[-1]['addr']+fresh[-1]['size']==END
 assert all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]))
 keys=('addr','size','bytes','opcode','type');rows=[]
 for a,b,c in zip(fresh,old,up):
  assert all(a.get(k)==b.get(k)==c.get(k) for k in keys) and code(a['addr'],a['size']).hex()==a['bytes'];rows.append({k:a[k] for k in keys})
 by={a['addr']:a for a in fresh}
 expected={0x8304:'lhu a5, 2(s0)',0x8308:'beq s3, a5, 0x8362',0x830c:'lbu a5, 5(s0)',0x8310:'bne s6, a5, 0x8362',0x8314:'lbu a5, 4(s0)',0x831e:'lbu a2, 2(s1)',0x8322:'mv s4, a5',0x8324:'bltu s7, a2, 0x8362',0x8344:'lw a5, 76(s9)',0x834c:'jalr a5',0x834e:'lbu a3, 2(s1)',0x8352:'lhu a0, 2(s0)',0x8362:'beqz s2, 0x8382',0x836a:'mv a0, s4',0x8380:'ret',0x8382:'li s2, 1',0x8384:'j 0x82fe'}
 assert all(by[a]['opcode']==op for a,op in expected.items())
 w,v=struct.unpack('<II',code(0x82e8,8));assert w&127==0x17 and v&0x707f==0x13 and w>>7&31==v>>7&31==v>>15&31==21
 assert (0x82e8+sx(w&0xfffff000,32)+sx(v>>20,12))&0xffffffff==0x2000c790
 pair={'hi_site':'0x82e8','lo_site':'0x82ec','original_target':'0x2000c790','addend':0,'high_register':21,'hi_type':23,'lo_type':24,'target_data_read':False}
 w=struct.unpack('<I',code(0x835e,4))[0];assert w&127==0x6f and w>>7&31==1;imm=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12);assert 0x835e+sx(imm,21)==0x8cfa
 edge={'site':'0x835e','target':'0x8cfa','bytes':4,'rd':1,'type':17,'tail':False,'callee_semantics_in_deep_scope':False}
 assert before=={str(p):sha(p) for p in guard};raw=code(START,END-START)
 print(json.dumps({'schema':'R50-independent-bridge-selector-static','pass':True,'instructions':69,'body_bytes':190,'bodies':[{'name':'selector','start':hex(START),'end_exclusive':hex(END),'instructions':69,'bytes':190,'sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':rows}],'canonical_matches_fresh_r2':True,'parent_fresh_matches_independent_r2':True,'canonical_coverage_in_deep_scope':{'records':69,'bytes':190,'complete':True,'peer8CFA_canonical_gaps_not_repaired':True},'PC_pairs':[pair],'direct_edges':[edge],'ROM_pointer_reads':[{'load_site':'0x8344','call_site':'0x834c','pointer_address':'0x4004c','fresh_pointer_read':True,'physical_binding_or_effect_proven':False}],'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':[{'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()}],'initial_product_baseline':{'files':279,'model_inputs':202,'all_member_sizes_hashes_verified':True,'manifest_sha256':before[str(MANIFEST)]},'selection':{'indices':[0,1],'stride_bytes':4,'invalid_halfword':65534,'type_byte_required':2,'active_byte_nonzero':True,'s4_assignment_precedes_length_guard':True,'first_copy_length_max_raw':8,'post_copy_input_length_reread':True,'post_copy_handle_reread':True,'post_copy_length_not_rechecked_against8':True,'builder_length_from_fresh_byte_plus2':True,'return':'last captured eligible active byte, initialized0; not copy/builder success'},'stack':{'frame':64,'saved_ra':60,'saved_s0':56,'saved_s1':52,'saved_s2':48,'saved_s3':44,'saved_s4':40,'saved_s5':36,'saved_s6':32,'saved_s7':28,'saved_s8':24,'saved_s9':20,'header':[4,5],'copy_destination_offset':6,'copy_initialized_span_at_most':[6,13],'unused_not_initialized_here':[[0,3],[14,19]]},'terminal_suffix':{'RET':'0x8380','reachable_index_assignment':'0x8382','compressed_jump':'0x8384','jump_target':'0x82fe','included':True},'native_normalization_bytes':12,'native_literal_bytes_required':178,'peer_builder_semantics_independently_reviewed':False,'protected_constant_contents_read_or_hashed':False,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'operation_on_device':False,'identity_chain_inspected':False,'excluded_callback_bodies_inspected':False},indent=2))
if __name__=='__main__':main()

