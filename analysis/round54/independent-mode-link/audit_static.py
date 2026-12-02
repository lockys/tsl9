"""R54 independent static relocation and admitted branch-table inventory only."""
import hashlib,json,pathlib,struct,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
RANGES=[(0x10586,0x105c8),(0x105c8,0x1063c),(0x12820,0x12864),(0x128ec,0x1290a),(0x1291c,0x129d8),(0x16b20,0x16b48),(0x16b48,0x16b78),(0x19944,0x199fa)]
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
   base=0x2000bfb4 if identity in (0x2000bfb0,0x2000bfb1,0x2000bfb4) else identity
   assert base in (0x2000bfb4,0x9b14,0x1063c,0x104ae,0x1a318,0x199fc)
   pairs.append({'function':hex(lo),'hi':hex(r['addr']),'lo':hex(l['addr']),'kind':kind,'original_identity':hex(identity),'symbolic_base':hex(base),'addend':identity-base,'HI_register':(h>>7)&31,'LO_base_register':(w>>15)&31,'LO_opcode':l['opcode'],'HI_relocation_type':23,'LO_relocation_type':25 if kind=='S' else 24,'HI_instruction_mask':'0x00000fff','LO_instruction_mask':'0x01fff07f' if kind=='S' else '0x000fffff','LO_own_HI_anchor_required':True})
 assert cursor==hi;functions.append({'start':hex(lo),'end_exclusive':hex(hi),'bytes':hi-lo,'instructions':len(fresh),'raw_sha256':hashlib.sha256(raw).hexdigest(),'fresh_command':cmd,'full_raw_canonical_match':True,'records':records})
with BIN.open('rb') as f:f.seek(0x1a318-0x8000);table=f.read(28)
assert len(table)==28
boundaries={x['addr'] for f in functions if f['start']=='0x1291c' for x in f['records']}
entries=[{'ordinal':i,'signed32_offset':v,'target':hex(0x1a318+v),'root_case_offset':0x1a318+v-0x1291c,'target_at_instruction_boundary':0x1a318+v in boundaries} for i,v in enumerate(struct.unpack('<7i',table))]
assert all(e['target_at_instruction_boundary'] for e in entries) and entries[2]['target']==entries[3]['target']=='0x129b8'
assert len(edges)==30 and len(pairs)==9 and sum(f['bytes'] for f in functions)==738 and sum(f['instructions'] for f in functions)==254
product=json.loads(PRODUCT.read_text('utf-8'));assert product['round']==53 and len(product['files'])==300 and sha(PRODUCT)=='41411d32d5113ea034920b9715033418d4e86a0b9ab57788d0840802fa6688ac';assert before=={str(p):sha(p) for p in inputs}
print(json.dumps({'schema':'R54-independent-mode-link-static','passed':True,'source_sha256':before,'unchanged':True,'functions':functions,'direct_edges':edges,'PC_pairs':pairs,'table':{'name':'tsl9_mode_table_1a318','base':'0x1a318','end_exclusive':'0x1a334','bytes':28,'raw_hex':table.hex(),'entries':entries,'offset_base_is_table_not_entry':True,'duplicate_ordinals':[2,3],'opaque_neighbor_accessed':False},'derived_counts':{'functions':8,'code_bytes':738,'instructions':254,'JAL32':len(edges),'JAL_ra':sum(x['rd']==1 for x in edges),'JAL_tail_x0':sum(x['rd']==0 for x in edges),'PC_pairs':len(pairs),'I_pairs':sum(p['kind']=='I' for p in pairs),'S_pairs':sum(p['kind']=='S' for p in pairs),'expected_relocations':len(edges)+2*len(pairs)+14},'requirements':['S-type LO25 preserves split-immediate rs2/base/funct3/opcode with mask0x01fff07f','LO24/25 targets its own HI anchor, not the target data/code symbol','Seven table slots each require ADD32/SUB32 expression case-minus-exact-table-base, preserving literal and ordinal','Local direct edges require actual symbol relocation even if assembler could pre-resolve them'],'opaque_addresses':['104AE','199FC'],'opaque_payload_read':False,'constant1A334_content_or_single_hash':False,'new_allocation':False,'product_baseline':{'round':53,'files':300,'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False},separators=(',',':')))

