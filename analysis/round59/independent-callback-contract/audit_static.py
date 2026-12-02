"""Offline, bounded R59 callback code/canonical/fresh-disassembly audit.

No target execution/emulation, compilation, network, hardware, data interpretation,
callee expansion, product mutation, or context-mode operation is performed.
"""
import hashlib,json,pathlib,re,subprocess
OWN=pathlib.Path(__file__).resolve().parent
ROOT=OWN.parents[3]
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
SKILL=pathlib.Path('C:/Users/locky/.agents/skills/reverse-engineer-anything/SKILL.md')
GUIDE=SKILL.parent/'references/native-and-artifacts.md'
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
RANGES=[(0x194ee,0x1950c),(0x19512,0x19544),(0x19544,0x196b0),(0x194b8,0x194ee),(0x18636,0x18682),(0x18682,0x186da),(0x186da,0x186ea),(0x186ea,0x18702),(0x18702,0x187ba),(0x187ba,0x187c2),(0x187c2,0x187e2),(0x187e2,0x187ec),(0x187ec,0x18804),(0x18de0,0x18df2)]
EXPECTED_BYTES=[30,50,364,54,76,88,16,24,184,8,32,10,24,18]
GUARDS={}
def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h,expected)
 GUARDS[str(p)]=h;return p
def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v
def decode_edge(pc,b):
 a=int.from_bytes(b[:2],'little')
 if a&3==3:
  w=int.from_bytes(b,'little');op=w&127
  if op==111:
   imm=sx(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21)
   return dict(kind='direct-jump',rd=(w>>7)&31,target=(pc+imm)&0xffffffff)
  if op==99:
   imm=sx(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13)
   return dict(kind='conditional-branch',target=(pc+imm)&0xffffffff,rs1=(w>>15)&31,rs2=(w>>20)&31,funct3=(w>>12)&7)
  if op==103:return dict(kind='indirect-jump',rd=(w>>7)&31,rs1=(w>>15)&31,offset=sx(w>>20,12))
 else:
  q=a&3;f=a>>13
  if q==1 and f in(1,5):
   imm=sx(((a>>12)&1)<<11|((a>>11)&1)<<4|((a>>9)&3)<<8|((a>>8)&1)<<10|((a>>7)&1)<<6|((a>>6)&1)<<7|((a>>3)&7)<<1|((a>>2)&1)<<5,12)
   return dict(kind='direct-jump',rd=1 if f==1 else 0,target=(pc+imm)&0xffffffff)
  if q==1 and f in(6,7):
   imm=sx(((a>>12)&1)<<8|((a>>10)&3)<<3|((a>>5)&3)<<6|((a>>3)&3)<<1|((a>>2)&1)<<5,9)
   return dict(kind='conditional-branch',target=(pc+imm)&0xffffffff,rs1=8+((a>>7)&7),zero_equal=f==6)
  if q==2 and f==4 and(a>>2)&31==0:return dict(kind='indirect-jump',rd=1 if(a>>12)&1 else 0,rs1=(a>>7)&31,offset=0)
 return None

def main():
 pin(__file__);pin(SKILL);pin(GUIDE);pin(R2)
 pin(BIN,'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc')
 canonical=json.loads(pin(CAN,'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8').read_text('utf-8'))
 manifest_path=pin(PRODUCT/'export-manifest.json','f34d813aca3ef6226fca87542d2b46dffae5534c829179e9da123872c7e3fa45')
 manifest=json.loads(manifest_path.read_text('utf-8'));assert manifest['round']==58 and len(manifest['files'])==325 and manifest['source_model_inputs']==228
 member_sha={x['file'].replace('\\','/'):x['sha256']for x in manifest['files']}
 assert [hi-lo for lo,hi in RANGES]==EXPECTED_BYTES and sum(EXPECTED_BYTES)==978
 commands=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',';'.join(f'pDj {hi-lo} @ {hex(lo)}'for lo,hi in RANGES),str(BIN)]
 r=subprocess.run(commands,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45,check=True)
 decoder=json.JSONDecoder();text=r.stdout.lstrip();fresh=[]
 while text:
  rows,n=decoder.raw_decode(text);fresh.append(rows);text=text[n:].lstrip()
 assert len(fresh)==14
 results=[];edges=[]
 for(lo,hi),rows in zip(RANGES,fresh):
  with BIN.open('rb')as f:f.seek(lo-0x8000);raw=f.read(hi-lo)
  pc=lo;selected=[q for q in canonical if lo<=q['addr']<hi];assert len(rows)==len(selected)
  for q,c in zip(rows,selected):
   assert q['addr']==pc and q['size']in(2,4);b=bytes.fromhex(q['bytes'])
   assert len(b)==q['size']and b==raw[pc-lo:pc-lo+q['size']]
   assert all(q[k]==c[k]for k in('addr','size','bytes','opcode')),(hex(pc),q,c)
   edge=decode_edge(pc,b)
   if edge:
    if 'target'in edge:assert q.get('jump')==edge['target'],(q,edge)
    edges.append(dict(function_start=lo,pc=pc,instruction=q['opcode'],size=q['size'],**edge))
   pc+=q['size']
  assert pc==hi
  results.append(dict(start=lo,end_exclusive=hi,bytes=hi-lo,instructions=len(rows),code_sha256=hashlib.sha256(raw).hexdigest(),canonical_complete=True,fresh_raw_canonical_equal=True,rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows]))
 assert sum(q['instructions']for q in results)==366
 starts={lo for lo,_ in RANGES};shared={0x8518,0x18e78,0x18eb4,0x18bec,0x18c0a,0x18c18,0x18c46}
 calls=[e for e in edges if e['kind']=='direct-jump'and e['rd']==1]
 external_tails=[]
 for e in edges:
  if 'target'not in e:continue
  lo=e['function_start'];hi=next(h for l,h in RANGES if l==lo)
  if e['kind']=='conditional-branch':assert lo<=e['target']<hi
  elif e['kind']=='direct-jump'and not(lo<=e['target']<hi):
   assert e['target']in starts|shared,(e,hex(e['target']))
   if e['rd']==0:external_tails.append(e)
 assert len(calls)==20 and len(external_tails)==1 and external_tails[0]['target']==0x18eb4
 definitions=[]
 specs=[('target_can_transmit.c','tsl9_tx_memset_8518',0x8518,168),('target_board_init.c','tsl9_board_rcc_apb2_enable_18e78',0x18e78,30),('target_board_init.c','tsl9_board_rcc_apb2_reset_18eb4',0x18eb4,30),('target_config_storage.c','tsl9_storage_unlock_18bec',0x18bec,30),('target_config_storage.c','tsl9_storage_lock_18c0a',0x18c0a,14),('target_config_storage.c','tsl9_storage_erase_18c18',0x18c18,46),('target_config_storage.c','tsl9_storage_program_18c46',0x18c46,100)]
 for filename,name,va,length in specs:
  rel='experiments/tsl9-contract-model/src/'+filename;p=pin(PRODUCT/rel,member_sha[rel]);source=p.read_text('utf-8')
  m=re.search(r'\bvoid\s+'+re.escape(name)+r'\(void\)\s*\{',source);assert m,name
  end=source.index('\n}',m.end())+2;segment=source[m.start():end]
  assert f'0x{va:x}'in segment
  definitions.append(dict(name=name,original_start=va,original_bytes=length,file=str(p),start_line=source.count('\n',0,m.start())+1,end_line=source.count('\n',0,end)+1,source_definition_sha256=hashlib.sha256(segment.encode()).hexdigest(),defined_in_product=True,new_original_callee_body_read=False,asm=[dict(line=source.count('\n',0,m.start())+1+i,text=line.strip())for i,line in enumerate(segment.splitlines())if '# original'in line]))
 assert all(sha(p)==h for p,h in GUARDS.items())
 result=dict(schema='R59-independent-bounded-callback-static-evidence',passed=True,product_identity=dict(round=58,files=325,model_inputs=228,manifest_sha256=GUARDS[str(manifest_path)]),source_sha256=GUARDS,r2_command=commands,r2_stderr=r.stderr.strip(),functions=results,total_code_bytes=978,total_instructions=366,control_edges=edges,direct_JAL_calls=20,external_tail_edges=external_tails,shared_product_definitions=definitions,communication_correction=dict(initial_manual_byte_sum=1078,correct_sum=978,source_lengths_or_producer_never_changed=True),canonical_modified=False,new_original_data_or_other_callee_body_interpreted=False,protected18CAA_or_identity_or_version_contents_read=False,target_compiled=False,target_executed=False,emulated=False,network=False,hardware=False,callability_or_ROM_identity_proved=False)
 out=OWN/'static-evidence.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),functions=14,code_bytes=978,instructions=366,direct_JAL=20,external_tail=1,shared_definitions=7)))

if __name__=='__main__':main()
