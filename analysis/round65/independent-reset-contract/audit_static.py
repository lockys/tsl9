"""R65 one bounded reset148B raw/canonical/fresh audit; no target runs.
MRET is a control exit, not fallthrough. Calls are opaque returning edges.
"""
import hashlib,json,pathlib,runpy,subprocess
OWN=pathlib.Path(__file__).resolve().parent;ROOT=OWN.parents[3]
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
BIN=ROOT/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=ROOT/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
DEC=OWN.parents[1]/'sixty-second-round/independent-dependency-contract/audit_static.py'
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
START=0x183fe;END=0x18492;GUARDS={}

def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def pin(p,expected=None):
 p=pathlib.Path(p);v=sha(p)
 if expected is not None:assert v==expected,(str(p),v)
 GUARDS[str(p)]=v;return p

def main():
 pin(__file__);pin(R2);pin(DEC,'8632af12dadfd09ac6ece424c3b120e94b3addd040bcff3bbbf4cf14f23841c6')
 pin(BIN,'32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc')
 original=json.loads(pin(CAN,'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8').read_text('utf-8'))
 expected=[q for q in original if START<=q['addr']<END]
 manifest=pin(PRODUCT/'export-manifest.json','7854044b990b2b20e093d787159a1235bc794309f2ec1e1279f96b70efabfb9e')
 product=json.loads(manifest.read_text('utf-8'));assert(product['round'],len(product['files']),product['source_model_inputs'])==(64,361,246)
 pm={x['file']:x for x in product['files']};sources={}
 for name in('src/target_reset.c','src/target_reset.h','src/target_vectors.c','src/target_vectors.h','src/runtime_memory_layout.c','src/runtime_memory_layout.h'):
  rel='experiments/tsl9-contract-model/'+name;p=pin(PRODUCT/rel);assert GUARDS[str(p)]==pm[rel]['sha256']
  sources[name]=dict(path=str(p),sha256=GUARDS[str(p)],bytes=p.stat().st_size,
   relevant_lines=[dict(line=i+1,text=s)for i,s in enumerate(p.read_text('utf-8').splitlines())if any(t in s for t in('1848c','18490','mret','5: j 5b','n!=148u','118u','122u','134u','138','li gp','li sp'))])
 vector=(PRODUCT/'experiments/tsl9-contract-model/src/target_vectors.c').read_text('utf-8')
 assert 'void default_1848c(void)'in vector and'void default_18490(void)'in vector
 assert 'default_1848c, /* word 2'in vector and'default_18490, /* word 3'in vector
 edge=runpy.run_path(str(DEC))['edge']
 cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pDj {END-START} @ {hex(START)}',str(BIN)]
 run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45,check=True)
 rows=json.loads(run.stdout)
 with BIN.open('rb')as f:f.seek(START-0x8000);raw=f.read(END-START)
 assert len(rows)==len(expected)==40 and len(raw)==148
 pc=START;edges=[];pairs=[];CSR=[]
 for i,(q,c)in enumerate(zip(rows,expected)):
  assert q['addr']==pc and all(q[k]==c[k]for k in('addr','size','bytes','opcode'))
  b=bytes.fromhex(q['bytes']);assert b==raw[pc-START:pc-START+q['size']]
  if b==bytes.fromhex('73002030'):e=dict(kind='MRET',requires_external_trap_state=True)
  else:e=edge(pc,b)
  if e:
   if'target'in e:assert e['target']==q.get('jump')
   edges.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],instruction=q['opcode'],**e))
  w=int.from_bytes(b,'little')
  if len(b)==4 and w&127==23:
   n=rows[i+1];v=int.from_bytes(bytes.fromhex(n['bytes']),'little');assert n['size']==4 and v&127==19 and(v>>15)&31==(w>>7)&31
   im=v>>20;im=im-4096 if im&2048 else im
   pairs.append(dict(hi_pc=pc,lo_pc=n['addr'],hi_register=(w>>7)&31,lo_register=(v>>7)&31,
    target=(pc+(w&0xfffff000)+im)&0xffffffff,hi_opcode=q['opcode'],lo_opcode=n['opcode'],
    relocation_contract=dict(HI=23,LO=24,own_HI_anchor_required=True),target_contents_read=False))
  if len(b)==4 and w&127==115 and(w>>12)&7:
   CSR.append(dict(pc=pc,CSR=w>>20,funct3=(w>>12)&7,rs1=(w>>15)&31,rd=(w>>7)&31,opcode=q['opcode']))
  pc+=q['size']
 assert pc==END
 by={q['addr']:q for q in rows};emap={q['pc']:q for q in edges};succ={}
 for q in rows:
  pc=q['addr'];n=pc+q['size'];e=emap.get(pc)
  if e and e['kind']=='MRET':s=[]
  elif e and e['kind']=='conditional':s=[e['target'],n]
  elif e and e['kind']=='direct':
   if e['rd']==1:s=[n]
   else:s=[e['target']]if e['target']in by else[]
  else:s=[n]
  assert all(p in by for p in s);succ[pc]=s
 def reachable(entry):
  seen=set();todo=[entry]
  while todo:
   p=todo.pop()
   if p in seen:continue
   seen.add(p);todo.extend(succ[p])
  return sorted(seen)
 components=[dict(entry=e,nodes=reachable(e))for e in(START,0x18488,0x1848c,0x18490)]
 assert[len(c['nodes'])for c in components]==[37,1,1,1]
 assert max(components[0]['nodes'])==0x18484
 assert set.union(*(set(c['nodes'])for c in components))==set(by)
 assert sum(len(c['nodes'])for c in components)==40
 ownership=[dict(start=START,end_exclusive=0x18488,bytes=138,instructions=37,owner='reset entry; terminal ROM JALx0'),
  dict(start=0x18488,end_exclusive=0x1848c,bytes=4,instructions=1,owner='separate internal MRET primitive'),
  dict(start=0x1848c,end_exclusive=0x18490,bytes=4,instructions=1,owner='existing vector default_1848c'),
  dict(start=0x18490,end_exclusive=END,bytes=2,instructions=1,owner='existing vector default_18490')]
 assert sum(x['bytes']for x in ownership)==148 and all(ownership[i]['end_exclusive']==ownership[i+1]['start']for i in range(3))
 assert[(p['hi_pc'],p['lo_pc'],p['target'])for p in pairs]==[
  (0x183fe,0x18402,0x20004000),(0x18406,0x1840a,0x20010000),(0x1840e,0x18412,0x1a7e0),
  (0x18436,0x1843a,0x2000c950),(0x18464,0x18468,0x8038),(0x18478,0x1847c,0x8fe6)]
 assert all(sha(p)==h for p,h in GUARDS.items())
 out=dict(schema='R65-independent-original-reset-fidelity',passed=True,
  product_identity=dict(round=64,files=361,model_inputs=246,manifest_sha256=GUARDS[str(manifest)]),
  source_sha256=GUARDS,current_product_sources=sources,admitted_code=[START,END],code_bytes=148,instructions=40,
  code_sha256=hashlib.sha256(raw).hexdigest(),r2_command=cmd,r2_stderr=run.stderr.strip(),fresh_r2_invocations=1,
  raw_canonical_fresh_complete=True,rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows],
  control_edges=edges,PC_pairs=pairs,CSR_order=CSR,
  CFG=dict(components=components,all_local_targets_instruction_boundaries=True,
   entry_reachable_nodes=37,disconnected_MRET_entries=[0x18488,0x1848c],disconnected_selfloop=0x18490,
   entry_to_post_ROM_fallthrough=False,clock_call_assumed_return=True,MRET_destination_unknown=True),
  ownership_plan=ownership,composite_148B_no_original_VA_duplication=True,
  source_level_existing_defaults_verified=True,fresh_native_compile_or_ELF_revalidation=False,
  initialized_data_or_ROM_or_other_original_body_read=False,target_compiled=False,target_executed=False,
  emulated=False,network=False,hardware=False,product_or_stage_or_oldseal_modified=False)
 path=OWN/'static-evidence.json';path.write_text(json.dumps(out,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(path),bytes=path.stat().st_size,sha256=sha(path),
  instructions=40,entry_instructions=37,PC_pairs=len(pairs),CSRsites=len(CSR),ownership=ownership)))

if __name__=='__main__':main()
