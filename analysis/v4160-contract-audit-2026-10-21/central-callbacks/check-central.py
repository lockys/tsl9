"""Bounded original/reference callback contract; host static parsing only."""
from pathlib import Path
import argparse, hashlib, json, runpy, struct

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
PRIOR=W/'apk-analysis/tsl9-v4160-residual-frontier-2026-10-21/rom-gatt-contract'
OLD=PRIOR/'check-contract.py'
assert hashlib.sha256(OLD.read_bytes()).hexdigest()=='557b361eba6749c401933257349529afba344b96e6746141ab6f8b52542bf95c'
helper=runpy.run_path(str(OLD));snapshot=helper['snapshot'];qk=helper['qk'];verify_seal=helper['verify_seal']
SEG=helper['SEG'];FW=helper['FW'];R2=helper['R2'];CASE=helper['CASE'];pin=helper['pin']
sha=lambda b:hashlib.sha256(b).hexdigest()
def rd(p):return json.loads(p.read_bytes())
def sx(v,n):return v-(1<<n)if v&(1<<(n-1))else v
def pair(raw,base,pc):
 u,l=struct.unpack_from('<II',raw,pc-base);reg=(u>>7)&31
 assert u&127==0x17 and l&0x707f==0x13 and (l>>15)&31==reg and (l>>7)&31==reg
 return dict(HI_PC=pc,LOW_PC=pc+4,register=reg,target=(pc+sx(u&0xfffff000,32)+sx(l>>20,12))&0xffffffff,raw_hex=raw[pc-base:pc-base+8].hex())
CRITICAL={
 0x6ad9c:'2e85',0x6ad9e:'32c6',0x6ada0:'ef100035',0x6ada4:'3246',0x6adac:'23aac7fa',
 0x6c102:'23a0a7fe',0x6c9be:'83a707fe',0x6c9c6:'9c43',0x6c9ca:'8297',
 0x6b7a0:'83a707fe',0x6b7a6:'03a34700',0x6b7b6:'0283',
 0x6ca2c:'83a707fe',0x6ca32:'9c47',0x6ca36:'8297',
 0x6ac34:'83a747fb',0x6ac3a:'9443',0x6ac44:'83053700',0x6ac4c:'8296',
 0x6ac78:'83a747fb',0x6ac7e:'9c47',0x6ac88:'7116',0x6ac8a:'f115',0x6ac94:'8297',
 0x6acaa:'83a747fb',0x6acb0:'dc43',0x6acb4:'2285',0x6acb6:'8297',
 0x6c96e:'3c21',0x6c978:'6369f702',0x6c988:'9c43',0x6c98c:'8287'}
def validate(b,f):
 assert struct.unpack_from('<I',b,0x1b0)[0]==0x6ad8e
 for a,h in CRITICAL.items():assert b[a-0x40000:a-0x40000+len(bytes.fromhex(h))].hex()==h,hex(a)
 a=pair(f,0x8000,0x12372);c=pair(f,0x8000,0x1237a)
 assert(a['register'],a['target'],c['register'],c['target'])==(12,0x1a674,11,0x1a668)
 assert f[0x1236a-0x8000:0x12372-0x8000].hex()=='b707040083a7071b'
 assert f[0x12382-0x8000:0x12384-0x8000].hex()=='8297'
 assert struct.unpack_from('<6I',f,0x1a668-0x8000)==(0x10d30,0x10d2e,0,0x10c36,0x11544,0x10c34)
 assert f[0x10c34-0x8000:0x10c36-0x8000]==f[0x10d2e-0x8000:0x10d30-0x8000]==bytes.fromhex('8280')
 assert qk(0x233c)==dict(operation='LBU',reg=15,base=14,offset=2,width=1)
 assert qk(0x3308)==dict(operation='LBU',reg=10,base=14,offset=1,width=1)
 assert qk(0x2432)==dict(operation='LHU',reg=12,base=8,offset=10,width=2)
 assert qk(0x206e)==dict(operation='LHU',reg=11,base=8,offset=6,width=2)
 assert qk(0x204a)==dict(operation='LHU',reg=10,base=8,offset=4,width=2)
 assert qk(0x2526)==dict(operation='LHU',reg=9,base=10,offset=10,width=2)
 assert qk(0x2550)==dict(operation='LBU',reg=12,base=10,offset=12,width=1)
 assert qk(0x3554)==dict(operation='LBU',reg=13,base=10,offset=13,width=1)

def scan(b):
 hits=[]
 for off in range(0,len(b)-32,2):
  u=struct.unpack_from('<I',b,off)[0]
  if u&127!=0x37 or u&0xfffff000!=0x20003000:continue
  reg=(u>>7)&31
  for delta in range(4,30,2):
   v=struct.unpack_from('<I',b,off+delta)[0];im=sx(v>>20,12)
   if v&127 in (3,0x13) and(v>>15)&31==reg and im in(-32,-76):
    hits.append(dict(LUI_PC=0x40000+off,consumer_PC=0x40000+off+delta,address=0x20003000+im,raw_hex=b[off:off+4].hex()+b[off+delta:off+delta+4].hex()))
 return dict(scan='2-byte aligned raw LUI 20003000 followed within4..28bytes by same-base LW/ADDI immediate -32/-76; syntactic candidates only, not all ROM aliases or instruction starts',hits=hits)

def derive():
 b=SEG.read_bytes();f=FW.read_bytes();assert sha(b)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22';assert sha(f)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
 validate(b,f);prior=verify_seal(PRIOR/'seal.json')
 hdr=CASE/'original-dec2023/wchble_rom.h';lines=hdr.read_bytes().splitlines()
 assert b'BLE_LIB_JT(95)' in b'\n'.join(lines[4650:4665])
 assert b'oobCB' in b'\n'.join(lines[2335:2348])
 windows=[snapshot(SEG,0x40000,0x6ad8e,0x6adf4,'candidate registration'),snapshot(SEG,0x40000,0x6c0f0,0x6c11a,'a1 pointer save'),snapshot(SEG,0x40000,0x6abc6,0x6ad8e,'candidate central event dispatch'),snapshot(SEG,0x40000,0x6c964,0x6ca44,'candidate bond local consumer cases'),snapshot(SEG,0x40000,0x6b77a,0x6b7ca,'candidate pairing callback tail'),snapshot(FW,0x8000,0x12366,0x1238a,'original caller'),snapshot(FW,0x8000,0x10c34,0x10c7a,'original return and handle-byte body'),snapshot(FW,0x8000,0x10d2e,0x10d60,'original return and nominal-slot body'),snapshot(FW,0x8000,0x11544,0x11570,'original event dispatch prefix')]
 dispatch=[]
 for i in range(21):
  value=struct.unpack_from('<I',b,0x6e7d8-0x40000+4*i)[0]
  dispatch.append(dict(index=i,input_opcode=(i+6)&255,word_address=0x6e7d8+4*i,absolute_target=value))
 assert any(x['absolute_target']==0x6c98e for x in dispatch)
 negatives=[]
 for a in(0x6adac,0x6c102,0x6c9c6,0x6b7a6,0x6ca32,0x6ac3a,0x6ac7e,0x6acb0,0x6ac94,0x6c978):
  mutated=bytearray(b);mutated[a-0x40000]^=4
  try:validate(mutated,f)
  except AssertionError:negatives.append(dict(PC=a,bit=2,rejected=True))
  else:raise AssertionError('raw consumer mutant accepted')
 fa=bytearray(f);fa[0x1237e-0x8000+2]^=1
 try:validate(b,fa)
 except AssertionError:negatives.append(dict(PC=0x1237e,role='original pointer-target immediate mutation',rejected=True))
 else:raise AssertionError('original target mutant accepted')
 def record(va):
  raw=f[va-0x8000:va-0x8000+12];return dict(originalVA=va,bytes=12,raw_hex=raw.hex(),sha256=sha(raw),words=list(struct.unpack('<3I',raw)),original_C_object_extent_proved=False)
 r=dict(schema='V131-conditional-central-callback-contract-v1',passed=True,source_files=[pin(p)for p in(SEG,FW,hdr,OLD,CASE/'instruction-reference/RISCVInstrInfoXwch.td',CASE/'instruction-format-reference/RISCVInstrFormatsC.td',CASE/'instruction-format-reference/RISCVRegisterInfo.td')],upstream_seal=prior,r2=pin(R2),script_sha256=sha(Path(__file__).read_bytes()),profile=helper['PROFILE'],
 original=dict(nominal_slot=0x401b0,slot_load_PC=0x1236e,call_PC=0x12382,a0_role='not reconstructed here; candidate header taskID is not original argument proof',pointer_pairs=[pair(f,0x8000,0x12372),pair(f,0x8000,0x1237a)],records=[record(0x1a668),record(0x1a674)],callback_body_observations=[dict(VA=0x10d30,behavior='save entry a1; call word from nominal40038; a2=unsigned returned_a0 rem1000000; tail word from nominal40170 with a0=originala1,a1=0',source_range=[0x10d30,0x10d60],opaque_callee_ABI=True),dict(VA=0x10d2e,behavior='single RET, no local argument dereference'),dict(VA=0x10c36,behavior='compare entry a0 against3 RAM u16 handles; on match store lowbyte of entry a1 into corresponding RAM byte',source_range=[0x10c36,0x10c7a]),dict(VA=0x11544,behavior='LBU entry a0+2, guard<=16, existing original-VA17word relative dispatch; bounded prefix supports event-pointer role only',source_range=[0x11544,0x11570]),dict(VA=0x10c34,behavior='single RET, no local argument dereference')]),
 reference=dict(slot401b0_word=0x6ad8e,registration=dict(task_byte_store=dict(PC=0x6ad96,address=0x200033b2,width=1),a1=dict(nonnull_PC=0x6ad9a,helper_call=0x6ada0,helper_entry=0x6c0f0,save_PC=0x6c102,pointer_address=0x20002fe0,save_width=4,saved_before_further_helper_calls=True),a2=dict(nonnull_PC=0x6ada6,save_PC=0x6adac,pointer_address=0x20002fb4,save_width=4),null_input_behavior='skip pointer replacement, retaining prior RAM value',record_bytes_copied=False,lifetime='retained pointers are dereferenced at later consumer sites; aliases/IRQ/order remain conditions'),
 a1_consumers=[dict(field=0,width=4,pointer_load_PC=0x6c9be,field_load_PC=0x6c9c6,transfer_PC=0x6c9ca,null_guard_PCs=[0x6c9c4,0x6c9c8],selector='mapped lookup result byte+12==8 selects20002FE0; else peripheral20002FE4 path',args=['a0=event+3','a1=zeroextended LHU event+10','a2=LBU event+12','a3=LBU event+13'],return_use='locally ignored; join overwrites s1 with1',original_word=0x10d30,candidate_header='passcodeCB',matching_level='original body consumes saved a1; complete original ABI/opaque calls not proved'),dict(field=4,width=4,pointer_load_PC=0x6b7a0,field_load_PC=0x6b7a6,transfer_PC=0x6b7b6,null_guard_PCs=[0x6b7a4,0x6b7aa],selector='mapped lookup result byte+12==8 selects20002FE0, else20002FE4',args=['a0=entrya0','a1=entrya1','a2=entrya2'],return_use='tail JR after own stack restore',original_word=0x10d2e,candidate_header='pairStateCB',matching_level='original entry RET accepts argument registers without local dereference'),dict(field=8,width=4,pointer_load_PC=0x6ca2c,field_load_PC=0x6ca32,transfer_PC=0x6ca36,null_guard_PCs=[0x6ca30,0x6ca34],selector='mapped lookup result byte+12==8 selects20002FE0, else20002FE4',args=['a0=event+3','a1=zeroextended LHU event+10','a2=event+12','a3=event+28'],original_word=0,candidate_header='oobCB',matching_level='original observed zero word makes candidate field guard skip call; no original callback target')],
 a2_consumers=[dict(field=0,width=4,pointer_load_PC=0x6ac34,field_load_PC=0x6ac3a,transfer_PC=0x6ac4c,null_guard_PCs=[0x6ac38,0x6ac3c],guard='message byte0==145, byte1==14, LHU+4==0x1405; payload=LW message+8',args=['a0=LBU payload+1 | (LBU payload+2 <<8)','a1=signextended LB payload+3'],original_word=0x10c36,candidate_header='rssiCB',matching_level='original comparesa0 withu16handles and stores lowbytea1; supports local scalar roles'),dict(field=4,width=4,pointer_load_PC=0x6acaa,field_load_PC=0x6acb0,transfer_PC=0x6acb6,null_guard_PCs=[0x6acae,0x6acb2],args=['a0=saved received message pointer'],guard='message byte0==208; local opcode paths converge; see bounded source view for each branch',original_word=0x11544,candidate_header='eventCB',matching_level='original first read a0+2/guarded dispatch supports pointer role, not full event ABI'),dict(field=8,width=4,pointer_load_PC=0x6ac78,field_load_PC=0x6ac7e,transfer_PC=0x6ac94,null_guard_PCs=[0x6ac7c,0x6ac80],guard='message byte0==145, byte1==62, byte2==7, mapped lookup nonnull with byte+12==8',args=['a0=zeroextended LHU message+4','a1=(LHU message+6-4)&0xffff','a2=(LHU message+10-4)&0xffff'],original_word=0x10c34,candidate_header='ChangCB',matching_level='original RET does not locally inspect arguments')],
 minimum_read_windows=dict(a1=[0,12],a2=[0,12],meaning='union of conditional word loads, not one unconditional12B read, immutable object proof or exclusive maximum domain'),callback_return_and_message_lifetime='shown central callback paths join6AC04 with a0 restored to saved message and call431BA; callback return does not steer this join; function431BA purpose/free behavior is not established here',bond_dispatch=dict(entry=0x6c964,input='LBU event+2',index='(input-6)&255',unsigned_guard='index<=20',guard_PC=0x6c978,table_base=0x6e7d8,table_bytes=84,table_raw_hex=b[0x6e7d8-0x40000:0x6e82c-0x40000].hex(),entries=dispatch,word_semantics='absolute raw target; JR clears bit0; no target executed'),scan=scan(b)),
 header_evidence=[dict(line=i+1,ASCII=lines[i].decode('ascii','backslashreplace'))for i in list(range(2338,2346))+list(range(2623,2630))+[4656]],raw_windows=windows,critical_raw_checks=[dict(PC=a,raw_hex=h)for a,h in CRITICAL.items()],negative_cases=negatives,
 limits=dict(original_resident_identity_proved=False,physical_ISA_proved=False,original_ABI_closed=False,original_object_extents_proved=False,global_alias_closed=False,callback_order_or_actual_invocation_proved=False,numeric_alias_provider_created=False,canonical_obligations_closed=0,negative_scope='bounded named consumers and syntactic LUI/operand scan only; arbitrary register aliases, memory writes and transitive callees are not excluded'),target_executed=False,emulation=False,CPU_stepper=False,network=False,hardware=False,native_modified=False,D_modified=False,OTA_ready=False)
 return r

def main():
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args();assert a.write!=a.check
 r=derive();raw=(json.dumps(r,indent=2,ensure_ascii=False)+'\n').encode()
 if a.write:
  assert not(HERE/'seal.json').exists();(HERE/'report.json').write_bytes(raw)
 else:
  assert(HERE/'report.json').read_bytes()==raw
  if(HERE/'seal.json').exists():verify_seal(HERE/'seal.json')
 print(json.dumps(dict(passed=True,readonly=a.check,consumers=6,critical_checks=len(CRITICAL),negative_cases=len(r['negative_cases']),canonical_closed=0)))
if __name__=='__main__':main()
