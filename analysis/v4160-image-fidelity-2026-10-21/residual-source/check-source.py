"""Original-file fidelity proposal; host byte/set analysis only, no target execution."""
import argparse,copy,hashlib,json,runpy,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
STAGE=W/'exports/v4160-retained-data-stage.json'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER=W/'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/integration-review/check-integration.py'
R2='C:/Users/locky/Tools/radare2/bin/r2.exe';START=0x8000;END=0x1ac00
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(j):return (json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
def load(p):return json.loads(p.read_bytes())
def need(v,m):
 if not v:raise AssertionError(m)
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def intervals(s):
 rr=[]
 for v in sorted(s):
  if rr and rr[-1][1]==v:rr[-1][1]=v+1
  else:rr.append([v,v+1])
 return rr
def span(b,x,y):return dict(originalVA=x,end_exclusive=y,bytes=y-x,file_offset=x-START,raw_hex=b[x-START:y-START].hex(),sha256=sha(b[x-START:y-START]))
def r2rows(b,x,z):
 o=subprocess.run([R2,'-n','-q','-a','riscv','-b32','-m0x8000','-c',f'pDj {z} @ {x:#x}','-c','q',str(FW)],capture_output=True,text=True,check=True,timeout=40);j=json.loads(o.stdout);p=x;rr=[]
 for r in j:
  n=4 if b[p-START]&3==3 else 2
  need(r['addr']==p and r['size']==n and bytes.fromhex(r['bytes'])==b[p-START:p-START+n] and r['opcode']not in('invalid','illegal'),'Exact focused static decode boundary')
  rr.append({k:r[k]for k in('addr','size','bytes','opcode','jump','fail')if k in r});p+=n
 need(p==x+z,'Complete focused decode span');return rr
def proposal_gate(p,b,old,expected,names):
 need(p['kind']=='opaque-original-image-source-fidelity' and p['relocations']==[] and p['expected_undefined_symbols']=={} and p['canonical_definitions']==[],'No semantic relocs/UND/canonical closure')
 seen=set();newnames=set()
 for r in p['sections']:
  x=r['originalVA'];z=r['bytes'];raw=bytes.fromhex(r['raw_hex']);cur=set(range(x,x+z))
  need(z>0 and cur<=set(range(START,END)),'No source-exterior storage')
  need(not(cur&old)and not(cur&seen),'No old/new physical overlap');seen|=cur
  need(raw==b[x-START:x-START+z] and len(raw)==z and r['sha256']==sha(raw),'Exact original bytes/hash/size')
  need(r['kind']=='opaque-image' and r['flags']==2 and r['alignment']==1 and r['section_type']==1,'Exact opaque PROGBITS RO-carrier configuration')
  need(r['name']==f'.rodata.tsl9v4160.image_only_{x:x}' and r['symbol']==f'__tsl9v4160_image_only_{x:x}' and r['symbol_type']==1 and r['symbol_size']==z,'Separate OBJECT storage identity, no code or canonical masquerade')
  need(r['symbol']not in names and r['symbol']not in newnames,'Unique new storage identity');newnames.add(r['symbol'])
 need(seen==expected and sum(r['bytes']for r in p['sections'])==95 and len(p['sections'])==10,'Exact all95B/10interval difference, not selected subset')
def derive():
 s=load(STAGE);rp=W/s['receipt'];need(s['passed']and s['receipt_sha256']=='cbdd8d63e127be93558b8c6d441e2810ad05bf0b4375ec6b691a4b3e24055805'and sha(rp.read_bytes())==s['receipt_sha256'],'Fixed681 source stage')
 j=load(rp);A=j['allocations'];need(len(A)==681,'Actual681 allocations')
 b=FW.read_bytes();need(len(b)==76800 and sha(b)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Fixed original image')
 need(sha(READER.read_bytes())=='7bbbdfdb71d29b7db0b70e1cfb9e780a8f1f66223bd071be9338dc79f43e6d50','Frozen independent ELF parser');md=runpy.run_path(str(READER),run_name='sealed_ELF_integer_reader_only')
 old=set();current=[]
 for n,a in A.items():
  if a['kind']=='RAM':continue
  x=a['originalVA'];z=a['bytes'];cur=set(range(x,x+z));need(not(cur&old)and cur<=set(range(START,END)),'Unique old original-source storage');old|=cur;current.append(dict(name=n,originalVA=x,end_exclusive=x+z,bytes=z,kind=a['kind'],flags=a['flags']))
 source=set(range(START,END));missing=source-old;gaps=intervals(missing)
 need(len(old)==76705 and len(missing)==95 and len(gaps)==10,'Independent complete source difference')
 modes={};names=set()
 for mode,m in j['modes'].items():
  op=Path(m['integrated_object']);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf';e=md['elf'](op.read_bytes());we=md['elf'](wp.read_bytes());need(sha(e['raw'])==m['integrated_sha256']and sha(we['raw'])==m['numeric_witness_sha256'],'Actual object/witness pins')
  need(len(e['relas'])==8280 and md['und'](e)=={'__tsl9v4160_rom_entry'},'Actual unchanged sole resident UND/RELA')
  names|={r['name']for r in e['symbols']if r['name']}
  for r in current:
   x=r['originalVA'];z=r['bytes'];t=we['byname'][r['name']];need(t['address']==x and t['size']==z and t['flags']==r['flags']and t['data']==b[x-START:x-START+z],'Every actual old storage byte/VA/size/flags')
  modes[mode]=dict(object=meta(op),witness=meta(wp),allocations=681,RELA=8280,UND=['__tsl9v4160_rom_entry'],old_source_bytes_verified=76705,strict_rejected_from_pinned_receipt=m['strict_rejected'],strict_link_not_rerun_here=True)
 need(modes['c']['object']['sha256']==modes['cpp']['object']['sha256'],'C/CPP object equality')
 proposal=dict(schema='ID2966-opaque-original-image-carrier-proposal-v1',passed=True,kind='opaque-original-image-source-fidelity',baseline_receipt_sha256=sha(rp.read_bytes()),firmware_sha256=sha(b),sections=[],allocated_bytes=95,allocated_section_count=10,semantic_code_bytes_added=0,carrier_ELF_RO_bytes_added=95,relocations=[],expected_undefined_symbols={},canonical_definitions=[],original_data_classification_proved=False,original_C_object_extent_proved=False,callability_proved=False,UND_closure=False,ABI_closure=False,native_BIN=False)
 contexts=[]
 for x,y in gaps:
  raw=b[x-START:y-START];proposal['sections'].append(dict(name=f'.rodata.tsl9v4160.image_only_{x:x}',symbol=f'__tsl9v4160_image_only_{x:x}',originalVA=x,bytes=y-x,kind='opaque-image',flags=2,alignment=1,section_type=1,symbol_type=1,symbol_size=y-x,raw_hex=raw.hex(),sha256=sha(raw)))
  left=next((r for r in current if r['end_exclusive']==x),None);right=next((r for r in current if r['originalVA']==y),None);need(left is not None and right is not None,'Every gap has actual adjacent old storage')
  cx=max(START,x-16);cy=min(END,y+16)
  contexts.append(dict(**span(b,x,y),left_actual_storage=left,right_actual_storage=right,raw_context=span(b,cx,cy),raw_zero_valued=not any(raw),
   classification='unclassified_original_image_bytes',no_known_entry_implies_padding=False,RO_carrier_flags_do_not_classify_original_bytes=True))
 proposal_gate(proposal,b,old,missing,names)
 decoded={hex(x):r2rows(b,x,y-x)for x,y in gaps if x in(0x8004,0x81ca,0x18630)}
 need(b[4:56]==bytes.fromhex('13000000')*12+bytes.fromhex('73001000'),'Exact12 standard NOPs and EBREAK source form')
 need(b[0x18630-START:0x18638-START]==bytes.fromhex('01a0')*4,'Four original C.J self-loop forms')
 for r in decoded['0x18630']:need(r.get('jump')==r['addr'],'Each loop independently targets itself')
 need(decoded['0x81ca'][-1]['opcode']=='ret','Focused20B decode includesRET; not entry/ABI proof')
 negatives=[]
 for label,mutate in[
  ('drop_one_source_span',lambda p:p['sections'].pop()),
  ('old_storage_overlap',lambda p:p['sections'][0].__setitem__('originalVA',0x8000)),
  ('source_exterior_byte',lambda p:p['sections'][-1].__setitem__('originalVA',END)),
  ('source_byte_changed',lambda p:p['sections'][0].__setitem__('raw_hex','00'+p['sections'][0]['raw_hex'][2:])),
  ('wrong_fragment_size',lambda p:p['sections'][0].__setitem__('bytes',51)),
  ('duplicate_physical_span',lambda p:p['sections'].append(copy.deepcopy(p['sections'][0]))),
  ('executable_carrier_flags',lambda p:p['sections'][1].__setitem__('flags',6)),
  ('generic_RO_misclassification',lambda p:p['sections'][1].__setitem__('kind','RO')),
  ('unexpected_alignment',lambda p:p['sections'][1].__setitem__('alignment',2)),
  ('FUNC_type_promotion',lambda p:p['sections'][1].__setitem__('symbol_type',2)),
  ('original_canonical_definition',lambda p:p['sections'][0].__setitem__('symbol','__tsl9v4160_rom_entry')),
  ('extra_relocation',lambda p:p['relocations'].append(dict(type=1,offset=0))),
  ('new_missing_dependency',lambda p:p['expected_undefined_symbols'].__setitem__('dummy',{})),
  ('false_canonical_alias',lambda p:p['canonical_definitions'].append('__tsl9v4160_rom_entry'))]:
  p=copy.deepcopy(proposal);mutate(p)
  try:proposal_gate(p,b,old,missing,names)
  except AssertionError as ex:negatives.append(dict(case=label,rejected=True,reason=str(ex)))
  else:raise AssertionError('Accepted carrier proposal mutant '+label)
 # In-memory byte assembly establishes only file/source completeness, no linker/BIN result.
 in_memory=bytearray(len(b));seen=set()
 for r in current:
  x=r['originalVA'];z=r['bytes'];in_memory[x-START:x-START+z]=b[x-START:x-START+z];seen.update(range(x,x+z))
 for r in proposal['sections']:
  x=r['originalVA'];raw=bytes.fromhex(r['raw_hex']);in_memory[x-START:x-START+len(raw)]=raw;seen.update(range(x,x+len(raw)))
 need(seen==source and in_memory==b,'Complete in-memory original image, no implicit fill or exterior bytes')
 report=dict(schema='ID2966-residual-original-image-fidelity-proof-v1',passed=True,blocking_findings=[],sources={n:meta(p)for n,p in [('stage',STAGE),('receipt',rp),('firmware',FW),('ELF_reader',READER)]},actual_modes=modes,
  derivation=dict(source_start=START,source_end_exclusive=END,source_bytes=76800,actual_old_allocations=681,actual_old_source_bytes=76705,old_source_intervals_sha256=sha(enc(intervals(old))),missing_source_bytes=95,missing_intervals=gaps,missing_span_count=10,no_old_storage_overlap=True,source_exterior_bytes_added=0),
  original_contexts=contexts,focused_raw_decode=decoded,decoded_forms=dict(NOP_EBREAK_span=[0x8004,0x8038],standard_NOP_count=12,EBREAK_PC=0x8034,decodeable_fragment_span=[0x81ca,0x81de],self_loop_span=[0x18630,0x18638],self_loop_count=4,zero_spans=7,zero_bytes=15,
   decode_does_not_prove_entry_callability_or_execution=True,no_known_entry_does_not_prove_padding_or_nonexecutability=True),
  proposal_interface=dict(file='proposal.json',section_count=10,carrier_RO_bytes=95,kind='opaque-image',ELF_flags=2,ELF_type='SHT_PROGBITS',symbol_type='OBJECT',alignment=1,new_RELA=0,new_UND=0,canonical_closure=0,original_function_or_IRQ_semantics_added=0,
   flags_are_new_carrier_configuration_not_original_data_classification=True),
  complete_file_fidelity_union=dict(bytes=len(seen),originalVA_intervals=intervals(seen),in_memory_byte_exact_original_sha256=sha(in_memory),implicit_unowned_fill_bytes=0,actual_new_native_link_not_performed=True,output_BIN_not_written=True),
  negative_proposal_fixtures=negatives,limits=['No target instruction is executed or emulated.','This is source-file fidelity, not proof that decoded code has an actual entry or that zero bytes are padding.','Carrier flags2 do not assert that the original hardware cannot execute those addresses.','Only new private image-only OBJECT identities are proposed; the original resident UND and all runtime/ABI unknowns remain.','No original source-exterior bytes, relocations, stubs or cross-version content is supplied.','A future integration must preserve every old actual section/symbol/RELA and independently verify actual new carrier bytes and complete source union.'],
  target_execution=False,emulation=False,network=False,hardware=False,ROOT_modified=False,D_modified=False,native_generated=False,native_BIN=False,OTA_ready=False)
 return proposal,report
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();proposal,report=derive()
 for name,j in [('proposal.json',proposal),('source-proof.json',report)]:
  p=HERE/name;bb=enc(j)
  if a.check:need(p.read_bytes()==bb,'Readonly exact '+name)
  else:need(not(HERE/'seal.json').exists(),'No sealed overwrite');p.write_bytes(bb)
 if a.check:
  seal=load(HERE/'seal.json');need(seal['passed'],'Passed own seal')
  for r in seal['members']:
   b=(HERE/r['path']).read_bytes();need(len(b)==r['bytes']and sha(b)==r['sha256'],'Own member byte exact')
 print(json.dumps(dict(passed=True,readonly=a.check,actual_old_allocations=681,source_missing_bytes=95,source_missing_spans=10,new_RELA=0,UND_closure=False,negative_count=len(report['negative_proposal_fixtures']))))
if __name__=='__main__':main()
