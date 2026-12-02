"""R53 independent raw/relocation inventory, code spans only, no downstream reads."""
import hashlib,json,pathlib,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
RANGES=[(0x8282,0x8294),(0x829e,0x82c8),(0x10564,0x10586),(0x1063c,0x10642),(0x10642,0x10692),(0x10692,0x106b8),(0x106b8,0x106ec),(0x107b2,0x107c0)]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
inputs=[BIN,CAN,R2,PRODUCT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs};assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';canonical=json.loads(CAN.read_text('utf-8'));functions=[];pairs=[];edges=[]
for lo,hi in RANGES:
 with BIN.open('rb') as f:f.seek(lo-0x8000);raw=f.read(hi-lo)
 cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {hi-lo} @ {lo}',str(BIN)];fresh=json.loads(subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=30).stdout);rows=[r for r in canonical if lo<=r['addr']<hi];assert len(rows)==len(fresh);cursor=lo;records=[]
 for i,(r,c) in enumerate(zip(fresh,rows)):
  assert r['addr']==cursor and raw[cursor-lo:cursor-lo+r['size']].hex()==r['bytes'];cursor+=r['size']
  for k in ('addr','size','bytes','opcode'):assert r[k]==c[k]
  records.append({k:r[k] for k in ('addr','size','bytes','opcode','type','jump','fail') if k in r})
  if r['opcode'].startswith('auipc '):
   l=fresh[i+1];h=int.from_bytes(bytes.fromhex(r['bytes']),'little');w=int.from_bytes(bytes.fromhex(l['bytes']),'little');assert r['size']==l['size']==4 and h&127==0x17 and w&127 in (3,0x13,0x23) and (h>>7)&31==(w>>15)&31;kind='S' if w&127==0x23 else 'I';imm=((w>>25)<<5|((w>>7)&31)) if kind=='S' else w>>20;imm-=4096 if imm&2048 else 0;identity=(r['addr']+(h&0xfffff000)+imm)&0xffffffff
   if identity in (0x2000bfb0,0x2000bfb4,0x2000c1b4):base=0x2000bfb4;addend=identity-base;symbol='__tsl9_state_bfb4'
   elif identity==0x1041a:base=identity;addend=0;symbol='opaque1041Aaddress'
   elif identity==0x1049a:base=identity;addend=0;symbol='existingcodeaddress1049A;crossobjectbindingpending'
   elif identity==0x1063c:base=identity;addend=0;symbol='newcohortprivatecodeaddress1063C'
   else:base=identity;addend=0;symbol='unclassifiedaddress'
   pairs.append({'function':hex(lo),'hi':hex(r['addr']),'lo':hex(l['addr']),'kind':kind,'original_identity':hex(identity),'symbolic_base':hex(base),'addend':addend,'identity_role':symbol,'HI_register':(h>>7)&31,'LO_base_register':(w>>15)&31,'LO_opcode':l['opcode'],'HI_relocation_type':23,'LO_relocation_type':25 if kind=='S' else 24,'HI_instruction_mask':'0x00000fff','LO_instruction_mask':'0x01fff07f' if kind=='S' else '0x000fffff','LO_own_HI_anchor_required':True})
  if r['type']=='call' or r['type']=='jmp' and r.get('jump') is not None and not lo<=r['jump']<hi:
   w=int.from_bytes(bytes.fromhex(r['bytes']),'little');assert r['size']==4 and w&127==0x6f;rd=(w>>7)&31;assert rd in (0,1);target=r['jump'];edges.append({'function':hex(lo),'site':hex(r['addr']),'target':hex(target),'width':4,'rd':rd,'expected_type':17,'category':'newcohortprivate/public' if target in dict(RANGES) else 'existingpublic8202' if target==0x8202 else 'existinghidden9102alias' if target==0x9102 else 'unresolved105C8' if target==0x105c8 else 'unclassified'})
 assert cursor==hi;functions.append({'start':hex(lo),'end_exclusive':hex(hi),'bytes':hi-lo,'instructions':len(fresh),'raw_sha256':hashlib.sha256(raw).hexdigest(),'fresh_command':cmd,'full_raw_canonical_match':True,'records':records})
assert len(functions)==8 and sum(f['bytes'] for f in functions)==284 and sum(f['instructions'] for f in functions)==104;assert not any(p['identity_role']=='unclassifiedaddress' for p in pairs) and not any(e['category']=='unclassified' for e in edges)
product=json.loads(PRODUCT.read_text('utf-8'));assert product['round']==52 and len(product['files'])==295 and sha(PRODUCT)=='5cdd19911baf3caab35127fa5f481433e6c82fc7f57d97b5bd8dd78821574125';assert before=={str(p):sha(p) for p in inputs}
print(json.dumps({'schema':'R53-independent-control-relocation-static','passed':True,'source_sha256':before,'unchanged':True,'functions':functions,'direct_edges':edges,'PC_pairs':pairs,'expected_counts':{'functions':8,'code_bytes':284,'instructions':104,'calls':len(edges),'PC_pairs':len(pairs),'I_pairs':sum(p['kind']=='I' for p in pairs),'S_pairs':sum(p['kind']=='S' for p in pairs),'relocations':len(edges)+2*len(pairs)},'native_requirements':['Each4BJALretainsactualrdandtype17;localdefinedJALmustretainexplicitfixupifassemblerwouldresolveit','EachHI23hascorrectsymboladdendandLO24/25pointsitsownHIinstruction','Sformmaskpreservesrs2/base/funct3/opcodeandmasksonlysplitimmediate','OriginalPCrelativeidentitiesarelinkersymbolreferencesatnewplacement,notliterallycopiedAUIPCimmediates'],'data_scope':{'new_original_data_content_read':False,'new_allocation':False,'existing_state_origin':'2000BFB4','observed_addends':sorted(set(p['addend'] for p in pairs if p['identity_role']=='__tsl9_state_bfb4')),'1041A':'opaqueaddressonly;roleunknown;nocontentsorbodyread','105C8':'unresolvedcallee;bodyexcluded'},'product_baseline':{'round':52,'files':295,'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False},separators=(',',':')))
