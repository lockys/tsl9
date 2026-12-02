"""R51 BOOT reset static decoder; only code spans and address metadata, no payloads."""
import hashlib,json,pathlib,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;BINROOT=ROOT/'apk-analysis/tsl9-server-current';BOOT=BINROOT/'TSL9-boot-api-payload.bin';RUNTIME=BINROOT/'TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');OBS=ROUND/'observed-reset-layouts.json';OLDUNIT=FH/'fiftieth-round/independent-ble-framing/unit-evidence.json';CONFIG=FH/'thirty-ninth-round/independent-config/unit-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(65536),b''):h.update(chunk)
 return h.hexdigest()
inputs=[BOOT,RUNTIME,CAN,R2,OBS,ROUND/'fresh-reset-boot.json',ROUND/'fresh-reset-runtime.json',OLDUNIT,CONFIG,PRODUCT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
assert sha(BOOT)=='650cbb626d45c94ea7617c4647c6fc184bc6dcf0d21615f62c5d4b119e8162bb' and sha(RUNTIME)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def decode(code,pc):
 def w(off):return int.from_bytes(code[off:off+4],'little')
 def pair(off,reg):
  h=w(off);l=w(off+4);assert h&127==0x17 and l&0x707f==0x13 and h>>7&31==l>>7&31==l>>15&31==reg
  return (pc+off+(h&0xfffff000)+sx(l>>20,12))&0xffffffff
 def gpaddi(off,reg):
  a=w(off);assert a&0x707f==0x13 and a>>7&31==reg and a>>15&31==3
  return (gp+sx(a>>20,12))&0xffffffff
 def jal(off,rd):
  a=w(off);assert a&127==0x6f and a>>7&31==rd;imm=((a>>31)<<20)|((a>>12&255)<<12)|((a>>20&1)<<11)|((a>>21&1023)<<1)
  return (pc+off+sx(imm,21))&0xffffffff
 gp=pair(0,3);sp=pair(8,2);load=pair(16,10);assert w(24)==0x00018593;de=gpaddi(28,12);bs=gpaddi(52,10);be=pair(56,11);vector=pair(102,5);clock=jal(118,1);main=pair(122,5);rom=jal(134,0)
 assert code[78:102]==bytes.fromhex('fd42739002bc8d4273904280b72200009382828873a00230') and code[110:118]==bytes.fromhex('93e2320073905230') and code[130:134]==bytes.fromhex('73901234') and code[138:148]==bytes.fromhex('730020307300203001a0')
 assert all(x%4==0 for x in (gp,sp,load,de,bs,be,vector)) and gp<=de==bs<=be<=sp
 return {'reset':pc,'reset_bytes':148,'gp':gp,'sp':sp,'data_load':load,'data_start':gp,'data_end':de,'bss_start':bs,'bss_end':be,'vector':vector,'runtime_entry':main,'rom_entry':rom,'clock_entry':clock,'data_bytes':de-gp,'bss_bytes':be-bs,'stack_gap':sp-be}
layouts={};proofs=[];canonical=json.loads(CAN.read_text('utf-8'));observed=json.loads(OBS.read_text('utf-8'))
for kind,p,base,start in [('boot',BOOT,0x1000,0x2bd8),('runtime',RUNTIME,0x8000,0x183fe)]:
 with p.open('rb') as f:f.seek(start-base);code=f.read(148)
 assert len(code)==148;command=[str(R2),'-N','-q','-a','riscv','-b','32','-m',hex(base),'-c',f'pDj 148 @ {start}',str(p)];fresh=json.loads(subprocess.run(command,capture_output=True,text=True,check=True,timeout=30).stdout);assert len(fresh)==40;parent=json.loads((ROUND/('fresh-reset-'+kind+'.json')).read_text('utf-8'));assert len(parent)==40;cursor=start;records=[]
 for r,pref in zip(fresh,parent):
  assert r['addr']==cursor and code[cursor-start:cursor-start+r['size']].hex()==r['bytes'];cursor+=r['size']
  for k in ('addr','size','bytes','opcode','jump','fail'):assert r.get(k)==pref.get(k)
  if kind=='boot':records.append({k:r[k] for k in ('addr','size','bytes','opcode','jump','fail') if k in r})
 assert cursor==start+148
 if kind=='runtime':
  can=[r for r in canonical if start<=r['addr']<cursor];assert len(can)==40
  for a,b in zip(can,fresh):
   for k in ('addr','size','bytes','opcode'):assert a[k]==b[k]
 layout=decode(code,start);assert all(layout[k]==v for k,v in observed[kind].items());layouts[kind]=layout;proofs.append({'kind':kind,'source':str(p),'base':hex(base),'range':[hex(start),hex(cursor)],'code_bytes':148,'instructions':40,'code_sha256':hashlib.sha256(code).hexdigest(),'fresh_command':command,'raw_parent_fresh_match':True,'canonical_Runtime_match':kind=='runtime','deep_BOOT_records':records,'Runtime_other_body_decoded':False})
assert layouts['boot']['clock_entry']==0x2c78 and layouts['runtime']['clock_entry']==0x1849e and layouts['boot']['runtime_entry']==0x1a52 and layouts['runtime']['runtime_entry']==0x8fe6 and layouts['boot']['rom_entry']==layouts['runtime']['rom_entry']==0x40000
old=json.loads(OLDUNIT.read_text('utf-8'));config=json.loads(CONFIG.read_text('utf-8'));bp=[x for x in old['runs'][0]['review']['PC_pair_proofs'] if x['target']=='__tsl9_bridge_slots_c790'];cp=[x for x in config['runs'][0]['review']['PC_pair_proofs'] if x['symbol']=='__tsl9_config_records'];assert len(bp)==len(cp)==1 and int(bp[0]['original_identity'],16)==int(cp[0]['original_identity'],16)==0x2000c790
product=json.loads(PRODUCT.read_text('utf-8'));assert product['round']==50 and len(product['files'])==284 and sha(PRODUCT)=='a16c71a0e773366535de81cf0058dfff3a8b3d682c29e28b897942d6cc93bfc6';assert before=={str(p):sha(p) for p in inputs}
out={'schema':'R51-independent-BOOT-reset-memory-static','passed':True,'source_sha256':before,'unchanged':True,'code_proofs':proofs,'observed_layouts':layouts,'BOOT_control_contract':{'first_gp_sp':'No stack/prologue before AUIPC/ADDI gp and sp pairs','data_copy':'unsigned branch skips when destination>=end; otherwise LW/SW words and bothpointers+4, unsignedbackedge','bss_clear':'unsigned branch skips when start>=end; otherwise SWzero andpointer+4, unsignedbackedge','original_aligned_word_iterations':{'data':26,'BSS':5710},'CSR_order':['0xBC0=31','0x804=3','mstatus OR0x1888','mtvec=0x1038|3','JALra0x2C78','mepc=0x1A52','JALx00x40000'],'post_JAL_tails':['MRET@2C62','MRET@2C66','C.J0@2C6A'],'physical_memory_validation':False,'ROM_handoff_implementation_known':False},'comparison':{'same':['GP20004000','SP20010000','148B40instructionresetshape','wordcopy/clear','CSRorder','ROM40000tail'],'BOOT_data_bytes':104,'Runtime_data_bytes':136,'BOOT_BSS_bytes':22840,'Runtime_BSS_bytes':35016,'data_end_delta':32,'BSS_end_delta':12208,'BSS_size_delta':12176,'BOOT_numeric_gap_to_SP':26208,'Runtime_numeric_gap_to_SP':14000,'gap_is_stack_capacity_proof':False,'layouts_interchangeable':False,'BOOT_reset_may_be_reused_as_Runtime_linker_configuration':False},'duplicate_C790_origin':{'earlier_bridge_reference':bp[0],'existing_config_reference':cp[0],'original_numeric_identity':'2000C790','corrected_symbol':'__tsl9_config_records','new_alias_or_allocation_required':False,'structural_identity_extent_or_ownership_proved':False},'content_access_boundary':{'initialized_data_payload_read':False,'callback_or_lookup_contents_read':False,'opaque_constant_contents_read':False,'opaque_constant_individual_hash':False,'whole_carrier_hashes_for_identity_only':True,'only_binary_spans_inspected':'BOOT2BD8..2C6C and Runtime183FE..18492'},'unknowns':['physicalRAM/ROMandrelocationlayout','initializeddatacontents/pointers','resetexecutioneffects/IRQandstackbudget','clockandmaincalleebehavioroutsideprovidedmetadata','BOOTRuntimehandoff/OTAacceptance/fullreplacementvshybrid'],'product_baseline':{'round':50,'files':284,'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False}
print(json.dumps(out,separators=(',',':')))
