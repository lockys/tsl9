"""R52 bounded branch-table/alias raw proof; no neighboring or opaque data reads."""
import hashlib,json,pathlib,struct,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3];FH=ROOT/'apk-analysis/tsl9-function-hardware';ROUND=OWN.parent;BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin';CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json';R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe');CAND=ROUND/'candidate-evidence.json';PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9/export-manifest.json')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()
def span(lo,n):
 with BIN.open('rb') as f:f.seek(lo-0x8000);b=f.read(n)
 assert len(b)==n;return b
inputs=[BIN,CAN,R2,CAND,PRODUCT,pathlib.Path(__file__).resolve()];before={str(p):sha(p) for p in inputs};assert sha(BIN)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc' and sha(CAN)=='82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8';canonical=json.loads(CAN.read_text('utf-8'));candidate=json.loads(CAND.read_text('utf-8'));ranges=[];byva={};pairs=[];edges=[]
for lo,hi,role in [(0x8294,0x829e,'peer mode metadata'),(0x14af8,0x1524e,'peer root raw/binding metadata'),(0xc544,0xc612,'existing TX alias byte metadata')]:
 b=span(lo,hi-lo);cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {hi-lo} @ {lo}',str(BIN)];fresh=json.loads(subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=30).stdout);can=[r for r in canonical if lo<=r['addr']<hi];assert len(fresh)==len(can);cursor=lo
 for a,c in zip(fresh,can):
  assert a['addr']==cursor and b[cursor-lo:cursor-lo+a['size']].hex()==a['bytes'];cursor+=a['size']
  for k in ('addr','size','bytes','opcode'):assert a[k]==c[k]
  byva[a['addr']]=a
 assert cursor==hi
 if lo!=0xc544:
  p=next(x for x in candidate['functions'] if x['start']==lo);assert len(p['ops'])==len(fresh)
  for a,c in zip(fresh,p['ops']):
   for k in ('addr','size','bytes','opcode','jump','fail'):assert a.get(k)==c.get(k)
  for i,a in enumerate(fresh):
   if a['opcode'].startswith('auipc '):
    l=fresh[i+1];h=int.from_bytes(bytes.fromhex(a['bytes']),'little');w=int.from_bytes(bytes.fromhex(l['bytes']),'little');assert h&127==0x17 and w&127 in (3,0x13) and (h>>7)&31==(w>>15)&31;imm=w>>20;imm-=4096 if imm&2048 else 0;identity=(a['addr']+(h&0xfffff000)+imm)&0xffffffff;pairs.append({'function':hex(lo),'hi':hex(a['addr']),'lo':hex(l['addr']),'kind':'I','identity':hex(identity),'hi_register':(h>>7)&31,'low_opcode':l['opcode']})
   if a['type']=='call' or a['type']=='jmp' and a.get('jump') is not None and not lo<=a['jump']<hi:
    word=int.from_bytes(bytes.fromhex(a['bytes']),'little');assert a['size']==4 and word&127==0x6f and (word>>7)&31 in (0,1);edges.append({'site':hex(a['addr']),'target':hex(a['jump']),'rd':(word>>7)&31,'width':4})
 ranges.append({'start':hex(lo),'end_exclusive':hex(hi),'bytes':hi-lo,'instructions':len(fresh),'role':role,'fresh_command':cmd,'fresh_raw_canonical_match':True,'code_sha256':hashlib.sha256(b).hexdigest()})
assert ranges[0]['instructions']==3 and ranges[1]['instructions']==654 and len(edges)==79 and len({e['target'] for e in edges})==69 and len(pairs)==6
tables=[];boundaries={a for a in byva if 0x14af8<=a<0x1524e}
for base,n in [(0x1a33c,7),(0x1a358,8)]:
 b=span(base,n*4);offsets=list(struct.unpack('<'+'i'*n,b));entries=[];parent=next(x for x in candidate['tables'] if x['base']==base);assert parent['raw_hex']==b.hex() and parent['bytes']==len(b)
 for ordinal,delta in enumerate(offsets):
  target=(base+delta)&0xffffffff;assert target in boundaries;expected=parent['entries'][ordinal];assert expected=={'ordinal':ordinal,'offset':delta,'target':target};entries.append({'ordinal':ordinal,'raw_word_hex':b[ordinal*4:ordinal*4+4].hex(),'signed32_offset':delta,'unsigned32_word':delta&0xffffffff,'base':hex(base),'target':hex(target),'root_case_offset':target-0x14af8,'instruction_boundary':True})
 refs=[p for p in pairs if int(p['identity'],16)==base];assert len(refs)==1
 tables.append({'base':hex(base),'end_exclusive':hex(base+n*4),'bytes':len(b),'words':n,'raw_hex':b.hex(),'sha256':hashlib.sha256(b).hexdigest(),'entries':entries,'HI_LO_reference':refs[0],'relative_origin':'tablebase,notindividualentryaddress','native_required_expression':'caseLabel-tableBase; actual relocation schema remains to be inspected'})
assert [x['target'] for x in tables[1]['entries'][4:7]]==['0x1515c']*3;assert len([p for p in pairs if p['identity']=='0x1051c'])==3 and [p['identity'] for p in pairs if p['function']=='0x8294']==['0x2000bfb1'];assert byva[0x14b18]['opcode']=='add a5, a5, a4' and byva[0x14b1a]['opcode']=='jr a5'
product=json.loads(PRODUCT.read_text('utf-8'));assert product['round']==51 and len(product['files'])==290 and sha(PRODUCT)=='89cb782202a78cb13aee7a226ff0ddc9f4cf5aba0b9da6ce5fc0e61e87f79a50';assert before=={str(p):sha(p) for p in inputs}
print(json.dumps({'schema':'R52-independent-dispatch-table-static','passed':True,'source_sha256':before,'unchanged':True,'code_ranges':ranges,'tables':tables,'PC_pairs':pairs,'direct_edge_metadata':edges,'duplicate_targets_preserved':{'table':'1A358','ordinals':[4,5,6],'target':'1515C'},'alias_contract':{'new':'tsl9_internal_tx_apply_c544','existing':'tsl9_tx_apply_c544','start':'C544','end_exclusive':'C612','bytes':206,'required':'strongGLOBAL/FUNC/HIDDEN;same section/value/size/body;no duplicatebody','native_status':'pendingfreeze'},'scope':{'root_CFG_semantics_owned_by_peer':True,'table_bytes_read':60,'only_new_data_ranges':['1A33C..1A358','1A358..1A378'],'opaque1A334_contents_or_hash':False,'neighbor_bytes_read':False,'initialized_data_or_callback_lookup_contents_read':False,'1051C_callback_body_decoded':False,'external_callee_bodies_decoded':False,'new_allocation':False},'unknowns':['actualtableplacementandfinalrelocationrange','67newdirectcalleeimplementationsandcallback1051CABI/retention','GP/RAM/stack/IRQ/ROM/image/OTA/physicalbehavior'],'product_baseline':{'round':51,'files':290,'sha256':sha(PRODUCT)},'network':False,'original_executed':False,'target_executed':False,'emulated':False,'hardware':False},separators=(',',':')))
