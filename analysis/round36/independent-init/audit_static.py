"""R36 bounded native entry/init/reset-memory evidence. No original execution."""
import hashlib,json,pathlib,re,struct,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[BIN,CAN,R2,PRODUCT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';raw=BIN.read_bytes();can=json.loads(CAN.read_text('utf-8'));ranges=[];rows_by_name={}
for name,lo,hi in [('runtime_entry',0x8fe6,0x8ff8),('initializer',0x922e,0x926e),('first_clock_update',0x18588,0x18636),('reset_memory_prefix',0x183fe,0x1844c)]:
 rows=[r for r in can if lo<=r['addr']<hi];fresh=json.loads(subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {len(rows)} @ {lo}',str(BIN)],capture_output=True,text=True,check=True,timeout=30).stdout);assert len(rows)==len(fresh);cursor=lo;records=[]
 for a,b in zip(rows,fresh):
  assert a['addr']==b['addr']==cursor
  for key in ('size','bytes','opcode'):assert a[key]==b[key]
  assert raw[cursor-0x8000:cursor-0x8000+a['size']].hex()==a['bytes'];cursor+=a['size'];records.append({k:a[k] for k in ('addr','size','bytes','opcode','type','jump','fail') if k in a})
 assert cursor==hi;data=raw[lo-0x8000:hi-0x8000];ranges.append({'name':name,'start':hex(lo),'end_exclusive':hex(hi),'bytes':hi-lo,'instructions':len(rows),'sha256':hashlib.sha256(data).hexdigest(),'records':records});rows_by_name[name]=rows
entry=rows_by_name['runtime_entry'];init=rows_by_name['initializer'];clock=rows_by_name['first_clock_update'];reset=rows_by_name['reset_memory_prefix'];calls=[]
for name in ('runtime_entry','initializer'):
 for r in rows_by_name[name]:
  if r.get('type')=='call':calls.append({'caller':name,'site':hex(r['addr']),'width':r['size'],'target':hex(r['jump']),'rd':'ra','required_relocation':45 if r['size']==2 else 17})
tail=init[-1];assert tail['addr']==0x926a and tail['size']==4 and tail['jump']==0x179ca and int(tail['bytes'][0:2],16)==0x6f
assert len([x for x in calls if x['caller']=='initializer'])==14 and [x['site'] for x in calls if x['width']==2]==['0x8fea','0x9246','0x924c']
assert not any(r.get('type') in ('call','ucall') for r in clock)
for r in clock:
 if r.get('jump') is not None:assert 0x18588<=r['jump']<0x18636
def pc_identity(hi,lo):
 a=next(r for r in reset if r['addr']==hi);b=next(r for r in reset if r['addr']==lo);m=re.fullmatch(r'auipc (\w+), 0x([0-9a-f]+)',a['opcode']);n=re.fullmatch(r'addi (\w+), (\w+), (-?\d+)',b['opcode']);assert m and n and m[1]==n[1]==n[2];upper=int(m[2],16)<<12;return {'hi':hex(hi),'lo':hex(lo),'register':m[1],'identity':hex((hi+upper+int(n[3]))&0xffffffff)}
identities=[pc_identity(*p) for p in [(0x183fe,0x18402),(0x18406,0x1840a),(0x1840e,0x18412),(0x18436,0x1843a)]];assert [x['identity'] for x in identities]==['0x20004000','0x20010000','0x1a7e0','0x2000c950'];data_lo=0x20004000;data_end=data_lo+0x88;bss_end=0x2000c950;data_src=0x1a7e0;blob=raw[data_src-0x8000:data_src-0x8000+0x88];assert len(blob)==0x88;pointer_candidates=[];suppressed=0
for off in range(0,0x88,4):
 v=struct.unpack_from('<I',blob,off)[0];kind='Runtime address candidate' if 0x8000<=v<0x1ac00 else 'SRAM address candidate' if 0x20004000<=v<0x20010000 else 'ROM address candidate' if 0x40000<=v<0x41000 else 'MMIO address candidate' if 0x40000000<=v<0x60000000 else None
 if kind:pointer_candidates.append({'source_va':hex(data_src+off),'destination_va':hex(data_lo+off),'word_offset':off,'value':hex(v),'kind':kind,'typed_pointer_verified':False,'requires_relocation_review':True})
 else:suppressed+=1
coverage=[]
for name,lo,hi in [('CAN_slots',0x2000c034,0x2000c1b4),('Timer_state',0x2000bebc,0x2000bed0)]:
 assert data_end<=lo<hi<=bss_end and lo%4==hi%4==0;coverage.append({'name':name,'start':hex(lo),'end_exclusive':hex(hi),'bytes':hi-lo,'within_original_zero_loop':True,'original_initial_value':'all zero words','new_layout_or_lifetime_verified':False})
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R36-independent-entry-init-memory-static-evidence','passed':True,'source_sha256':before,'unchanged':True,'ranges':ranges,'calls':calls,'initializer_tail':{'site':'0x926a','width':4,'rd':'zero','target':'0x179ca','required_relocation':17},'first_clock_direct_or_indirect_callees':[],'reset_PC_identities':identities,'original_data':{'load_start':'0x1a7e0','destination_start':hex(data_lo),'destination_end_exclusive':hex(data_end),'bytes':0x88,'words':34,'source_sha256':hashlib.sha256(blob).hexdigest(),'pointer_range_candidates_only':pointer_candidates,'noncandidate_words_not_printed':suppressed,'typed_pointer_proof':False,'relocated_new_image_verified':False},'original_bss':{'start':hex(data_end),'end_exclusive':hex(bss_end),'bytes':bss_end-data_end,'word_stores':(bss_end-data_end)//4,'covered_new_original_identities':coverage},'clock_GP_dependencies':[{'offset':64,'identity':'0x20004040','use':'U8 indexed lookup, index from MMIO[0x40021004] bits7:4; maximum16 bytes','inside_original_initialized_data':True,'table_contents_not_printed':True},{'offset':112,'identity':'0x20004070','use':'word shared frequency write/read/final write','inside_original_initialized_data':True}],'original_data_and_bss_nonoverlap':True,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'native_bin':False,'final_image':False,'excluded_bodies_read':False},separators=(',',':')))
