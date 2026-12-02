"""Bounded read-only RTC candidate IRQ and helper evidence; no target execution."""
import hashlib,json,pathlib,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware'
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';SDK=FH/'hardware/wch-ch32v20x.h';META=FH/'hardware/official-source-manifest.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
inputs=[BIN,CAN,SDK,META,R2,PRODUCT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs}
assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc';assert sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';assert sha(SDK)=='f7afdff0cca29cea10ea104915a5a21675e49c980f07af789daf37ea80fd142b'
raw=BIN.read_bytes();can=json.loads(CAN.read_text('utf-8'));specs=[('rtc_candidate_irq',0x19928,0x19944),('pending_word_store',0x18bda,0x18be4),('clear_tail_thunk',0x18fea,0x18fee),('wait_halfword_bit5',0x18fc6,0x18fd6),('clear_halfword_mask',0x18fd6,0x18fea)];ranges=[];edges=[]
for name,lo,hi in specs:
 expected=[q for q in can if lo<=q['addr']<hi];fresh=json.loads(subprocess.run([str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj {len(expected)} @ {lo}',str(BIN)],check=True,capture_output=True,text=True,timeout=30).stdout);assert len(fresh)==len(expected);cursor=lo;records=[]
 for a,b in zip(expected,fresh):
  assert a['addr']==b['addr']==cursor
  for key in ['size','bytes','opcode']:assert a[key]==b[key]
  assert raw[cursor-0x8000:cursor-0x8000+a['size']].hex()==a['bytes']
  if a.get('jump') is not None:
   target=a['jump'];inside=lo<=target<hi
   if not inside:assert target in (0x18bda,0x18fea,0x18fc6,0x18fd6);edges.append({'site':hex(cursor),'target':hex(target),'kind':a.get('type'),'known_scoped_target':True})
  records.append({'va':hex(cursor),'size':a['size'],'bytes':a['bytes'],'opcode':a['opcode']});cursor+=a['size']
 assert cursor==hi;b=raw[lo-0x8000:hi-0x8000];ranges.append({'name':name,'start':hex(lo),'end_exclusive':hex(hi),'complete_function_or_tail_thunk':True,'instructions':len(records),'bytes':len(b),'raw_hex':b.hex(),'sha256':hashlib.sha256(b).hexdigest(),'records':records})
assert [(e['site'],e['target']) for e in edges]==[('0x19932','0x18bda'),('0x19938','0x18fea'),('0x1993c','0x18fc6'),('0x18fea','0x18fd6')]
header=SDK.read_bytes().decode('latin-1').splitlines();excerpts=[]
for lo,hi in [(53,70),(103,109),(360,369),(478,501),(816,843),(3128,3138),(4128,4139)]:excerpts.append({'start_line':lo,'end_line':hi,'lines':header[lo-1:hi]})
metadata=next(x for x in json.loads(META.read_text('utf-8')) if x['filename']=='wch-ch32v20x.h');assert metadata['sha256']==sha(SDK)
slot=57;word=int.from_bytes(raw[0x38+slot*4:0x3c+slot*4],'little');assert word==0x19928
assert before=={str(p):sha(p) for p in inputs};product=json.loads(PRODUCT.read_text('utf-8'))
print(json.dumps({'schema':'R34-independent-RTC-static-evidence','passed':True,'source_sha256':before,'unchanged':True,'ranges':ranges,'instruction_count':sum(r['instructions'] for r in ranges),'bytes':sum(r['bytes'] for r in ranges),'call_and_tail_edges':edges,'unknown_callee_found':False,'extra_scoped_tail_dependency':'0x18fd6','observed_vector':{'word':slot,'slot_va':hex(0x8038+slot*4),'target':hex(word)},'cached_SDK_source':metadata,'cached_SDK_excerpts':excerpts,'product_baseline':{'round':product['round'],'files':len(product['files']),'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'emulated':False,'hardware':False,'model_equivalence_proved':False,'physical_MCU_ROM_identity_verified':False},separators=(',',':')))
