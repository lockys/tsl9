"""R47 CAN descriptor/HAL: bounded fresh static raw/canonical/r2 audit."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
SCOPES=(('descriptor',0x12780,0x12820,60),('controller',0x188f6,0x189f8,79))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def main():
 guard=[BIN,CANON,R2,MANIFEST,ROUND/'plan.md',pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guard}
 assert before[str(BIN)]=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and before[str(CANON)]=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8' and before[str(MANIFEST)]=='f8158c651e59a8b2a6694b55cf1963da2550c6576ccda4c7b3680bc68fd522fb'
 product=json.loads(MANIFEST.read_text(encoding='utf-8-sig'));assert len(product['files'])==264 and product['source_model_inputs']==193;root=MANIFEST.parent.resolve()
 for row in product['files']:
  p=(root/row['file']).resolve();assert p.is_relative_to(root) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
 image=BIN.read_bytes();canon=json.loads(CANON.read_text(encoding='utf-8-sig'));records=[];commands=[];by={}
 for name,start,end,count in SCOPES:
  argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {count} @ {start}',str(BIN)]
  r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True);fresh=json.loads(r.stdout);old=[o for o in canon if start<=o['addr']<end]
  assert len(fresh)==len(old)==count and fresh[0]['addr']==start and fresh[-1]['addr']+fresh[-1]['size']==end and all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]))
  for a,b in zip(fresh,old):
   assert all(a.get(k)==b.get(k) for k in ('addr','size','bytes','opcode','type')) and image[a['addr']-0x8000:a['addr']-0x8000+a['size']].hex()==a['bytes'];by[a['addr']]=a
  raw=image[start-0x8000:end-0x8000];records.append({'name':name,'start':hex(start),'end_exclusive':hex(end),'instructions':count,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':[{k:o[k] for k in ('addr','size','bytes','opcode','type')} for o in fresh]});commands.append({'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()})
 assert len(by)==139 and sum(x['bytes'] for x in records)==418
 w=struct.unpack_from('<I',image,0x12808-0x8000)[0];assert w&127==0x6f and (w>>7&31)==1;imm=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12);assert (0x12808+sx(imm,21))&0xffffffff==0x188f6
 edges=[{'site':'0x12808','target':'0x188f6','bytes':4,'rd':1,'type':17,'tail':False,'callee_semantics_in_deep_scope':True}]
 owner={o['addr']:b['name'] for b in records for o in b['body']};assert {o['addr'] for o in by.values() if o['type'] in ('call','jmp') and (o.get('jump') not in owner or owner[o['addr']]!=owner[o['jump']])}=={0x12808}
 assert not any(o['opcode'].startswith('auipc ') for o in by.values())
 rom=[]
 for load,call,offset,role in ((0x12784,0x127a0,72,'fill'),(0x127b6,0x127bc,76,'copy')):
  assert by[load]['opcode']==f'lw a5, {offset}(a5)' and by[call]['opcode']=='jalr a5';rom.append({'pointer_load':hex(load),'call':hex(call),'pointer_address':hex(0x40000+offset),'fresh_pointer_read':True,'role':role,'physical_binding_or_effect_proven':False})
 assert {o['addr'] for o in by.values() if o['type']=='ucall'}=={0x127a0,0x127bc}
 required={0x12786:'addi sp, sp, -176',0x1278c:'li a2, 112',0x1279c:'addi a0, sp, 32',0x127aa:'bltu a5, s0, 0x127b2',0x127ae:'andi a2, s0, 255',0x127c6:'li s2, 14',0x127d8:'sw zero, 20(sp)',0x127da:'sb s1, 22(sp)',0x127ee:'sw zero, 24(sp)',0x127f0:'sb s4, 23(sp)',0x127f4:'sh a2, 12(sp)',0x127f8:'sh a3, 14(sp)',0x127fc:'sh a4, 16(sp)',0x12800:'sh a5, 18(sp)',0x12804:'sw s3, 28(sp)',0x18902:'lbu a5, 10(a0)',0x18914:'sll a2, a6, a5',0x18922:'lbu a1, 12(a0)',0x18930:'slli a5, a5, 0x3',0x18958:'lbu a4, 11(a0)',0x18970:'lhu a4, 8(a0)',0x18988:'lw a4, 16(a0)',0x1898c:'bne a4, a5, 0x1899e',0x189ae:'bne a1, a6, 0x18958',0x189ba:'slli a5, a5, 0x3',0x189e8:'bne a4, a3, 0x18988'}
 for site,op in required.items():assert by[site]['opcode']==op
 reads=[]
 for site,addr,op,path in ((0x188fe,0x40006600,'lw a3, 512(a4)','entry'),(0x18910,0x4000661c,'lw a1, 540(a4)','disable'),(0x18928,0x4000660c,'lw a1, 524(a4)','scale0'),(0x189b2,0x4000660c,'lw a1, 524(a4)','scale1'),(0x18966,0x40006604,'lw a4, 516(a5)','mode0'),(0x189de,0x40006604,'lw a4, 516(a5)','mode_nonzero'),(0x1897e,0x40006614,'lw a4, 532(a5)','FIFO0'),(0x189ec,0x40006614,'lw a4, 532(a5)','FIFO1'),(0x18994,0x4000661c,'lw a4, 1564(a5)','enable_exact1'),(0x189a2,0x40006600,'lw a4, 1536(a5)','exit')):
  assert by[site]['opcode']==op;reads.append({'site':hex(site),'address':hex(addr),'width':4,'path':path,'fresh_read':True})
 writes=[]
 for site,op in ((0x1890c,'sw a3, 512(a4)'),(0x1891e,'sw a1, 540(a4)'),(0x18934,'sw a1, 524(a4)'),(0x189be,'sw a1, 524(a4)'),(0x18948,'sw a1, 576(a5)'),(0x189d2,'sw a1, 576(a5)'),(0x18954,'sw a4, 580(a5)'),(0x1896c,'sw a4, 516(a5)'),(0x18984,'sw a3, 532(a5)'),(0x189f2,'sw a4, 532(a5)'),(0x1899a,'sw a2, 1564(a5)'),(0x189a8,'sw a4, 1536(a5)')):
  assert by[site]['opcode']==op;writes.append({'site':hex(site),'opcode':op,'width':4})
 assert before=={str(p):sha(p) for p in guard}
 print(json.dumps({'schema':'R47-independent-CAN-filter-static','pass':True,'instructions':139,'body_bytes':418,'bodies':records,'canonical_matches_fresh_r2':True,'binary_bytes_match':True,'PC_pairs':[],'direct_edges':edges,'ROM_calls':rom,'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':commands,'initial_product_baseline':{'files':264,'model_inputs':193,'all_member_sizes_hashes_verified':True,'manifest_sha256':before[str(MANIFEST)]},'descriptor':{'frame_bytes':176,'scratch_offset':32,'scratch_bytes':112,'descriptor_offset':12,'descriptor_bytes':20,'saved_registers':{'s4':152,'s3':156,'s2':160,'s1':164,'s0':168,'ra':172},'clear_raw_operand':112,'copy_raw_operand':'112 if raw unsigned length>112 else low8(length)','bank_loop_count':14,'bank_values':[0,13],'source_stride':8,'input_halfword_consumed_bits':[0,10],'all_descriptor_bytes_initialized_each_iteration':True,'field_values':{'u16[0,2,4,6]':'low16(input_u16<<5)','u16[8]':0,'u8[10]':'bank','u8[11]':1,'u32[12]':0,'u32[16]':1},'raw_normal_return':'last descriptor stack address; lifetime ends at epilogue','fake_native_SP_or_valid_pointer_return_permitted':False},'controller':{'base':'0x40006400','fresh_register_reads':reads,'register_writes':writes,'mask':'1 << (u8[10]&31)','bank_register_addresses':['0x40006640+(u8[10]*8)','0x40006644+(u8[10]*8)'],'legal_bank_guard_observed':False,'scale_selector':'u8[12]:0/1/other','mode_selector':'u8[11]:zero/nonzero','FIFO_selector':'u16[8]:0 clears/1 sets/other skips','activation_selector':'u32[16]==1 only','scale0_data_read_order':[2,6,4,0],'scale1_data_read_order':[2,0,4,6],'scale0_first_word':'u16[6]<<16 | u16[2]','scale0_second_word':'u16[4]<<16 | u16[0]','scale1_first_word':'u16[0]<<16 | u16[2]','scale1_second_word':'u16[4]<<16 | u16[6]','scale_other_still_updates_mode_FIFO_activation':True,'first_data_write_precedes_final_halfword_read':True,'raw_normal_return':'unchanged input a0','hardware_success_proven':False},'native_normalization_bytes':4,'native_literal_bytes_required':414,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'identity_chain_inspected':False,'excluded_callback_bodies_inspected':False,'peer3_route_SPI_semantics_independently_reviewed':False},indent=2))
if __name__=='__main__':main()
