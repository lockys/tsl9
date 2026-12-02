"""Bounded reference-resident static evidence. Never executes or emulates target."""
import argparse, hashlib, json, runpy, struct, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
CAND=W/'apk-analysis/tsl9-wch-resident-candidate-2026-10-21'
CD=CAND/'carrier-dec2023'; SEG=CD/'REFERENCE-CANDIDATE-ONLY-00040000-0006EA66.bin'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R2='C:/Users/locky/Tools/radare2/bin/r2.exe'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def enc(j):return (json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode()
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def need(v,m):
 if not v:raise AssertionError(m)
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def u(b,p,n=4,base=0x40000):return int.from_bytes(b[p-base:p-base+n],'little')
def clw(h):
 need(h&0xe003==0x4000,'CLW encoding')
 return dict(rd=8+((h>>2)&7),rs1=8+((h>>7)&7),offset=((h>>5)&1)*64+((h>>10)&7)*8+((h>>6)&1)*4,width=4)
def cli(h):
 need(h&0xe003==0x4001,'CLI encoding');return dict(rd=(h>>7)&31,imm=sx(((h>>12)&1)*32+((h>>2)&31),6))
def swsp(h):
 need(h&0xe003==0xc002,'C.SWSP encoding');return dict(rs2=(h>>2)&31,offset=((h>>9)&15)*4+((h>>7)&3)*64,width=4)
def ii(w):return dict(opcode=w&127,rd=(w>>7)&31,funct3=(w>>12)&7,rs1=(w>>15)&31,imm=sx(w>>20,12))
def pair(b,p):
 h=u(b,p);l=u(b,p+4);need(h&127==23 and l&127 in(19,0x67) and (l>>15)&31==(h>>7)&31,'AUIPC/low pair')
 return (p+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff
def xwch(h):
 f=h>>13;q=h&3
 if f in(1,5) and q in(0,2):
  width=1 if q==0 else 2;off=(((h>>12)&1)+(((h>>10)&3)<<3)+(((h>>5)&3)<<1)) if q==0 else (((h>>10)&7)<<3)|(((h>>5)&3)<<1)
  return dict(profile='LLVM HasVendorXwchc',operation=('LBU' if width==1 else 'LHU') if f==1 else ('SB' if width==1 else 'SH'),register=8+((h>>2)&7),base_register=8+((h>>7)&7),offset=off,width=width)
 if q==0 and h>>11==16:
  k=(h>>5)&3;width=1 if k in(0,2) else 2;off=(h>>7)&15 if width==1 else (((h>>8)&7)<<1)|(((h>>7)&1)<<4)
  return dict(profile='LLVM HasVendorXwchc',operation=('LBU' if width==1 else 'LHU') if k<2 else ('SB' if width==1 else 'SH'),register=8+((h>>2)&7),base_register=2,offset=off,width=width)
 return None

def gate(b):
 need(u(b,0x400a4)==0x43c7e,'Actual reference slot400A4')
 need(clw(u(b,0x43cba,2))==dict(rd=14,rs1=9,offset=56,width=4),'Input cfg readCB+56')
 need(clw(u(b,0x43cc0,2))==dict(rd=14,rs1=9,offset=60,width=4),'Input cfg writeCB+60')
 need(ii(u(b,0x43cc8))==dict(opcode=19,rd=12,funct3=0,rs1=0,imm=64) and ii(u(b,0x43cda))==dict(opcode=19,rd=12,funct3=0,rs1=0,imm=64),'Two exact64B requests')
 need(pair(b,0x43cd2)==0x2000039c and pair(b,0x43ce4)==0x20000332,'Resident own memset/copy targets')
 need(ii(u(b,0x43ce0))==dict(opcode=19,rd=10,funct3=0,rs1=8,imm=492) and ii(u(b,0x43cec))==dict(opcode=19,rd=15,funct3=0,rs1=8,imm=492),'Copy destination and saved globalbase')
 need(clw(u(b,0x43d34,2))==dict(rd=15,rs1=15,offset=44,width=4) and u(b,0x43d38,2)==0x9782,'Initial callback+44 actual call')
 w=u(b,0x43d3e);need((w&127,(w>>12)&7,(w>>15)&31,(w>>20)&31,((w>>25)<<5)|((w>>7)&31))==(35,1,15,10,420),'Initial callback return stored halfword')
 need(clw(u(b,0x4404a,2))==dict(rd=15,rs1=8,offset=56,width=4) and cli(u(b,0x44054,2))==dict(rd=11,imm=1) and u(b,0x44056,2)==0x9782,'First read callback one word')
 need(clw(u(b,0x440b0,2))==dict(rd=14,rs1=8,offset=60,width=4) and u(b,0x440b6,2)==0x8189 and u(b,0x440be,2)==0x9702,'Write callback blockbytes>>2')
 need(clw(u(b,0x4431c,2))==dict(rd=14,rs1=15,offset=60,width=4) and u(b,0x4433c,2)==0x8189 and u(b,0x4433e,2)==0x9702,'Commit write callback')
 need(xwch(u(b,0x43cf0,2))==dict(profile='LLVM HasVendorXwchc',operation='LHU',register=14,base_register=15,offset=12,width=2),'SNVBlock u16')
 need(ii(u(b,0x43cf4))['imm']==256 and xwch(u(b,0x43cf8,2))['operation']=='SH','Default block256')
 need(clw(u(b,0x43ee4,2))==dict(rd=14,rs1=14,offset=44,width=4) and u(b,0x43ef6,2)==0x9702,'Repeated callback+44 actual call')
 need(xwch(u(b,0x43f00,2))==dict(profile='LLVM HasVendorXwchc',operation='LHU',register=14,base_register=14,offset=8,width=2),'Previous sample u16 read')
 need(cli(u(b,0x43f24,2))==dict(rd=14,imm=20) and xwch(u(b,0x43f36,2))==dict(profile='LLVM HasVendorXwchc',operation='SH',register=8,base_register=9,offset=8,width=2),'Threshold20 and conditional sample store')

def original_gate(b):
 for p,offset,reg in ((0x19a7e,72,14),(0x19a88,76,14),(0x19a9e,60,15)):
  need(swsp(u(b,p,2,0x8000))==dict(rs2=reg,offset=offset,width=4),'Original record callback store exact offset/register')
 need(u(b,0x19ae2,base=0x8000)==0x000407b7 and ii(u(b,0x19ae6,base=0x8000))==dict(opcode=3,rd=15,funct3=2,rs1=15,imm=164),'Original nominal400A4 consumer')
 need(u(b,0x19aea,2,0x8000)==0x0808 and u(b,0x19aec,2,0x8000)==0x9782,'Original SP+16 argument and actual indirect call')
 need(u(b,0x197a2,2,0x8000)==0x8732 and u(b,0x197aa,2,0x8000)==0x85aa and u(b,0x197ac,2,0x8000)==0x853a,'Original read adapter registers')
 need(ii(u(b,0x197a6,base=0x8000))==dict(opcode=19,rd=12,funct3=1,rs1=11,imm=2),'Original wordcount shift2')

RANGES=[('BLE_LibInit',0x43c7e,228),('byte_copy_mapped_helper',0x405a2,58),('byte_clear_mapped_helper',0x4060c,46),
 ('postconfig_initialization',0x43b3e,320),('temperature_recheck',0x43edc,106),('SNV_initial_read_write',0x44022,160),
 ('SNV_read_family',0x440c2,590),('SNV_commit',0x44310,76),('SNV_update_family',0x4435c,606)]
def source_rows(name,b,p,n,base,path):
 out=subprocess.run([R2,'-n','-q','-a','riscv','-b32',f'-m{base:#x}','-c',f'pDj {n} @ {p:#x}','-c','q',str(path)],capture_output=True,text=True,check=True,timeout=40)
 rows=json.loads(out.stdout);keep=[];cursor=p
 for r in rows:
  need(r['addr']==cursor,'Contiguous static source context');width=4 if b[cursor-base]&3==3 else 2
  need(r['size']==width and len(bytes.fromhex(r['bytes']))==width and bytes.fromhex(r['bytes'])==b[cursor-base:cursor-base+width],'Actual raw width/bytes')
  item={k:r[k] for k in('addr','size','bytes','opcode','jump','fail') if k in r};profile=xwch(int.from_bytes(bytes.fromhex(r['bytes']),'little')) if width==2 else None
  if profile:item['explicit_Xwchc_interpretation']=profile
  need(r['opcode']!='invalid' or profile is not None,'Unsupported ISA stops claim');keep.append(item);cursor+=width
 need(cursor==p+n,'Context ends on actual boundary')
 return dict(name=name,sourceVA=p,bytes=n,sha256=sha(b[p-base:p-base+n]),instructions=keep)
def sealed(p):
 j=load(p);need(j['passed'],'Sealed input passed')
 rows=j.get('members',j.get('files'));need(rows,'Actual seal members')
 if isinstance(rows,dict):rows=[dict(path=k,**v) for k,v in rows.items()]
 for r in rows:
  b=(p.parent/r['path']).read_bytes();need(len(b)==r['bytes'] and sha(b)==r['sha256'],'Actual sealed upstream member')
 return meta(p)

def derive():
 b=SEG.read_bytes();need(len(b)==191078 and sha(b)=='133d37055626caa1ac0f0abd0b8ec4d8c5786a61d52e6a2ef24ae2705aa15a22','Pinned reference carrier')
 hx=CAND/'original-dec2023/wchble_rom.hex';need(sha(hx.read_bytes())=='11d849ac3333535b31dae1941afd8d59fa99ad7760de5c1e64bdfcc8c0024bb5','Pinned original public HEX')
 parser=CD/'intel_hex.py';need(sha(parser.read_bytes())=='727ec4a519e751f72180381ab9129d58e351affd0bc467a99889f1f14e77e5df','Sealed strict HEX parser')
 decoded=runpy.run_path(str(parser),run_name='HEX_data_parser_only')['parse'](hx.read_bytes());need(decoded['segments'][0]==(0x40000,b),'Carrier is exact original HEX segment, no fill')
 proofseals=[sealed(CD/'final-audit.json'),sealed(CAND/'resident-entry/seal.json'),sealed(W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/callback-frontier/seal.json'),sealed(W/'apk-analysis/tsl9-v4160-conditional-runtime-2026-10-21/flash-evidence/seal.json')]
 entry=load(CAND/'resident-entry/contract.json')['historical_mapped_callee_comparison']
 need(entry['copy_source']==0x402b0 and entry['copy_destination']==0x20000040,'Actual historical RAM load mapping, not main candidate offset')
 for group in ('bootstrap_instructions','initializer_instructions'):
  for r in entry[group]:need(bytes.fromhex(r['raw_hex'])==b[r['source_flash_VA']-0x40000:r['source_flash_VA']-0x40000+r['size']],'Historical mapping raw operands')
 copyflash=entry['copy_source']+(u(b,0x4004c)-entry['copy_destination']);need(copyflash==0x405a2,'Actual slot4004C RAM source')
 llvm=CAND/'instruction-reference/RISCVInstrInfoXwch.td';need(sha(llvm.read_bytes())=='d18a5c4d0722e20d3d0398f180931118a5125c9ada56a64d32c602ad5bd71490','Primary LLVM Xwch encoding source')
 need(xwch(0x2294)['operation']=='LBU' and xwch(0x2294)['offset']==0,'Prior independently checked profile vector')
 original=FW.read_bytes();need(sha(original)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Original ID2966')
 gate(b);original_gate(original);contexts=[source_rows(name,b,p,n,0x40000,SEG) for name,p,n in RANGES]
 contexts += [source_rows('original_read_adapter',original,0x1979a,30,0x8000,FW),source_rows('original_write_adapter',original,0x197be,50,0x8000,FW),source_rows('original_config_construction',original,0x19a20,210,0x8000,FW)]
 original_fields=[]
 for hi,low,store,off,target in ((0x19a76,0x19a7a,0x19a7e,56,0x1979a),(0x19a80,0x19a84,0x19a88,60,0x197be),(0x19a92,0x19a96,0x19a9e,44,0x197f0)):
  h=u(original,hi,base=0x8000);l=u(original,low,base=0x8000);need((hi+sx(h&0xfffff000,32)+sx(l>>20,12))&0xffffffff==target,'Original callback address pair')
  original_fields.append(dict(HI_PC=hi,LOW_PC=low,store_PC=store,record_offset=off,original_callback=target))
 # Raw operand mutations enter exactly the same semantic-field gate, not a hash check.
 mutants=[]
 for tag,p,n,v in [('slot400A4_other_entry',0x400a4,4,0x43d62),('read_field52',0x43cba,2,u(b,0x43cba,2)^0x400),
  ('config_copy60',0x43cda,4,u(b,0x43cda)^0x7c00000),('copy_wrong_helper',0x43ce8,4,u(b,0x43ce8)^0x100000),
  ('write_word_shift1',0x440b6,2,0x8185),('first_read_count2',0x44054,2,0x4589),
  ('block_default128',0x43cf4,4,u(b,0x43cf4)^0x18000000),('ts_field40',0x43d34,2,u(b,0x43d34,2)^0x40)]:
  bb=bytearray(b);bb[p-0x40000:p-0x40000+n]=v.to_bytes(n,'little')
  try:gate(bb)
  except AssertionError as ex:mutants.append(dict(case=tag,sourcePC=p,rejected=True,reason=str(ex)))
  else:raise AssertionError('Accepted reference raw operand mutation '+tag)
 for tag,p,n,v in [('original_callback_store_offset',0x19a7e,2,u(original,0x19a7e,2,0x8000)^0x200),('original_wordcount_shift3',0x197a6,4,u(original,0x197a6,base=0x8000)^0x100000)]:
  bb=bytearray(original);bb[p-0x8000:p-0x8000+n]=v.to_bytes(n,'little')
  try:original_gate(bb)
  except AssertionError as ex:mutants.append(dict(case=tag,sourcePC=p,rejected=True,reason=str(ex)))
  else:raise AssertionError('Accepted original source operand mutation '+tag)
 reads=[dict(load=0x4404a,call=0x44056,a0='copied cfg.SNVAddr (+8)',a1='1 word',a2='caller SP+12 (4-byte local slot)',return_usage='Ignored; next loads SP+12 data and compares with SNVAddr.'),
  dict(load=0x4412c,call=0x44136,a0='copied cfg+8',a1='zero_extended_u16(cfg+12)>>2',a2='allocated block buffer',return_usage='Ignored; next reloads cfg+8 and saved buffer.'),
  dict(load=0x441be,call=0x441c8,a0='copied cfg+8',a1='zero_extended_u16(cfg+12)>>2',a2='fresh allocated block buffer',return_usage='Ignored; jumps to normal buffer parser.'),
  dict(load=0x44262,call=0x4426c,a0='selected block address from id arithmetic',a1='zero_extended_u16(cfg+12)>>2',a2='fresh allocated block buffer',return_usage='Ignored; subsequent parser consumes buffer.'),
  dict(load=0x4441a,call=0x44422,a0='current selected block address',a1='zero_extended_u16(cfg+12)>>2',a2='saved resident block buffer',return_usage='Ignored; saves selected address.'),
  dict(load=0x444fa,call=0x44504,a0='s5 selected block address',a1='zero_extended_u16(cfg+12)>>2',a2='saved resident block buffer',return_usage='Ignored; saves selected address.')]
 writes=[dict(load=0x440b0,call=0x440be,a0='cfg.SNVAddr + zero_extended_u16(blockbytes)*i',a1='zero_extended_u16(blockbytes)>>2',a2='allocated and FF-initialized block buffer; first word set to destination address',return_usage='Ignored; increments/loops by freshly read u8 cfg+14; then frees buffer.'),
  dict(load=0x4431c,call=0x4433e,a0='saved selected address at resident2000319C+36',a1='zero_extended_u16(cfg+12)>>2',a2='resident saved block buffer at2000319C+32',return_usage='Ignored; frees buffer and clears saved buffer/address words.')]
 # Assert each ledger call and callback load is actually present in captured contexts.
 bypc={r['addr']:r for c in contexts for r in c['instructions']}
 for r in reads+writes:
  need(r['load'] in bypc and r['call'] in bypc and bypc[r['call']]['opcode'].startswith('jalr'),'Actual load/call ledger source rows')
 return dict(schema='WCH-V131-reference-storage-callback-contract-v1',passed=True,candidate_only=True,
  sources=dict(candidate_segment=meta(SEG),original_HEX=meta(hx),source_map=meta(CD/'source-map.json'),original_firmware=meta(FW),LLVM_profile=meta(llvm),candidate_header_V140_only=meta(W/'apk-analysis/tsl9-function-hardware/hardware/wchble_rom.h')),
  upstream_seals=proofseals,original_callback_record_fields=original_fields,
  actual_reference_entry=dict(slot=0x400a4,entry=0x43c7e,condition='Actual reference bytes and successful prior candidate initialization under explicit Xwchc profile.',
   SNV_nonzero_check_PC=0x43cb6,required_callbacks_null_checks=[0x43cba,0x43cbe,0x43cc0,0x43cc2],null_callback_failure_result=6,
   cfg_input_bytes=64,clear_request=dict(PC=0x43cd2,target=0x2000039c,destination=0x200031ec,value=0,bytes=64),
   copy_request=dict(PC=0x43ce4,target=0x20000332,source='input cfg pointer saved in s1',destination=0x200031ec,bytes=64),
   callback_storage=dict(ts_address=0x20003218,read_address=0x20003224,write_address=0x20003228),
   copied_record_lifetime='Resident RAM record retained after initializer returns; original SP record not used as the later field storage. Embedded pointers still need live targets; reinitialization/other writers/interrupt interleaving remain unknown.',
   remaining_source_read='After copy,43D2A reads input record byte22 while source s1 is still live. Does not establish all external retention/alias effects.',
   initialization_after_copy=[0x43d38,0x43d4c],normal_success_result=0),
  mapped_memory_helpers=dict(slot4004C=u(b,0x4004c),runtime_copy=0x20000332,flash_copy=copyflash,copy_bytes=58,
   historical_copy_source=entry['copy_source'],historical_copy_destination=entry['copy_destination'],historical_copy_last_word_inclusive=entry['copy_last_word_inclusive'],
   copy_semantics='Forward byte copy for nonnull a0/a1 and positive a2; a0/a1/a2 retained, returns unchanged a0; saves/zeroes/restores MMIO4002420C with FENCE.I before null/length checks. No physical access/coherence claim.'),
  read_callback_field56=dict(copied_offset=56,sites=reads,count_unit='32-bit words inferred from exact callback arguments and original adapter shift2; header is supporting candidate label only',normal_result_required=False),
  write_callback_field60=dict(copied_offset=60,sites=writes,normal_result_required=False,synchronous_use='Buffers are used/freed immediately after normal return; no asynchronous retention protocol demonstrated.'),
  ts_callback_field44=dict(copied_offset=44,initial_load_PC=0x43d34,initial_call_PC=0x43d38,
   initial_argument_registers='No explicit argument preparation for tsCB: after the exact byte-copy helper normal return, a0 remains resident cfg destination, a1 original cfg pointer, a2=64; none of these are a proved public tsCB argument contract.',
   initial_result_store=dict(PC=0x43d3e,address=0x200031a4,width=2),
   repeated_load_PC=0x43ee4,repeated_call_PC=0x43ef6,repeated_function=0x43edc,
   repeated_return='Save full a0 in s0. old=LHU[200031A4]. Select max/min using unsigned32(new_a0,old), then truncate each to16; subtract in32 bits. If old==0 or signed(delta)<=20, return without sample update. Otherwise optionally invoke copied+48 at43F30, call641B0, store low16(s0) at200031A4. It equals an absolute u16 difference only under an additional zero-extended16 callback-return condition.',
   original_callback=0x197f0,IRQ_task_context_proved=False),
  original_fixed256_comparison=dict(read_adapter=0x1979a,read_register_relation='a0=input buffer(a2),a1=input address(a0),a2=uint32(input wordcount(a1)<<2); calls original slot4004C, returns0 after normal return.',
   write_adapter=0x197be,write_register_relation='Preserves incoming address/buffer, ignores wordcount; invokes fixed64word/256B program chain, returns0 after normal return.',
   original_config=dict(SNV_base=0x08077c00,SNV_base_store_PC=0x19a52,block_field_offset=12,local_explicit_block_assignment=False,
    conditional_zero_request='19A20 a2=64,19A2E a1=0,19A36 a0=SP+16,19A38 original slot40048; only under reference helper semantics does block field begin0.',
    packed_num_buffer_store_PC=0x19a5a,nominal_SNVNum=3),
   reference_default_blockbytes=256,reference_whole_block_wordcount=64,
   conclusion='Under reference clear/copy/default semantics and unchanged copied config, reference whole-block count64 matches original fixed256B wrapper. This does not prove original installed resident identity, successful flash access or immutable input lifetime.'),
  bounded_source_contexts=contexts,raw_operand_negatives=mutants,
  limitations=['Original runtime400A4 consumer is absent from original capture; referenceV1.31 is not proved original resident despite first21-byte version prefix.',
   'Candidate header retained locally is V1.40. Names/prototypes support hypotheses; actual V1.31 raw offsets/load/calls are the evidence here.',
   'Explicit LLVM Xwchc interpretation is required for compressed byte/halfword accesses; original standard r2 disassembly is retained unchanged.',
   'No all-resident writer/callsite/IRQ-context closure. Listed families are source-bound selected callback consumers, not a global absence claim for other aliases/paths.',
   'Candidate startup inclusive copy/hole and zero-overwrite conditions documented by resident-entry remain open; this static analysis does not assert candidate can initialize or execute.',
   'All original23 UND stay open; no canonical provider/alias, native/ROOT/D edit, BIN, target execution/emulation, network or hardware.'],
  original_resident_identity_proved=False,original_callback_ABI_closed=False,original_UND_closed=0,target_executed=False,emulation=False,network=False,hardware=False,provider_generated=False)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args();j=derive();p=HERE/'report.json';bb=enc(j)
 if a.check:
  need(p.read_bytes()==bb,'Byte-exact regenerated report');s=load(HERE/'seal.json');need(s['passed'],'Final seal')
  for r in s['members']:
   data=(HERE/r['path']).read_bytes();need(len(data)==r['bytes'] and sha(data)==r['sha256'],'Every own member')
 else:
  need(not(HERE/'seal.json').exists(),'No sealed overwrite');p.write_bytes(bb)
 print(json.dumps(dict(passed=True,readonly=a.check,reference_slot400A4='43C7E',copied_cfg_bytes=64,read_sites=6,write_sites=2,original_UND_closed=0)))
if __name__=='__main__':main()
