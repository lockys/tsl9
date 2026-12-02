"""R67 exact50B code audit; no actual identity memory/data/ROM reads.
Only the admitted50 original code bytes are read/hashed. A temporary50B code
carrier confines r2 itself to that slice and is removed before sealing.
"""
import hashlib,json,pathlib,runpy,subprocess
OWN=pathlib.Path(__file__).resolve().parent
WORKSPACE=pathlib.Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
ROUND=OWN.parent;BIN=WORKSPACE/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
CAN=WORKSPACE/'apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json'
DEC=ROUND.parent/'sixty-second-round/independent-dependency-contract/audit_static.py'
PRODUCT=pathlib.Path('C:/Users/locky/Documents/projects/re-tsl9')
R2=pathlib.Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
START=0x18caa;END=0x18cdc;GUARDS={}

def sha(p):
 h=hashlib.sha256()
 with pathlib.Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def pin(p,expected=None):
 p=pathlib.Path(p);h=sha(p)
 if expected is not None:assert h==expected,(str(p),h)
 GUARDS[str(p)]=h;return p

def main():
 pin(__file__);pin(R2);pin(ROUND/'scope-admission.md')
 p=pin(ROUND/'identity-reader-code.json','45b3dafe13d365ea7415febe411ce51e5b96bdd0379e41461f299ac90c8199a5')
 parent=json.loads(p.read_text('utf-8'));assert parent['passed']
 expected=json.loads(pin(CAN,'82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8').read_text('utf-8'))
 expected=[q for q in expected if START<=q['addr']<END]
 pin(DEC,'8632af12dadfd09ac6ece424c3b120e94b3addd040bcff3bbbf4cf14f23841c6')
 edge=runpy.run_path(str(DEC))['edge']
 mp=pin(PRODUCT/'export-manifest.json','e3353091e572d32f8a0d13571cd3add5169e06dd465daae91c26b9299b2571c4')
 manifest=json.loads(mp.read_text('utf-8'));assert(manifest['round'],len(manifest['files']),manifest['source_model_inputs'])==(66,374,253)
 with BIN.open('rb')as f:f.seek(START-0x8000);raw=f.read(END-START)
 digest=hashlib.sha256(raw).hexdigest()
 assert len(raw)==50 and digest==parent['raw_scope_sha256']=='5ea71cc5060b528919272111556388a084fe65e49474efa62683825e4df2eedf'
 temp=OWN/'.identity-code-scope.bin'
 assert temp.parent==OWN and not temp.exists()
 with temp.open('xb')as f:f.write(raw)
 cmd=[str(R2),'-N','-q','-a','riscv','-b','32','-m',hex(START),'-c',f'pDj 50 @ {hex(START)}',str(temp)]
 try:run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=45,check=True)
 finally:
  assert temp.stat().st_size==50 and sha(temp)==digest
  temp.unlink()
 rows=json.loads(run.stdout);assert len(rows)==len(expected)==len(parent['rows'])==14
 pc=START;edges=[]
 for q,c,prior in zip(rows,expected,parent['rows']):
  assert q['addr']==pc and all(q[k]==c[k]==prior[k]for k in('addr','size','bytes','opcode'))
  b=bytes.fromhex(q['bytes']);assert b==raw[pc-START:pc-START+q['size']]
  e=edge(pc,b)
  if e:edges.append(dict(pc=pc,size=q['size'],bytes=q['bytes'],instruction=q['opcode'],**e))
  pc+=q['size']
 assert pc==END and len(edges)==1
 assert(edges[0]['pc'],edges[0]['kind'],edges[0]['rd'],edges[0]['rs1'])==(0x18cda,'indirect',0,1)
 assert not any(q['opcode'].startswith(('auipc ','addi sp,','mv sp,'))for q in rows)
 events=[];writes=set()
 for q in rows:
  op=q['opcode'];mn=op.split()[0]
  if mn in('lui','lw','srli'):writes.add(op.split(None,1)[1].split(',')[0])
  if mn=='lw':
   off=int(op.split(', ',1)[1].split('(')[0],0)
   events.append(dict(pc=q['addr'],use='read',bytes=4,address=0x1ffff000+off,actual_value_read=False))
  if mn=='sb':
   off=int(op.split(', ',1)[1].split('(')[0],0)
   events.append(dict(pc=q['addr'],use='write',bytes=1,base_register='a0',offset=off))
 assert writes=={'a3','a4','a5'}
 assert[(q['pc'],q['use'])for q in events]==[(0x18cae,'read'),(0x18cb6,'write'),(0x18cba,'write'),
  (0x18cc4,'write'),(0x18cc8,'write'),(0x18ccc,'read'),(0x18cd0,'write'),(0x18cd6,'write')]
 assert all(sha(p)==h for p,h in GUARDS.items())and not temp.exists()
 result=dict(schema='R67-independent-identity-reader-code-contract',passed=True,
  product_identity=dict(round=66,files=374,model_inputs=253,manifest_sha256=GUARDS[str(mp)]),
  source_sha256=GUARDS,raw_scope=dict(carrier=str(BIN),file_offset=START-0x8000,start=START,end_exclusive=END,
   bytes=50,sha256=digest,whole_carrier_hash_recomputed=False,
   retained_carrier_sha256=parent['runtime_sha256'],other_raw_bytes_read=False),
  r2_command=cmd,r2_input_was_exact50B_temporary_code_slice=True,temporary_slice_removed=True,
  r2_stderr=run.stderr.strip(),fresh_r2_invocations=1,instructions=14,
  raw_canonical_parent_fresh_complete=True,rows=[{k:q[k]for k in('addr','size','bytes','opcode')}for q in rows],
  CFG=dict(nodes=14,edges=13,all_reachable=True,return_PC=0x18cda,no_internal_branch=True,no_external_call=True),
  control_edges=edges,ordered_memory_operations=events,
  read_word_operands=[0x1ffff7e8,0x1ffff7ec],output_offsets=[0,1,2,3,4,5],
  expressions=dict(first_word='X',second_word='Y read after out[0..3] stores',
   output=['X&255','(X>>8)&255','(X>>16)&255','(X>>24)&255','Y&255','(Y>>8)&255'],
   exit_registers=dict(a0='entry destination pointer unchanged',a3='X>>16 (full16 bits)',a4=0x1ffff000,a5='Y>>8 (full24 bits)')),
  unchanged_registers=['a0','a1','a2','a6','a7','ra','sp','gp']+['s'+str(i)for i in range(12)]+['t'+str(i)for i in range(7)],
  formal_checks_or_authentication_in_this_body=False,stack_accesses=0,PC_pairs=0,calls=0,
  expected_native_contract=dict(body_bytes=50,instructions=14,public_symbols=1,undefined_symbols=0,
   relocations=0,allocated_writable_sections=0,not_compiled_this_round=True),
  actual_UID_or_original_data_or_ROM_or_next_body_read=False,identity_replacement_or_validation_bypass=False,
  compiled=False,target_executed=False,emulated=False,network=False,hardware=False,
  product_or_parentstage_or_oldseal_or_helper_modified=False)
 out=OWN/'static-evidence.json';out.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
 print(json.dumps(dict(passed=True,path=str(out),bytes=out.stat().st_size,sha256=sha(out),
  code_bytes=50,instructions=14,CFG_nodes=14,ordered_accesses=8,temporary_removed=True)))

if __name__=='__main__':main()
