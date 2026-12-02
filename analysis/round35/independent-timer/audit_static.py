"""Bounded offline Timer3 candidate IRQ / clock / stop static evidence."""
import hashlib,json,pathlib,re,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';SDK=FH/'hardware/wch-ch32v20x.h';ROM=FH/'ninth-round/rom/official-header.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[BIN,CAN,SDK,ROM,R2,PRODUCT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';assert sha(SDK)=='f7afdff0cca29cea10ea104915a5a21675e49c980f07af789daf37ea80fd142b'
raw=BIN.read_bytes();can=json.loads(CAN.read_text('utf-8'));ranges=[];allrows=[]
for name,lo,hi in [('timer_candidate_irq',0x977c,0x9936),('clock',0x81b0,0x81ca),('timer_stop',0x93cc,0x93ee)]:
 rows=[q for q in can if lo<=q['addr']<hi];fresh=json.loads(subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {len(rows)} @ {lo}',str(BIN)],check=True,capture_output=True,text=True,timeout=30).stdout);assert len(rows)==len(fresh);cursor=lo;records=[]
 for a,b in zip(rows,fresh):
  assert a['addr']==b['addr']==cursor
  for key in ['size','bytes','opcode']:assert a[key]==b[key]
  assert raw[cursor-0x8000:cursor-0x8000+a['size']].hex()==a['bytes']
  if a.get('jump') is not None and a.get('type') in ('jmp','cjmp'):assert lo<=a['jump']<hi
  records.append({'va':hex(cursor),'size':a['size'],'bytes':a['bytes'],'opcode':a['opcode']});cursor+=a['size']
 assert cursor==hi;allrows+=rows;b=raw[lo-0x8000:hi-0x8000];ranges.append({'name':name,'start':hex(lo),'end_exclusive':hex(hi),'bytes':len(b),'instructions':len(rows),'raw_hex':b.hex(),'sha256':hashlib.sha256(b).hexdigest(),'records':records})
timer=[r for r in allrows if 0x977c<=r['addr']<0x9936];base=0x2000bebc;pairs=[]
for i,row in enumerate(timer):
 if not row['opcode'].startswith('auipc '):continue
 m=re.fullmatch(r'auipc (\w+), 0x([0-9a-f]+)',row['opcode']);lo=timer[i+1];op=lo['opcode'].split()[0]
 if op=='addi':
  lm=re.fullmatch(r'addi (\w+), (\w+), (-?\d+)',lo['opcode']);data,reg,imm=lm[1],lm[2],int(lm[3]);kind='I'
 else:
  lm=re.fullmatch(r'(\w+) (\w+), (-?\d+)\((\w+)\)',lo['opcode']);data,reg,imm=lm[2],lm[4],int(lm[3]);kind='S' if op in ('sb','sh','sw') else 'I'
 assert reg==m[1] and lo['addr']==row['addr']+4
 address=(row['addr']+(int(m[2],16)<<12)+imm)&0xffffffff;offset=address-base;assert offset in (0,4,5,6,8,12,16)
 pairs.append({'hi_va':hex(row['addr']),'lo_va':hex(lo['addr']),'kind':kind,'hi':row['opcode'],'lo':lo['opcode'],'hi_rd':m[1],'lo_data_register':data,'lo_base_register':reg,'computed_identity':hex(address),'state_offset':offset,'new_linker_symbol':'__tsl9_timer_state','HI_type':23,'LO_type':25 if kind=='S' else 24,'symbol_addend':offset})
assert len(pairs)==18
calls=[{'site':hex(r['addr']),'bytes':r['size'],'target':hex(r['jump']),'opcode':r['opcode'],'required_relocation_type':45 if r['size']==2 else 17} for r in timer if r.get('type')=='call'];assert len(calls)==6 and [r['bytes'] for r in calls]==[4,4,4,4,2,2] and {r['target'] for r in calls}=={'0x81b0','0x93cc'}
indirect=[{'site':hex(r['addr']),'opcode':r['opcode'],'function':next(x['name'] for x in ranges if int(x['start'],16)<=r['addr']<int(x['end_exclusive'],16))} for r in allrows if r.get('type')=='ucall'];assert [x['site'] for x in indirect]==['0x98d6','0x992a','0x81ba']
rom=json.loads(ROM.read_text('utf-8'));aliases=[x for x in rom['aliases'] if x['offset'] in (104,124)];header=SDK.read_bytes().decode('latin-1').splitlines();excerpts=[]
for lo,hi in [(89,97),(570,614),(819,828)]:excerpts.append({'start_line':lo,'end_line':hi,'lines':header[lo-1:hi]})
assert int.from_bytes(raw[0x38+45*4:0x3c+45*4],'little')==0x977c
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R35-independent-Timer-static-evidence','passed':True,'source_sha256':before,'unchanged':True,'ranges':ranges,'instruction_count':sum(r['instructions'] for r in ranges),'bytes':sum(r['bytes'] for r in ranges),'PC_pairs':pairs,'direct_timer_calls':calls,'indirect_calls':indirect,'native_direct_closure':['0x81b0','0x93cc'],'unknown_native_callee':False,'external_contracts':['ROM table+104 at98D6','ROM table+124 at81BA','nullable RAM callback at992A'],'candidate_ROM_source':rom['source'],'candidate_ROM_aliases':aliases,'cached_SDK_excerpts':excerpts,'observed_vector':{'word':45,'target':'0x977c'},'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'model_proof':False,'physical_ROM_identity_verified':False},separators=(',',':')))
