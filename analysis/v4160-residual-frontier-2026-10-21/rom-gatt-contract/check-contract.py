"""Source-bound static registry observations. No RV32 interpreter or execution."""
from pathlib import Path
import argparse, hashlib, json, struct, subprocess

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
CASE=W/'apk-analysis/tsl9-wch-resident-candidate-2026-10-21'
SEG=CASE/'carrier-dec2023/REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
PROFILE='conditional-LLVM-Xwchc-RVInst16CL-GPRC'
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p):
 b=p.read_bytes();return dict(path=p.relative_to(W).as_posix() if p.is_relative_to(W) else str(p),bytes=len(b),sha256=sha(b))
def read(p):return json.loads(p.read_bytes())
def verify_seal(p):
 r=read(p);assert r['passed']
 members=r['members']
 if isinstance(members,dict):members=[dict(path=k,**v)for k,v in members.items()]
 for v in members:
  q=p.parent/v['path'];b=q.read_bytes();assert len(b)==v['bytes'] and sha(b)==v['sha256']
 return pin(p)
def qk(word):
 rd=8+((word>>2)&7);rs=8+((word>>7)&7)
 if word&0xe003 in (0x2000,0xa000):
  im=((word>>12)&1)|(((word>>5)&3)<<1)|(((word>>10)&3)<<3)
  return dict(operation='LBU' if word&0xe000==0x2000 else 'SB',reg=rd,base=rs,offset=im,width=1)
 if word&0xe003 in (0x2002,0xa002):
  im=(((word>>10)&7)<<3)|(((word>>5)&3)<<1)
  return dict(operation='LHU' if word&0xe000==0x2000 else 'SH',reg=rd,base=rs,offset=im,width=2)
 if word&0xf803==0x8000:
  f=(word>>5)&3
  im=(word>>7)&15 if f in (0,2) else (((word>>8)&7)<<1)|(((word>>7)&1)<<4)
  return dict(operation=('LBU','LHU','SB','SH')[f],reg=rd,base=2,offset=im,width=1 if f in (0,2) else 2)
 return None

CRITICAL={
 0x4cf46:'6c84',0x4cf48:'5085',0x4cf4a:'eff09fed',0x4cf52:'e30f09fc',0x4cf56:'3e24',
 0x4cf60:'3145',0x4cf6e:'23200500',0x4cf72:'23242501',0x4cf76:'5ea1',0x4cf84:'88c3',
 0x4ceee:'9730fb1f',0x4cef2:'e7804044',0x4cf0a:'13154700',0x4cf12:'36a6',
 0x4b65a:'da23',0x4b660:'8847',0x4b676:'0845',0x4bb5c:'03284500',0x4bb70:'0298',
 0x4c44e:'83280500',0x4c464:'8298',0x4c492:'8297',0x6d52e:'23a8c7fe',
 0x6cfe0:'03a30700',0x6cff6:'0283',0x6d254:'03a34700',0x6d264:'0283',
 0x405c8:'03c80600',0x405d2:'23800601',0x405d6:'e317f6fe'}
def validate(b):
 assert struct.unpack_from('<I',b,0x130)[0]==0x4cf22
 for a,h in CRITICAL.items():assert b[a-0x40000:a-0x40000+len(bytes.fromhex(h))]==bytes.fromhex(h),hex(a)
 assert qk(0x846c)==dict(operation='SH',reg=11,base=2,offset=8,width=2)
 assert qk(0x8550)==dict(operation='SB',reg=12,base=2,offset=10,width=1)
 assert qk(0x243e)==dict(operation='LHU',reg=15,base=8,offset=10,width=2)
 assert qk(0xa15e)==dict(operation='SH',reg=15,base=10,offset=4,width=2)
 assert qk(0x23da)==dict(operation='LHU',reg=14,base=15,offset=4,width=2)
 assert qk(0xa636)==dict(operation='SH',reg=13,base=12,offset=10,width=2)

WINDOWS=[('service-register',0x4cf22,0x4cf96),('service-table-register',0x4ce22,0x4cf22),
 ('callback-lookup',0x4b650,0x4b682),('write-callback',0x4bb22,0x4bbc8),
 ('read-callback',0x4c410,0x4c498),('authorization-example',0x4bce0,0x4bd2c),
 ('callback-node-remove',0x4b830,0x4b88c),('service-find',0x40cb8,0x40d04),
 ('mapped-byte-copy',0x405a2,0x405dc),('role-register',0x6d506,0x6d572),
 ('role-state-invoke',0x6cfd2,0x6cff8),('role-rssi-invoke',0x6d24a,0x6d26c),
 ('role-state-event-invoke',0x6d3ca,0x6d3e2),('role401b0-adjacent',0x6ad8e,0x6adf4)]
def snapshot(path,base,a,z,label):
 command=[str(R2),'-q','-a','riscv','-b','32','-m',hex(base),'-c',f'e scr.color=0;pDj {z-a} @ {a};q',str(path)]
 p=subprocess.run(command,capture_output=True,timeout=30);assert p.returncode==0
 rows={r.get('addr',r.get('offset')):r for r in json.loads(p.stdout)};raw=path.read_bytes();out=[];cursor=a
 while cursor<z:
  pc=cursor;half=int.from_bytes(raw[pc-base:pc-base+2],'little');n=4 if half&3==3 else 2
  assert pc+n<=z;h=raw[pc-base:pc-base+n].hex();r=rows.get(pc,{})
  matched=r.get('size')==n and r.get('bytes')==h
  row=dict(PC=pc,bytes=n,raw_hex=h,standard_r2=r.get('opcode',r.get('disasm','invalid')) if matched else 'standard decoder lost this boundary; raw 16/32-bit prefix retained')
  if n==2:
   decoded=qk(int.from_bytes(bytes.fromhex(h),'little'))
   if decoded:row['conditional_Xwchc']=decoded
  for k in ('jump','fail'): 
   if matched and k in r:row[k]=r[k]
  out.append(row);cursor+=n
 assert cursor==z
 return dict(label=label,start=a,end_exclusive=z,bytes=z-a,sha256=sha(raw[a-base:z-base]),instructions=out,scope='bounded source view, not a full callee or transitive CFG claim')

def derive():
 b=SEG.read_bytes();f=FW.read_bytes();assert sha(b)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22'
 assert sha(f)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 validate(b)
 upstream=[verify_seal(CASE/'carrier-dec2023/final-audit.json'),verify_seal(W/'apk-analysis/tsl9-v4160-residual-image-2026-10-21/registration-contract/seal.json'),verify_seal(W/'apk-analysis/tsl9-v4160-reachable-data-2026-10-21/gatt-data/final-audit.json')]
 files=[SEG,FW,CASE/'carrier-dec2023/source-map.json',CASE/'original-dec2023/wchble_rom.hex',CASE/'original-dec2023/wchble_rom.h',CASE/'instruction-reference/RISCVInstrInfoXwch.td',CASE/'instruction-format-reference/RISCVInstrFormatsC.td',CASE/'instruction-format-reference/RISCVRegisterInfo.td',CASE/'resident-entry/contract.json',CASE/'resident-entry/seal.json']
 assert sha(files[5].read_bytes())=='d18a5c4d0722e20d3d0398f180931118a5125c9ada56a64d32c602ad5bd71490'
 hdr=files[4].read_bytes();assert b'BLE_LIB_JT(63)' in hdr and b'pfnWriteAttrCB' in hdr
 historical=read(files[8])['historical_mapped_callee_comparison']
 assert historical['copy_source']==0x402b0 and historical['copy_destination']==0x20000040
 for row in historical['initializer_instructions']+historical['bootstrap_instructions']:
  va=row['source_flash_VA'];assert b[va-0x40000:va-0x40000+row['size']].hex()==row['raw_hex']
 assert 0x20000332-historical['copy_destination']+historical['copy_source']==0x405a2
 windows=[snapshot(SEG,0x40000,a,z,n)for n,a,z in WINDOWS]
 windows += [snapshot(FW,0x8000,0x8fb8,0x8fd8,'original-service-call'),snapshot(FW,0x8000,0x887a,0x8894,'original-role-call'),snapshot(FW,0x8000,0x186aa,0x18734,'original-reset')]
 init=f[0x1ab60-0x8000:0x1aba0-0x8000];words=list(struct.unpack('<16I',init))
 assert f[0x19dfc-0x8000:0x19e08-0x8000].hex()=='000000008c88000000000000'
 assert f[0x19de0-0x8000:0x19dec-0x8000].hex()=='908b000000000000c8850000'
 assert list(struct.unpack_from('<6I',f,0x1a668-0x8000))==[0x10d30,0x10d2e,0,0x10c36,0x11544,0x10c34]
 negatives=[]
 for a in (0x4cf72,0x4cf76,0x4cf0a,0x4cf12,0x4bb5c,0x4bb70,0x4c44e,0x4b676):
  bad=bytearray(b);bad[a-0x40000]^=4
  try:validate(bad)
  except AssertionError:negatives.append(dict(PC=a,mutated_bit=2,rejected=True))
  else:raise AssertionError('critical raw mutant accepted')
 return dict(schema='original-and-reference-conditional-ROM-GATT-contract-v1',passed=True,source_files=[pin(p)for p in files],upstream_seals=upstream,r2=pin(R2),script_sha256=sha(Path(__file__).read_bytes()),instruction_profile=PROFILE,
 original_observed=dict(service_call=dict(PC=0x8fcc,slot_load_PC=0x8fb8,nominal_slot=0x40130,a0='live GP',a1=4,a2=16,a3=0x19dfc,status_checked=False),role_call=dict(PC=0x8884,nominal_slot=0x401a4,a0='entry role-task argument',a1=0,a2=0x19de0),records=[dict(VA=0x19de0,observed_words=[0x8b90,0,0x85c8]),dict(VA=0x19dfc,observed_words=[0,0x888c,0])],initializer=dict(source=0x1ab60,copied_bytes=128,destination='GP..GP+128',first64_raw_hex=init.hex(),first64_words=words,interpretation='four candidate 16B attributes only; reset snapshot is not registration-time immutability'),canonical_contracts_closed=0),
 reference_candidate=dict(slot40130_target=0x4cf22,service_descriptor=dict(stack_count=dict(offset=8,width=2),stack_key=dict(offset=10,width=1),stack_attrs=dict(offset=12,width=4),count_guard='count!=0',key_guard='7<=key<=16',attrs_stride=16,handle_store=dict(PC=0x4cf12,offset=10,width=2),service_node_bytes=12,service_head=0x20002f88,descriptor_copy=dict(call=0x4cef2,target=0x20000332,mapped_flash=0x405a2,source='SP+8',destination='service_node+4',bytes=8,primitive='source byte read then destination byte store; MMIO clear/fence before null/length guards, restore on normal return')),callback_node=dict(bytes=12,head=0x20002f94,next_offset=0,first_handle_offset=4,first_handle_width=2,record_pointer_offset=8,record_pointer_width=4,record_copied=False,first_handle_nonzero_guard=0x4cf58,record_nonnull_guard=0x4cf52),status=dict(null_attrs=2,invalid_key=24,service_or_callback_allocation_failure=19,no_callback_pointer='service registration status remains0',partial_effect='service handles/list can already be modified before callback-node failure; no local rollback'),lookup=dict(entry=0x4b650,compare_width=2,compare_offset=4,result='LW node+8 record pointer'),invocations=[dict(field=0,width=4,load_PC=0x4c44e,call_PC=0x4c464,kind='read candidate',args=['entry a0','entry a1','entry a3','entry a4','entry a5','entry a6','entry a7'],null_result=14),dict(field=4,width=4,load_PC=0x4bb5c,call_PC=0x4bb70,kind='write candidate',args=['entry a0','attribute returned by mapped lookup','entry a2','entry a3','entry a4','entry a5'],null_result=14),dict(field=8,width=4,load_PC=0x4b676,call_sites=[0x4c492,0x4bd22,0x4be3a],kind='authorize candidate',observed_opcode_args=[10,18])],role401a4=dict(target=0x6d506,saves_record_pointer_at=0x20002ff0,save_PC=0x6d52e,record_copied=False,state_field=dict(offset=0,width=4,load_PC=0x6cfe0,tail_PC=0x6cff6),RSSI_field=dict(offset=4,width=4,load_PC=0x6d254,tail_PC=0x6d264),third_field='not traced to an invocation in these bounded windows'),adjacent401b0=dict(target=0x6ad8e,observed_a2_pointer_store=0x20002fb4,a1_optional_call_target=0x6c0f0,complete_record_extent_proved=False)),
 evidence_windows=windows,critical_raw_instructions=[dict(PC=a,raw_hex=h)for a,h in CRITICAL.items()],negative_cases=negatives,
 limits=dict(installed_resident_identity_proved=False,original_ROM_ABI_proved=False,original_callback_record_complete_extent_proved=False,registration_time_RAM_unchanged_proved=False,global_alias_or_dynamic_ingress_closed=False,physical_ISA_profile_proved=False,unknown_calls='allocator/mapped lookup/UUID helper and transitive callees retain success/ABI/mutation conditions; no arbitrary alias scan proves absence',record_lifetime='candidate stores a pointer; later field loads require record stability/readability and valid callable entries',numeric_private_RO_views='12B snapshots may document conditional candidate reads but do not close original canonical ABI or justify integrating them solely for hole coverage',candidate_mapping='RAM byte-copy mapping is historical candidate initialization evidence, not proof original resident installed or memory physically accessible'),target_executed=False,emulation=False,CPU_stepper=False,network=False,hardware=False,native_provider_generated=False,OTA_ready=False)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');ap.add_argument('--check',action='store_true');a=ap.parse_args();assert a.write!=a.check
 r=derive();raw=(json.dumps(r,indent=2,ensure_ascii=False)+'\n').encode()
 if a.write:
  assert not(HERE/'seal.json').exists();(HERE/'report.json').write_bytes(raw)
 else:
  assert(HERE/'report.json').read_bytes()==raw
  if(HERE/'seal.json').exists():verify_seal(HERE/'seal.json')
 print(json.dumps(dict(passed=True,readonly=a.check,critical_checks=len(CRITICAL),windows=len(r['evidence_windows']),negative_cases=len(r['negative_cases']),canonical_closed=0)))
if __name__=='__main__':main()
