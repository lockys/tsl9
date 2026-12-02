"""R45 independent CAN init: bounded fresh read-only r2/raw/canonical audit."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent; ROOT=HERE.parents[3]; ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
SCOPES=(('initializer',0x12b9c,0x12c5e,62),('controller_init',0x18804,0x188f6,99))
EXPECTED_BIN='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
EXPECTED_CANON='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8'
EXPECTED_MANIFEST='95cc39f82c30288d2a05115b316fa60fa26df53a9c581df6b3b85ac78b082f7f'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sx(x,b):return x-(1<<b) if x&(1<<(b-1)) else x
def jal(image,site):
 w=struct.unpack_from('<I',image,site-0x8000)[0];assert w&127==0x6f
 imm=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12)
 return (site+sx(imm,21))&0xffffffff,(w>>7)&31
def main():
 guards=[BIN,CANON,R2,MANIFEST,ROUND/'plan.md',pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guards}
 assert before[str(BIN)]==EXPECTED_BIN and before[str(CANON)]==EXPECTED_CANON and before[str(MANIFEST)]==EXPECTED_MANIFEST
 image=BIN.read_bytes();canon=json.loads(CANON.read_text(encoding='utf-8-sig'));records=[];by={};commands=[]
 for name,start,end,count in SCOPES:
  argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {count} @ {start}',str(BIN)]
  r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True);fresh=json.loads(r.stdout);old=[o for o in canon if start<=o['addr']<end]
  assert len(fresh)==len(old)==count and fresh[0]['addr']==start and fresh[-1]['addr']+fresh[-1]['size']==end
  assert all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]))
  for a,b in zip(fresh,old):
   assert all(a.get(k)==b.get(k) for k in ('addr','size','bytes','opcode','type'))
   assert image[a['addr']-0x8000:a['addr']-0x8000+a['size']].hex()==a['bytes'];by[a['addr']]=a
  raw=image[start-0x8000:end-0x8000]
  records.append({'name':name,'start':hex(start),'end_exclusive':hex(end),'bytes':len(raw),'instructions':count,'sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':[{k:o[k] for k in ('addr','size','bytes','opcode','type')} for o in fresh]})
  commands.append({'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()})
 assert len(by)==161 and sum(r['bytes'] for r in records)==436
 pairs=[]
 for hi,lo,target,name in ((0x12bae,0x12bb2,0x2000c034,'existing_CAN_slots'),(0x12bc0,0x12bc4,0x2000c1b4,'second_clear_block')):
  a,b=struct.unpack_from('<II',image,hi-0x8000);assert a&127==0x17 and b&0x707f==0x13 and a>>7&31==b>>7&31==b>>15&31==10
  actual=(hi+sx(a&0xfffff000,32)+sx(b>>20,12))&0xffffffff;assert actual==target
  pairs.append({'hi_site':hex(hi),'lo_site':hex(lo),'original_target':hex(actual),'target_role':name,'register':10,'new_image_symbol_required':True,'reloc_types':[23,24]})
 edges=[]
 for site,target in ((0x12bd6,0x9a02),(0x12be8,0x9a02),(0x12bf4,0x8518),(0x12c3e,0x18804)):
  actual,rd=jal(image,site);assert actual==target and rd==1
  edges.append({'site':hex(site),'target':hex(target),'bytes':4,'rd':1,'reloc_type':17,'callee_semantics_in_deep_scope':target==0x18804})
 assert {o['addr'] for o in by.values() if o['type']=='call'}=={int(e['site'],16) for e in edges}
 rom=[]
 for load,call,length in ((0x12ba4,0x12bb6,384),(0x12bb8,0x12bc8,228)):
  assert by[load]['opcode']=='lw a5, 72(s0)' and by[call]['opcode']=='jalr a5'
  rom.append({'pointer_load':hex(load),'call':hex(call),'pointer_address':'0x40048','fresh_pointer_read':True,'a1':0,'a2_raw':length,'units_and_physical_effect_unverified':True})
 assert {o['addr'] for o in by.values() if o['type']=='ucall'}=={0x12bb6,0x12bc8}
 required={0x12b9c:'addi sp, sp, -48',0x12b9e:'sw s0, 40(sp)',0x12ba6:'sw ra, 44(sp)',0x12bec:'li a2, 32',0x12bfa:'sw a5, 12(sp)',0x12c00:'sh a5, 4(sp)',0x12c08:'lw a4, 0(a5)',0x12c30:'sh a5, 0(sp)',0x12c42:'lw a5, 1044(s0)',0x12c48:'ori a5, a5, 2',0x12c4c:'sw a5, 1044(s0)',0x18804:'lw a4, 0(a0)',0x1880c:'lw a4, 0(a0)',0x18816:'lw a3, 4(a5)',0x18820:'lw a4, 4(a5)',0x18822:'li a0, 0',0x188a6:'lhu a3, 0(a1)',0x188aa:'addi a3, a3, -1',0x188ae:'sw a4, 28(a5)',0x188b0:'lw a4, 0(a5)',0x188b8:'lw a3, 4(a5)',0x188c2:'lw a0, 4(a5)',0x188c8:'andi a0, a0, 1'}
 for site,op in required.items():assert by[site]['opcode']==op,(hex(site),by[site]['opcode'])
 stage=[]
 for off,bit,compare,read,set_site,clear_site,next_read,store in ((8,7,0x1882c,0x18830,0x18832,0x188ce,0x18836,0x18838),(12,6,0x1883c,0x18840,0x18842,0x188d6,0x18846,0x18848),(16,5,0x1884c,0x18850,0x18852,0x188de,0x18856,0x18858),(20,4,0x1885c,0x18860,0x18862,0x188e6,0x18866,0x18868),(24,3,0x1886c,0x18870,0x18872,0x188ec,0x18876,0x18878),(28,2,0x1887c,0x18880,0x18882,0x188f2,None,0x18886)):
  assert by[read]['opcode']=='lw a4, 0(a5)' and by[store]['opcode']=='sw a4, 0(a5)'
  assert by[set_site]['opcode']==f'ori a4, a4, {1<<bit}' and by[clear_site]['opcode']==f'andi a4, a4, {-1-(1<<bit)}'
  if next_read is not None:assert by[next_read]['opcode']==f'lw a3, {off+4}(a1)'
  stage.append({'descriptor_word_offset':off,'exact_equal_to_1_sets_bit':bit,'comparison_site':hex(compare),'set_path_fresh_control_read':hex(read),'clear_path_fresh_control_read':hex(clear_site-2),'next_descriptor_load_before_current_control_store':None if next_read is None else hex(next_read),'current_control_store':hex(store)})
 assert before=={str(p):sha(p) for p in guards}
 print(json.dumps({'schema':'R45-independent-CAN-init-static','pass':True,'instructions':161,'body_bytes':436,'bodies':records,'canonical_matches_fresh_r2':True,'binary_bytes_match':True,'PC_pairs':pairs,'direct_edges':edges,'ROM_calls':rom,'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':commands,'address_relationships':{'slot_base':'0x2000c034','second_base':'0x2000c1b4','status_base':'0x2000c28c','slot_to_second_delta':384,'second_to_status_delta':216,'second_raw_fill_operand':228,'status_offset_within_second_operand_numeric_interval':True,'operand_bytes_or_actual_fill_effect_proven':False},'descriptor':{'frame_bytes':48,'descriptor_offset':0,'requested_zero_operand':32,'saved_registers':{'s0':40,'ra':44},'explicit_stores':[{'site':'0x12bfa','offset':12,'width':4,'value':1},{'site':'0x12c00','offset':4,'width':2,'value':1029},{'site':'0x12c30','offset':0,'width':2,'value':'clock-match 8/10/12; otherwise initial value'}],'clock_cases':[{'global_word':120000000,'halfword':10,'tail':'0x12c56'},{'global_word':144000000,'halfword':12,'tail':'0x12c5a'},{'global_word':96000000,'halfword':8,'site':'0x12c2e'}],'unknown_clock_has_no_fallback_store':True,'helper_return_tested_by_caller':False,'post_call_fresh_control_RMW':'RAM/MMIO[0x40006414] |= 2'},'controller':{'entry_control_fresh_RMWs':[{'clear_mask':2,'read':'0x18804','write':'0x1880a'},{'set_mask':1,'read':'0x1880c','write':'0x18812'}],'polls':[{'budget':65536,'loop_read':'0x18816','break_bit0':1,'fresh_after_loop':'0x18820','fresh_zero_returns':0},{'budget':65536,'loop_read':'0x188b8','break_bit0':0,'fresh_after_loop':'0x188c2','returns':'(~fresh_status)&1'}],'maximum_loop_plus_final_reads_each':65537,'flags_in_order':stage,'timing_read_order':[{'site':'0x18888','offset':2,'width':1},{'site':'0x1888c','offset':3,'width':1},{'site':'0x18896','offset':4,'width':1},{'site':'0x1889e','offset':5,'width':1},{'site':'0x188a6','offset':0,'width':2}],'timing_expression_u32':'(u8[2]<<30)|(u8[3]<<24)|(u8[4]<<16)|(u8[5]<<20)|(u16[0]-1)','timing_destination_offset':28,'prescaler_zero_raw_underflow':'0xffffffff','field_masks_or_range_checks_observed':False,'normal_scalar_domain':[0,1],'physical_success_proven':False},'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'identity_chain_inspected':False,'excluded_callback_bodies_inspected':False,'peer_SPI_semantics_independently_reviewed':False},indent=2))
if __name__=='__main__':main()
