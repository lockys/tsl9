"""R55 independent static relocation and admitted branch-table inventory only."""
import hashlib,json,pathlib,struct,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
RANGES=[(0x10c16,0x10c48),(0x10c48,0x10cfe),(0x111d2,0x112be),(0x112be,0x1135e),(0x133fa,0x13474),(0x13af0,0x13b5c),(0x196b0,0x19736)]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for q in iter(lambda:f.read(65536),b''):h.update(q)
 return h.hexdigest()
def sx(x,b):return x-(1<<b) if x&(1<<(b-1)) else x
inputs=[BIN,CAN,R2,PRODUCT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
canonical=json.loads(CAN.read_text('utf-8'));functions=[];pairs=[];edges=[]
for lo,hi in RANGES:
 with BIN.open('rb') as f:f.seek(lo-0x8000);raw=f.read(hi-lo)
 cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {hi-lo} @ {lo}',str(BIN)];fresh=json.loads(subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=30).stdout);rows=[r for r in canonical if lo<=r['addr']<hi];assert len(rows)==len(fresh);cursor=lo;records=[]
 for i,(r,c) in enumerate(zip(fresh,rows)):
  assert r['addr']==cursor and raw[cursor-lo:cursor-lo+r['size']].hex()==r['bytes'];cursor+=r['size']
  for k in ('addr','size','bytes','opcode'):assert r[k]==c[k]
  records.append({k:r[k] for k in ('addr','size','bytes','opcode','type','jump','fail') if k in r})
  if r['size']==4 and int.from_bytes(bytes.fromhex(r['bytes']),'little')&127==0x6f:
   w=int.from_bytes(bytes.fromhex(r['bytes']),'little');imm=(w>>31)<<20|((w>>12)&255)<<12|((w>>20)&1)<<11|((w>>21)&1023)<<1;target=(r['addr']+sx(imm,21))&0xffffffff;rd=w>>7&31
   if not lo<=target<hi or rd==1:
    assert target==r.get('jump') and rd in (0,1);edges.append({'function':hex(lo),'site':hex(r['addr']),'target':hex(target),'width':4,'rd':rd,'expected_type':17})
  if r['opcode'].startswith('auipc '):
   l=fresh[i+1];h=int.from_bytes(bytes.fromhex(r['bytes']),'little');w=int.from_bytes(bytes.fromhex(l['bytes']),'little');assert r['size']==l['size']==4 and h&127==0x17 and w&127 in (3,0x13,0x23) and (h>>7)&31==(w>>15)&31;kind='S' if w&127==0x23 else 'I';imm=((w>>25)<<5|((w>>7)&31)) if kind=='S' else w>>20;identity=(r['addr']+(h&0xfffff000)+sx(imm,12))&0xffffffff
   base=0x2000bfe8 if identity in (0x2000bfea,0x2000bff6,0x2000c002) else 0x2000bfd0 if identity in (0x2000bfd0,0x2000bfdc,0x2000bfdd) else 0x2000bfc4 if identity in (0x2000bfc4,0x2000bfc5,0x2000bfc8,0x2000bfcf) else 0x2000c790 if identity in (0x2000c790,0x2000c792) else identity
   assert base in (0x2000bfe8,0x2000bfd0,0x2000bfc4,0x2000c790,0x13156,0x13cc8)
   pairs.append({'function':hex(lo),'hi':hex(r['addr']),'lo':hex(l['addr']),'kind':kind,'original_identity':hex(identity),'symbolic_base':hex(base),'addend':identity-base,'HI_register':(h>>7)&31,'LO_base_register':(w>>15)&31,'LO_opcode':l['opcode'],'HI_relocation_type':23,'LO_relocation_type':25 if kind=='S' else 24,'HI_instruction_mask':'0x00000fff','LO_instruction_mask':'0x01fff07f' if kind=='S' else '0x000fffff','LO_own_HI_anchor_required':True})
 assert cursor==hi;functions.append({'start':hex(lo),'end_exclusive':hex(hi),'bytes':hi-lo,'instructions':len(fresh),'raw_sha256':hashlib.sha256(raw).hexdigest(),'fresh_command':cmd,'full_raw_canonical_match':True,'records':records})
with BIN.open('rb') as f:f.seek(0x14a5e-0x8000);old_code=f.read(8)
old_rows=[r for r in canonical if 0x14a5e<=r['addr']<0x14a66];assert len(old_rows)==2 and ''.join(r['bytes'] for r in old_rows)==old_code.hex()
h,w=struct.unpack('<II',old_code);assert h&127==0x17 and w&127==0x13 and (h>>7)&31==(w>>15)&31
old_identity=(0x14a5e+(h&0xfffff000)+sx(w>>20,12))&0xffffffff;assert old_identity==0x2000c790
assert len(edges)==12 and len(pairs)==22 and sum(f['bytes'] for f in functions)==992 and sum(f['instructions'] for f in functions)==352

product=json.loads(PRODUCT.read_text('utf-8'));assert product['round']==54 and len(product['files'])==305 and sha(PRODUCT)=='bd9038573c95426030f8ad3f42d9053986979c09507c3c841660a9dc10a6a772';assert before=={str(p):sha(p) for p in inputs}
print(json.dumps({'schema':'R55-independent-service-event-relocation-static','passed':True,'source_sha256':before,'unchanged':True,'functions':functions,'direct_edges':edges,'PC_pairs':pairs,'C790_existing_identity_proof':{'original_HI':'0x14a5e','original_LO':'0x14a62','raw_code_hex':old_code.hex(),'HI_opcode':old_rows[0]['opcode'],'LO_opcode':old_rows[1]['opcode'],'calculated_identity':hex(old_identity),'existing_symbol':'__tsl9_config_records','data_content_read':False,'new_allocation':False},'derived_counts':{'functions':7,'code_bytes':992,'instructions':352,'JAL32':len(edges),'JAL_ra':sum(x['rd']==1 for x in edges),'JAL_tail_x0':sum(x['rd']==0 for x in edges),'PC_pairs':len(pairs),'I_pairs':sum(p['kind']=='I' for p in pairs),'S_pairs':sum(p['kind']=='S' for p in pairs),'expected_relocations':len(edges)+2*len(pairs)},'requirements':['S-type LO25 preserves split-immediate rs2/base/funct3/opcode with mask0x01fff07f','LO24/25 targets its own HI anchor','No new data identity: BFC4/BFD0/BFE8/C790 reuse existing symbols with exact offsets','Local direct edges require actual symbol relocations; defer15378/13156/13CC8'], 'new_original_data_or_callback_content_read':False,'constant1A334_content_or_single_hash':False,'new_allocation':False,'product_baseline':{'round':54,'files':305,'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False},separators=(',',':')))

