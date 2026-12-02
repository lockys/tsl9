"""Read existing ELF/source only. Host raw-operand checks; never executes target."""
import argparse, hashlib, json, runpy, struct, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent; W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
RECEIPT=ROOT/'build/finite-data-extension-190bd08439fa480cbb4400235344099e/verification.json'
RECEIPT_SHA='19d64ea10cafb390d859689c234a87d02fc8efb58ea27664f52ef7a7ffec2b45'
READER=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
READER_SHA='735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
FW_SHA='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
R2='C:/Users/locky/Tools/radare2/bin/r2.exe'
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def load(p):return json.loads(p.read_bytes())
def meta(p):
 b=p.read_bytes();return dict(path=p.resolve().relative_to(W).as_posix(),bytes=len(b),sha256=sha(b))
def sx(v,n):return v-(1<<n) if v&(1<<(n-1)) else v
def u(b,pc,n=4):return int.from_bytes(b[pc-0x8000:pc-0x8000+n],'little')
def i(x):return sx(x>>20,12)
def gp_address(x,rd):return x&127==19 and (x>>12)&7==0 and (x>>15)&31==3 and (x>>7)&31==rd and i(x)==0
def clw(h):
 assert h&0xe003==0x4000
 return dict(rd=8+((h>>2)&7),rs1=8+((h>>7)&7),offset=((h>>5)&1)*64+((h>>10)&7)*8+((h>>6)&1)*4,width=4)
def cli(h):
 assert h&0xe003==0x4001
 return dict(rd=(h>>7)&31,imm=sx(((h>>12)&1)*32+((h>>2)&31),6))
def fields(x):return dict(opcode=x&127,rd=(x>>7)&31,funct3=(x>>12)&7,rs1=(x>>15)&31,imm=i(x))
def gate(b):
 assert [u(b,0x1ab60+k) for k in (12,28,36)]==[0x1ab38,0x1ab42,0x1ab44]
 assert gp_address(u(b,0x88ca),14)
 assert clw(u(b,0x88ce,2))==dict(rd=14,rs1=14,offset=36,width=4)
 assert fields(u(b,0x88d0))==dict(opcode=3,rd=14,funct3=5,rs1=14,imm=0)
 assert b[0x1ab44-0x8000:0x1ab46-0x8000]==bytes.fromhex('f1ff')
 assert gp_address(u(b,0x8fc8),10)
 assert cli(u(b,0x8fc4,2))==dict(rd=12,imm=16) and cli(u(b,0x8fc6,2))==dict(rd=11,imm=4)
 assert fields(u(b,0x8fb8))==dict(opcode=3,rd=15,funct3=2,rs1=8,imm=304)
 assert u(b,0x8e8c)==0x00040437 and u(b,0x8fcc,2)==0x9782
 h=u(b,0x8fbc);lo=u(b,0x8fc0)
 assert h&127==23 and (h>>7)&31==13 and fields(lo)==dict(opcode=19,rd=13,funct3=0,rs1=13,imm=-448)
 assert (0x8fbc+sx(h&0xfffff000,32)+i(lo))&0xffffffff==0x19dfc
 assert gp_address(u(b,0x87fc),15)
 assert fields(u(b,0x8800))==dict(opcode=3,rd=15,funct3=5,rs1=15,imm=42)
 assert fields(u(b,0x88dc))==dict(opcode=3,rd=15,funct3=5,rs1=3,imm=42)

def file_va(e,va,n):
 raw=e['raw'];off=struct.unpack_from('<I',raw,28)[0];sz,count=struct.unpack_from('<HH',raw,42)
 matches=[]
 for k in range(count):
  t,o,v,p,fs,ms,fl,al=struct.unpack_from('<8I',raw,off+k*sz)
  if t==1 and v<=va and va+n<=v+fs:matches.append(raw[o+va-v:o+va-v+n])
 assert len(matches)==1;return matches[0]

def derive():
 assert sha(RECEIPT.read_bytes())==RECEIPT_SHA and sha(READER.read_bytes())==READER_SHA
 j=load(RECEIPT);alloc=j['allocations'];assert j['passed'] and len(alloc)==651
 b=FW.read_bytes();assert len(b)==76800 and sha(b)==FW_SHA
 olddir=W/'apk-analysis/tsl9-ota-image-contract-2026-10-21/native-image-review'
 oldseal=load(olddir/'final-audit.json');assert oldseal['passed']
 for m in oldseal['members']:
  q=(olddir/m['path']).read_bytes();assert len(q)==m['bytes'] and sha(q)==m['sha256']
 old=load(olddir/'report.json');assert old['receipt_sha256']==RECEIPT_SHA
 elfreader=runpy.run_path(str(READER),run_name='sealed_ELF_reader_only')
 modes={};e=None;witness=None
 for mode,m in j['modes'].items():
  op=Path(m['integrated_object']);assert sha(op.read_bytes())==m['integrated_sha256']
  ee=elfreader['elf'](op);wp=op.parent/'ADDRESS-WITNESS-ONLY.elf';we=elfreader['elf'](wp)
  assert sha(wp.read_bytes())==m['numeric_witness_sha256'] and len(ee['relas'])==8107 and len(elfreader['und'](ee))==23
  nonram=0
  for n,a in alloc.items():
   if a['kind']=='RAM':continue
   s=we['byname'][n];v=a['originalVA'];assert s['address']==v and s['size']==a['bytes']
   assert s['data']==b[v-0x8000:v-0x8000+a['bytes']];nonram+=1
  modes[mode]=dict(object=meta(op),witness=meta(wp),RELA_count=8107,UND_count=23,source_exact_nonRAM_sections=nonram)
  if mode=='c':e,witness=ee,we
 assert modes['c']['object']['sha256']==modes['cpp']['object']['sha256']
 # Scan every admitted executable section at its original instruction boundaries.
 instructions={};gp_rows=[];gp_alias_seeds=[];count=0
 for n,a in alloc.items():
  if a['kind']!='code':continue
  p=a['originalVA'];end=p+a['bytes']
  while p<end:
   h=u(b,p,2);z=4 if h&3==3 else 2
   assert not(z==4 and h&31==31),'unsupported >32bit instruction encoding'
   assert p+z<=end
   row=dict(PC=p,section=n,bytes=z,raw_hex=b[p-0x8000:p-0x8000+z].hex());instructions[p]=row;count+=1
   if z==4:
    x=u(b,p);op=x&127;rs=(x>>15)&31
    im=sx(((x>>25)<<5)|((x>>7)&31),12) if op==35 else i(x)
    if rs==3 and op in (3,19,35) and -8<=im<=80:
     gp_rows.append(dict(**row,opcode=op,funct3=(x>>12)&7,offset=im,register=(x>>7)&31))
    if op==19 and (x>>12)&7==0 and rs==3 and i(x)==0:gp_alias_seeds.append(p)
   p+=z
 assert set(gp_alias_seeds)=={0x186c2,0x8fc8,0x87fc,0x88ca}
 assert not [r for r in gp_rows if r['opcode'] in (3,35) and r['offset'] in (12,28,36)]
 # Resolve actual HI RELA target using section-relative provider VA+value+addend.
 hi_hits=[];secidx={s['index']:s for s in e['sections']}
 for r in e['relas']:
  if r['type']!=23:continue
  s=r['symbol'];sc=secidx.get(s['section']);start=alloc[sc['name']]['originalVA'] if sc and sc['name'] in alloc else 0
  va=start+s['value']+r['addend']
  if 0x20004000<=va<0x20004040 or 0x1ab38<=va<0x1ab50:
   hi_hits.append(dict(PC=alloc[r['section']]['originalVA']+r['offset'],target=va,symbol=s['name'],addend=r['addend']))
 assert len(hi_hits)==1 and hi_hits[0]['PC']==0x186aa and hi_hits[0]['target']==0x20004000
 gate(b)
 mutants=[]
 for name,pc,n,value in [('pointer36_to42',0x1ab60+36,4,0x1ab42),('local_LHU_to_LW',0x88d0,4,u(b,0x88d0)^0x7000),
   ('record_offset28_not36',0x88ce,2,u(b,0x88ce,2)^0x1c00),('GP_alias_other_register',0x88ca,4,u(b,0x88ca)^0x80),
   ('literal_byte_changed',0x1ab44,2,u(b,0x1ab44,2)^1),('registration_count5',0x8fc6,2,u(b,0x8fc6,2)^4),
   ('resident_slot_changed',0x8fb8,4,u(b,0x8fb8)^0x400000),('handle_read_word_not_halfword',0x8800,4,u(b,0x8800)^0x7000)]:
  mb=bytearray(b);mb[pc-0x8000:pc-0x8000+n]=value.to_bytes(n,'little')
  try:gate(mb)
  except AssertionError:mutants.append(dict(case=name,PC=pc,rejected=True,gate='same raw operand/initializer/data gate, no whole-file hash'))
  else:raise AssertionError('mutant accepted '+name)
 contexts=[]
 for name,pc,n in [('resident_base',0x8e88,8),('table_registration',0x8fb8,22),('local_pointer_read_gate',0x888c,88),('RAM_handle_read',0x87fc,16)]:
  out=subprocess.run([R2,'-n','-q','-a','riscv','-b32','-m0x8000','-c',f'pDj {n} @ {pc:#x}','-c','q',str(FW)],capture_output=True,text=True,check=True,timeout=35)
  rows=json.loads(out.stdout);cursor=pc;keep=[]
  for r in rows:
   assert r['addr']==cursor and r['size']==len(bytes.fromhex(r['bytes'])) and r['opcode']!='invalid'
   assert bytes.fromhex(r['bytes'])==b[cursor-0x8000:cursor-0x8000+r['size']]
   assert cursor in instructions;cursor+=r['size'];keep.append({k:r[k] for k in ('addr','bytes','size','opcode','jump','fail') if k in r})
  assert cursor==pc+n;contexts.append(dict(name=name,originalVA=pc,bytes=n,sha256=sha(b[pc-0x8000:pc-0x8000+n]),instructions=keep))
 proposalva=0x1ab44;proposalbytes=b[proposalva-0x8000:proposalva-0x8000+2]
 overlap=[n for n,a in alloc.items() if a['kind']!='RAM' and a['originalVA']<proposalva+2 and proposalva<a['originalVA']+a['bytes']]
 assert not overlap
 witnesssections=[s['name'] for s in witness['sections'] if s['flags']&2 and s['type']!=8 and s['address']<proposalva+2 and proposalva<s['address']+s['size']]
 assert witnesssections==[] and file_va(witness,proposalva,2)==b'\0\0'
 init=b[0x1ab60-0x8000:0x1abe0-0x8000]
 return dict(schema='ID2966-initializer-local-consumer-bounded-review-v1',passed=True,
  sources=dict(firmware=meta(FW),receipt=meta(RECEIPT),ELF_reader=meta(READER),prior_image_review=meta(olddir/'report.json'),prior_image_seal=meta(olddir/'final-audit.json')),
  actual_modes=modes,initializer=dict(originalVA=0x1ab60,bytes=128,sha256=sha(init),destination=0x20004000,
   initial_pointer_words=[dict(initializer_offset=k,GP_slot_address=0x20004000+k,LE_u32=int.from_bytes(init[k:k+4],'little')) for k in (12,28,36)],
   copied_first64_bytes=init[:64].hex(),copy_proof_reused_not_reimplemented=True),
  code_scan=dict(admitted_code_instructions=count,instruction_boundary_digest=sha(enc(list(sorted(instructions.values(),key=lambda r:r['PC'])))),
   direct_GP_small_offset_rows=gp_rows,GP_zero_alias_seeds=sorted(gp_alias_seeds),actual_HI_materialization_hits=hi_hits,
   direct_GP_slot_12_28_36_reads_or_writes=[],scope='Admitted code instruction boundaries, direct GP operands plus four explicit GP-zero aliases, actual HI RELA resolution. Does not prove arbitrary RAM aliases/dynamic callbacks/resident writes absent.'),
  source_contexts=contexts,
  consumer_contracts=[
   dict(initializer_offset=12,initial_target=0x1ab38,local_target_read_proved=False,extent=None,
    observed_source_shape=dict(bytes=8,LE_words=[2,0x1ab40]),admitted_object=False,
    reason='Source shape resembles descriptor fields but no local target read/copy established. GP table escapes nominal slot40130; resident semantics/width not proved.'),
   dict(initializer_offset=28,initial_target=0x1ab42,local_target_read_proved=False,extent=None,
    observed_first_source_byte=28,admitted_object=False,
    reason='No local target read/copy established; RAM GP+42 local LHU is a distinct handle field, not address1AB42.'),
   dict(initializer_offset=36,initial_target=0x1ab44,local_target_read_proved=True,
    chain=[dict(PC=0x88ca,effect='a4=GP'),dict(PC=0x88ce,effect='a4=LE_u32[GP+36]'),dict(PC=0x88d0,effect='a4=zero_extend_LE_u16[a4]'),dict(PC=0x88d4,effect='compare a6 with a4; reject on unequal')],
    read_width=2,read_offsets=[0,1],loop=False,source_hex=proposalbytes.hex(),source_LE_u16=int.from_bytes(proposalbytes,'little'),
    condition='Original GP context and live RAM slotGP+36 still equals initializer value1AB44 at load88CE.',
    full_original_C_object_extent_proved=False,global_immutable_pointer_proved=False)],
  registration_escape=dict(PC=0x8fcc,nominal_indirect_slot=0x40130,a0='GP=20004000',a1=4,a2=16,a3=0x19dfc,
   interpretation='Original register relation only; candidate service/attribute labels not used as ABI evidence.',
   return_relation='After call, next code loads next resident slot; no local validation of table fields here.',
   table_is_live_RAM=True,arbitrary_resident_or_pointer_alias_writes_excluded=False),
  minimum_RO_storage_proposal=dict(originalVA=proposalva,end_exclusive=proposalva+2,bytes=2,alignment=1,
   raw_hex=proposalbytes.hex(),sha256=sha(proposalbytes),role='Observed conditional local u16 read storage; byte array may preserve exact LE representation.',
   new_canonical_provider_requested=False,canonical_UND_closure=False,original_C_type_or_same_object_proved=False,
   existing_allocations_overlap=overlap,current_witness_section_coverage=witnesssections,current_witness_PT_LOAD_bytes='0000',
   current_witness_LOAD_padding_is_original_source=False,expected_new_code_bytes=0,expected_new_RO_bytes=2,
   native_generated=False,copying_other_gap_bytes_authorized=False),
  actual_operand_negatives=mutants,
  unknowns=['1AB38 and1AB42 local read extents remain unknown; source descriptor/ASCII/adjacency alone is not a consumer proof.',
   'The RAM table escapes resident. Initializer identity does not prove current pointer values or immutable lifetime.',
   'No arbitrary alias analysis, resident callback ABI, complete GATT object/read extent, IRQ context or physical memory validity is proved.',
   'No native provider/BIN produced, no original or rebuilt target execution/emulation, network or hardware. All original23 canonical UND retained.'])

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args();j=derive();p=HERE/'report.json';data=enc(j)
 if args.check:
  assert p.read_bytes()==data
  seal=load(HERE/'seal.json');assert seal['passed']
  for m in seal['members']:
   bb=(HERE/m['path']).read_bytes();assert len(bb)==m['bytes'] and sha(bb)==m['sha256']
 else:
  assert not (HERE/'seal.json').exists(),'sealed scope cannot be overwritten';p.write_bytes(data)
 print(json.dumps(dict(passed=True,readonly=args.check,possible_RO_delta=2,other_pointer_extents='unknown',negative_count=len(j['actual_operand_negatives']))))
if __name__=='__main__':main()
