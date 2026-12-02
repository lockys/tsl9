"""R46 six Timer bodies: bounded fresh read-only r2/raw/canonical evidence."""
import hashlib,json,pathlib,struct,subprocess
HERE=pathlib.Path(__file__).resolve().parent;ROOT=HERE.parents[3];ROUND=HERE.parent
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CANON=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
R2=pathlib.Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
MANIFEST=pathlib.Path(r'C:\Users\locky\Documents\projects\re-tsl9\export-manifest.json')
SCOPES=(('start',0x9388,0x93cc,19),('allocate',0x93ee,0x9432,24),('schedule',0x9432,0x94cc,54),('select',0x9770,0x977c,5),('initialize',0x9936,0x99c6,48),('cancel',0x1049a,0x104ae,5))
PAIR_SPECS=((0x9392,0x2000bec0,'timer',4),(0x939e,0x2000bec2,'timer',6),(0x93a6,0x2000bec1,'timer',5),(0x93ae,0x2000bebc,'timer',0),(0x93f0,0x2000bebc,'timer',0),(0x940a,0x2000becc,'timer',16),(0x9412,0x2000bec8,'timer',12),(0x9450,0x2000becc,'timer',16),(0x94a0,0x2000becc,'timer',16),(0x9944,0x2000bebc,'timer',0),(0x1049a,0x2000bfb4,'cancel_state',0),(0x104a2,0x1049a,'self',0))
EDGES=((0x941a,0x93cc,2,1),(0x944e,0x93ee,2,1),(0x9484,0x9388,2,0),(0x949e,0x93ee,2,1),(0x977a,0x9432,2,0),(0x9968,0x9a02,2,1),(0x99c4,0x93cc,2,0),(0x104aa,0x908e,4,0))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v
def edge(image,site,size):
 if size==4:
  w=struct.unpack_from('<I',image,site-0x8000)[0];assert w&127==0x6f;imm=((w>>31)<<20)|(((w>>21)&1023)<<1)|(((w>>20)&1)<<11)|(((w>>12)&255)<<12);return (site+sx(imm,21))&0xffffffff,w>>7&31,17
 w=struct.unpack_from('<H',image,site-0x8000)[0];assert w&3==1 and w>>13 in (1,5);imm=(((w>>12)&1)<<11)|(((w>>11)&1)<<4)|(((w>>9)&3)<<8)|(((w>>8)&1)<<10)|(((w>>7)&1)<<6)|(((w>>6)&1)<<7)|(((w>>3)&7)<<1)|(((w>>2)&1)<<5);return (site+sx(imm,12))&0xffffffff,1 if w>>13==1 else 0,45
def main():
 guards=[BIN,CANON,R2,MANIFEST,ROUND/'plan.md',pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in guards}
 assert before[str(BIN)]=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and before[str(CANON)]=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8' and before[str(MANIFEST)]=='06afee503c46fdb347e97610262acf4399a5cdf30494830d855e42d33a19226c'
 product=json.loads(MANIFEST.read_text(encoding='utf-8-sig'));assert len(product['files'])==259 and product['source_model_inputs']==190;productroot=MANIFEST.parent.resolve()
 for row in product['files']:
  p=(productroot/row['file']).resolve();assert p.is_relative_to(productroot) and p.stat().st_size==row['bytes'] and sha(p)==row['sha256']
 image=BIN.read_bytes();canon=json.loads(CANON.read_text(encoding='utf-8-sig'));records=[];by={};commands=[]
 for name,start,end,count in SCOPES:
  argv=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {count} @ {start}',str(BIN)]
  r=subprocess.run(argv,capture_output=True,text=True,encoding='utf-8',timeout=30,check=True);fresh=json.loads(r.stdout);old=[o for o in canon if start<=o['addr']<end]
  assert len(fresh)==len(old)==count and fresh[0]['addr']==start and fresh[-1]['addr']+fresh[-1]['size']==end and all(a['addr']+a['size']==b['addr'] for a,b in zip(fresh,fresh[1:]))
  for a,b in zip(fresh,old):
   assert all(a.get(k)==b.get(k) for k in ('addr','size','bytes','opcode','type')) and image[a['addr']-0x8000:a['addr']-0x8000+a['size']].hex()==a['bytes'];by[a['addr']]=a
  raw=image[start-0x8000:end-0x8000];records.append({'name':name,'start':hex(start),'end_exclusive':hex(end),'instructions':count,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'raw_hex':raw.hex(),'body':[{k:o[k] for k in ('addr','size','bytes','opcode','type')} for o in fresh]});commands.append({'argv':argv,'exit':r.returncode,'stdout_sha256':hashlib.sha256(r.stdout.encode()).hexdigest(),'stderr_sha256':hashlib.sha256(r.stderr.encode()).hexdigest()})
 assert len(by)==155 and sum(r['bytes'] for r in records)==466;pairs=[]
 for hi,dest,role,addend in PAIR_SPECS:
  a,b=struct.unpack_from('<II',image,hi-0x8000);op=b&127;assert a&127==0x17 and op in (3,19,35) and a>>7&31==b>>15&31
  imm=sx(b>>20,12) if op!=35 else sx(((b>>25)<<5)|((b>>7)&31),12);actual=(hi+sx(a&0xfffff000,32)+imm)&0xffffffff;assert actual==dest
  pairs.append({'hi_site':hex(hi),'lo_site':hex(hi+4),'original_target':hex(dest),'role':role,'addend':addend,'high_register':a>>7&31,'low_opcode':op,'low_is_store':op==35,'hi_type':23,'lo_type':25 if op==35 else 24,'self_reference_must_have_real_relocations':role=='self'})
 edges=[]
 for site,dest,size,rd in EDGES:
  actual,reg,typ=edge(image,site,size);assert actual==dest and reg==rd;edges.append({'site':hex(site),'target':hex(dest),'bytes':size,'rd':rd,'type':typ,'tail':rd==0,'callee_semantics_in_deep_scope':dest in (0x9388,0x93ee,0x9432)})
 owners={o['addr']:b['name'] for b in records for o in b['body']}
 assert {o['addr'] for o in by.values() if o['type'] in ('call','jmp') and (o.get('jump') not in owners or owners[o['addr']]!=owners[o['jump']])}=={x[0] for x in EDGES}
 rom=[]
 for load,call,offset,tail,role in ((0x9406,0x9408,104,False,'free old state+16'),(0x942a,0x9430,112,True,'allocate raw32(count*6)'),(0x993a,0x994c,72,False,'fill timer state; raw count20')):
  assert by[load]['opcode']==('lw t1, 112(a5)' if tail else f'lw a5, {offset}(a5)') and by[call]['opcode']==('jr t1' if tail else 'jalr a5')
  rom.append({'pointer_load':hex(load),'call':hex(call),'pointer_address':hex(0x40000+offset),'fresh_pointer_read':True,'tail':tail,'role':role,'physical_binding_or_effect_proven':False})
 assert {o['addr'] for o in by.values() if o['type'] in ('ucall','rjmp')}=={0x9408,0x9430,0x994c}
 required={0x938e:'lbu a4, 2(a5)',0x9396:'lbu a5, -1234(a5)',0x93a2:'sb zero, -1244(a5)',0x93aa:'sb zero, -1253(a5)',0x93b2:'sw zero, -1266(a5)',0x93ba:'sh zero, 1060(a5)',0x93be:'lhu a4, 1024(a5)',0x93fc:'lw a0, 16(a5)',0x9400:'beqz a0, 0x941c',0x941e:'mul a0, s0, a0',0x943e:'bltu a5, a0, 0x949c',0x9478:'sh zero, 0(s0)',0x9488:'sh a3, 0(a4)',0x948c:'sh a2, 2(a4)',0x9490:'sh a1, 4(a4)',0x94b4:'sh s0, 2(a0)',0x94bc:'sh zero, 6(a0)',0x9940:'li a2, 20',0x9978:'divu a4, a4, a5',0x9988:'sh a4, 1064(a5)',0x998c:'lhu a4, 1052(a5)',0x9998:'lhu a4, 1056(a5)',0x99a4:'lhu a4, 1040(a5)',0x99b6:'lhu a4, 1036(a5)'}
 for site,op in required.items():assert by[site]['opcode']==op
 assert sum(p['lo_type']==24 for p in pairs)==4 and sum(p['lo_type']==25 for p in pairs)==8 and sum(e['bytes'] for e in edges)+8*len(pairs)==114
 assert before=={str(p):sha(p) for p in guards}
 print(json.dumps({'schema':'R46-independent-Timer-init-static','pass':True,'instructions':155,'body_bytes':466,'bodies':records,'canonical_matches_fresh_r2':True,'binary_bytes_match':True,'PC_pairs':pairs,'direct_edges':edges,'ROM_calls':rom,'source_tool_sha256':before,'guards_unchanged':True,'r2_commands':commands,'initial_product_baseline':{'files':259,'model_inputs':190,'all_member_sizes_hashes_verified':True,'manifest_sha256':before[str(MANIFEST)]},'timer_start':{'state_base':'0x2000bebc','gate_read_order':['config[gp+84]->byte2','state+4'],'write_order':[{'state_offset':6,'width':1},{'state_offset':5,'width':1},{'state_offset':0,'width':4},{'absolute':'0x40000424','width':2},{'absolute':'0x40000400','width':2,'fresh_halfword_read_before_OR1':True}]},'allocator':{'old_pointer_offset':16,'conditional_free':True,'clear_offsets_after_free':[16,12],'stop_call_after_free':True,'null_old_pointer_skips_clear_and_stop':True,'request':'u32(count*6)','bounded_or_zeroed_return_proven':False},'schedule':{'raw_unsigned_threshold':19,'small_allocation':'(N+1)*6 for N<=19','small_initialized_records':'N triplets of U16[3000,40,80]','sentinel_width':2,'remaining_sentinel_record_bytes_not_written':4,'large_allocation_operand':12,'large_record_stores':[{'offset':0,'width':2,'value':3000},{'offset':2,'width':2,'value':'low16(raw original count)'},{'offset':4,'width':2,'value':0},{'offset':6,'width':2,'value':0}],'large_bytes8_to11_not_written':True,'allocation_failure_stored_to_state_before_test':True,'9486_independent_function':False},'timer_initialize':{'fill_raw_operand':20,'clock_divisor':1000000,'prescaler':'low16((u32(clock)/1000000)-1)','small_clock_underflow':'0xffff','physical_clock_or_rate_proven':False},'cancel':{'state_address':'0x2000bfb4','state_store_width':1,'callback_original_address':'0x1049a','actual_new_self_symbol_required':True,'tail_target':'0x908e'},'native_normalization_bytes':114,'native_literal_bytes_required':352,'original_executed':False,'authored_target_executed':False,'emulation':False,'network':False,'hardware':False,'identity_chain_inspected':False,'excluded_callback_bodies_inspected':False,'peer6_RF_semantics_independently_reviewed':False},indent=2))
if __name__=='__main__':main()
