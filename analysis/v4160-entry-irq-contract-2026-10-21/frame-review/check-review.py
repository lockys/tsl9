"""Read-only source/receipt/host-artifact replay. No target instruction execution."""
from pathlib import Path
import argparse, hashlib, json, re, struct
HERE=Path(__file__).resolve().parent;W=HERE.parents[2];MODEL=W/'experiments/tsl9-v4160-irq-frame-contract';SCOPE=HERE.parent
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
VECTOR=W/'experiments/tsl9-v4160-startup/src/vector_native.c'
sha=lambda b:hashlib.sha256(b).hexdigest()
def rd(p):return json.loads(p.read_bytes())
def pin(p):
 b=p.read_bytes();return dict(path=p.relative_to(W).as_posix()if p.is_relative_to(W)else str(p),bytes=len(b),sha256=sha(b))
def seal_check(p,ident):
 b=p.read_bytes();assert sha(b)==ident;r=json.loads(b);assert r['passed']
 for v in r['members']:
  q=p.parent/v['path'];b=q.read_bytes();assert len(b)==v['bytes']and sha(b)==v['sha256']
 return pin(p)
def lwsp(w):
 assert w&0xe003==0x4002
 return(w>>7)&31,(((w>>12)&1)<<5)|(((w>>4)&7)<<2)|(((w>>2)&3)<<6)
def swsp(w):
 assert w&0xe003==0xc002
 return(w>>2)&31,(((w>>9)&15)<<2)|(((w>>7)&3)<<6)
def delta(w):
 assert w&0xef83==0x6101
 n=(((w>>12)&1)<<9)|(((w>>6)&1)<<4)|(((w>>5)&1)<<6)|(((w>>3)&3)<<7)|(((w>>2)&1)<<5)
 return n-1024 if n&512 else n
def raw_facts(f):
 u16=lambda p:struct.unpack_from('<H',f,p-0x8000)[0]
 u32=lambda p:struct.unpack_from('<I',f,p-0x8000)[0]
 order=[r for r in range(1,32)if r not in(2,3)];rows=[]
 assert u32(0x8448)==0x02000593 and u32(0x844c)==0x8045a073
 assert lwsp(u16(0x8450))==(11,0) and u32(0x8452)==0x34159073
 for i,reg in enumerate(order):
  want=(reg,4+4*i)
  assert lwsp(u16(0x8456+2*i))==swsp(u16(0x849a+2*i))==lwsp(u16(0x84de+2*i))==want
  rows.append(dict(register=reg,offset=want[1],width=4,restore8448_PC=0x8456+2*i,save8498_PC=0x849a+2*i,restore8498_PC=0x84de+2*i))
 assert delta(u16(0x8490))==128 and delta(u16(0x8498))==-128 and delta(u16(0x8518))==128
 assert u32(0x8492)==u32(0x851a)==0x30200073
 assert u32(0x84d4)==0x18018593 and u16(0x84d8)==0x4188 and u32(0x84da)==0x000500e7
 return dict(register_ids=order,register_slots=rows,frame_bytes=128,CSR=dict(PC=0x844c,number=0x804,funct3=2,source_gpr=11,mask=32),MEPC=dict(load_PC=0x8450,write_PC=0x8452,CSR=0x341,funct3=1,offset=0),callback=dict(PC=0x84da,width=4,rs1=10,rd=1,immediate=0,link=0x84de,low_bit_cleared=True,loaded_raw_pointer_retained_in_a0=True,a1='GP+384',null_guard=False),complete_original_body_partition=True,GP_SP_in_saved_register_sequence=False,wrapper8498_writes_MEPC=False)
def pe(p):
 b=p.read_bytes();assert b[:2]==b'MZ';n=struct.unpack_from('<I',b,0x3c)[0];assert b[n:n+4]==b'PE\0\0';assert struct.unpack_from('<H',b,n+4)[0]==0x8664
 return dict(**pin(p),format='host PE32+ x64; not original RV32')
def derive():
 f=FW.read_bytes();assert sha(f)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 facts=raw_facts(f);source_files={n:pin(MODEL/n)for n in('src/irq_frames.h','src/irq_frames.c','tests/test_irq_frames.c','verify.ps1','source-map.json','README.md')}
 body=(MODEL/'src/irq_frames.c').read_text();m=re.search(r'frame_regs\[29\]=\{([^}]+)\}',body);assert m and list(map(int,m[1].split(',')))==facts['register_ids']
 proof=seal_check(SCOPE/'irq-frames/seal.json','1bd641d9033470feab0f50061bc055e118fee5c7ce3764da5fc97f980c946954')
 fmap=rd(SCOPE/'irq-frames/frame-map.json');assert fmap['frame_bytes']==128
 native={int(pc,16):int(value,16).to_bytes(int(n),'little')for n,value,pc in re.findall(r'"\.(2|4)byte 0x([0-9a-f]+) # sourceVA([0-9a-f]+)\\n"',VECTOR.read_text())}
 for start,end in((0x8448,0x8496),(0x8498,0x851e)):
  p=start
  while p<end:
   raw=native[p];assert raw==f[p-0x8000:p-0x8000+len(raw)];p+=len(raw)
  assert p==end
 smap=rd(MODEL/'source-map.json');assert smap['register_ids']==facts['register_ids']and smap['proof_seal_sha256']==proof['sha256']
 assert pin(SCOPE/'irq-frames/frame-map.json')['sha256']==smap['frame_map_sha256']
 for v in smap['source_ranges']:assert sha(f[v['address']-0x8000:v['address']-0x8000+v['bytes']])==v['sha256']
 parents={};artifacts={}
 names={'c':'2c7c973652154ec2a8c3bda6167ce4b9-c','cpp':'6cb9fa89353340f39b1cc148b7b3917e-cpp'}
 for mode,folder in names.items():
  p=MODEL/'build'/folder/'verification.json';r=rd(p);assert r['passed']and r['mode']==mode and r['tests']['passed']and(r['tests']['groups'],r['tests']['checks'])==(16,1295)
  assert len(r['source_sha256'])==6
  for n,h in r['source_sha256'].items():assert pin(MODEL/n)['sha256']==h
  for n,h in r['proof_sha256'].items():assert pin(Path(n))['sha256']==h
  assert pin(Path(r['compiler']))['sha256']==r['compiler_sha256']
  x=pe(Path(r['executable']));assert x['sha256']==r['executable_sha256']
  parents[mode]=pin(p);artifacts[mode]=dict(executable=x,tests=r['tests'],proofs=r['proof_sha256'])
 own={}
 for mode,folder in {'c':'ab9853793362472fa1e50bcdf3197a52-c','cpp':'c294dc1bb49d40c3b80b44f092031bf4-cpp'}.items():
  p=HERE/'build'/folder/'verification.json';r=rd(p);out=json.loads(r['output']);assert r['passed']and r['exit_code']==0 and(out['groups'],out['checks'])==(11,713)
  for n,h in r['source_sha256'].items():assert pin(Path(n))['sha256']==h
  x=pe(Path(r['executable']));assert x['sha256']==r['executable_sha256'];own[mode]=dict(receipt=pin(p),executable=x,groups=11,checks=713)
 negative=[]
 for pc in(0x844c,0x8452,0x849a,0x84d4,0x84da,0x84de):
  bad=bytearray(f);bad[pc-0x8000]^=4
  try:raw_facts(bad)
  except AssertionError:negative.append(dict(PC=pc,bit=2,rejected=True,scope='host source-byte fixture, no target execution'))
  else:raise AssertionError('wrong raw frame contract accepted')
 return dict(schema='ID2966-readable-irq-frame-independent-review-v1',passed=True,blocking_findings=[],parent_receipts=parents,parent_artifacts=artifacts,reviewed_source_files=source_files,reviewed_document_hashes={'experiments/tsl9-v4160-irq-frame-contract/README.md':source_files['README.md']['sha256']},source=pin(FW),native_vector_source=pin(VECTOR),source_proof_seal=proof,frame_map=pin(SCOPE/'irq-frames/frame-map.json'),raw_facts=facts,raw_negative_cases=negative,independent_host_harness=own,independent_cases=['only bit0 unknown permits exact cleared target; higher unknown bit halts','callback makes live SP unknown after29 stores without rollback','alternate SP/frame, partial-known restores and preserved callback MEPC/GP changes','callback transfer retains memory/SP/GP effects without restore','CSR_WRITE effect then HALT preserves external effect and earlier local prefix','partial-known loads followed by failed later read preserve earlier restored registers','budget0 and budget30 preserve arithmetic/RA prefix and last actually issued request','missing effect provider stops after SP decrement and before completed store','uint32 address wrap and target0 reach explicit synthetic callback'],scope_resolutions=['Budget counts provider observations; preceding pure arithmetic/link-register writes may already have happened.','Callback interface must preserve gpr0 and engine control; only register/CSR/memory data changes are admitted.'],limits=dict(physical_IRQ_ABI_proved=False,original_C_ABI_proved=False,hardware_frame_producer_proved=False,MRET_executed=False,unknown_backend_effects_not_assumed_success=True,synthetic_only=True,native_BIN=False,OTA_ready=False),target_executed=False,CPU_stepper=False,emulation=False,network=False,hardware=False,ROOT_native_modified=False,D_modified=False,script_sha256=sha(Path(__file__).read_bytes()))
def main():
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.write!=a.check
 r=derive();raw=(json.dumps(r,indent=2)+'\n').encode()
 if a.write:
  assert not(HERE/'final-audit.json').exists();(HERE/'review.json').write_bytes(raw)
 else:
  assert(HERE/'review.json').read_bytes()==raw
  if(HERE/'final-audit.json').exists():
   s=rd(HERE/'final-audit.json');assert s['passed']and s['sealed']and s['review_sha256']==sha(raw)
   for v in s['members']:
    q=HERE/v['path'];b=q.read_bytes();assert len(b)==v['bytes']and sha(b)==v['sha256']
 print(json.dumps(dict(passed=True,readonly=a.check,blocking_findings=[],parent_checks_per_language=1295,independent_checks_per_language=713,raw_negative_cases=6)))
if __name__=='__main__':main()
