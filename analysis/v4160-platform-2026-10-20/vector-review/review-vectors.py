"""Independent immutable ID2966 vector / bounded IRQ CFG review.
Only host parsing and read-only r2 disassembly; no target execution/emulation.
"""
from pathlib import Path
import collections,hashlib,json,struct,subprocess

A=Path(r'C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea/apk-analysis')
P=A/'tsl9-version-download-2026-10-20/all-returned-options/ID-2966-V4.1.60/ID-2966-V4.1.60-decoded.bin'
D=Path(r'C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-v4160-startup')
OUT=Path(__file__).resolve().parent
R2=Path(r'C:/Users/locky/Tools/radare2/bin/r2.exe')
BASE=0x8000
B=P.read_bytes()
SHA=lambda b:hashlib.sha256(b).hexdigest()
assert len(B)==76800 and SHA(B)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
S=lambda value,bits:value-(1<<bits) if value&(1<<(bits-1)) else value


def capture(start,end):
 data=B[start-BASE:end-BASE];assert len(data)==end-start
 return dict(original_va=start,end_exclusive=end,file_offset=start-BASE,bytes=len(data),sha256=SHA(data),raw_hex=data.hex())


def cj(h):
 return S(((h>>12)&1)<<11|((h>>11)&1)<<4|((h>>9)&3)<<8|((h>>8)&1)<<10|((h>>7)&1)<<6|((h>>6)&1)<<7|((h>>3)&7)<<1|((h>>2)&1)<<5,12)


def flow(pc):
 off=pc-BASE;h=struct.unpack_from('<H',B,off)[0];size=4 if h&3==3 else 2
 raw=B[off:off+size];nxt=pc+size;kind='linear';edges=[nxt];call=None
 if h==0 or (size==4 and h&31==31):return size,'unsupported_or_invalid',[],None
 if size==4:
  w=struct.unpack_from('<I',B,off)[0];op=w&127;rd=(w>>7)&31;rs1=(w>>15)&31
  if w==0x30200073:kind='mret';edges=[]
  elif w in [0x00100073,0x00000073]:kind='exception_instruction';edges=[]
  elif op==0x6f:
   delta=S(((w>>31)&1)<<20|((w>>21)&1023)<<1|((w>>20)&1)<<11|((w>>12)&255)<<12,21);target=pc+delta
   if rd==0:kind='direct_jump';edges=[target]
   else:kind='direct_call';call=dict(target=target,link_register=rd,return_address=nxt)
  elif op==0x63:
   delta=S(((w>>31)&1)<<12|((w>>25)&63)<<5|((w>>8)&15)<<1|((w>>7)&1)<<11,13);kind='conditional_branch';edges=[pc+delta,nxt]
  elif op==0x67:
   if rd==0:kind='return' if rs1==1 and w>>20==0 else 'indirect_tail';edges=[]
   else:kind='indirect_call';call=dict(register=rs1,displacement=S(w>>20,12),link_register=rd,return_address=nxt)
 else:
  q=h&3;f3=h>>13
  if q==1 and f3 in [1,5]:
   target=pc+cj(h)
   if f3==5:kind='direct_jump';edges=[target]
   else:kind='direct_call';call=dict(target=target,link_register=1,return_address=nxt)
  elif q==1 and f3 in [6,7]:
   delta=S(((h>>12)&1)<<8|((h>>10)&3)<<3|((h>>5)&3)<<6|((h>>3)&3)<<1|((h>>2)&1)<<5,9);kind='conditional_branch';edges=[pc+delta,nxt]
  elif q==2 and f3==4 and ((h>>2)&31)==0:
   rs1=(h>>7)&31
   if (h>>12)&1:
    if rs1:kind='indirect_call';call=dict(register=rs1,link_register=1,return_address=nxt)
    else:kind='exception_instruction';edges=[]
   else:kind='return' if rs1==1 else 'indirect_tail';edges=[]
 return size,kind,edges,call


def graph(entry):
 seen={};todo=[entry];external=[];calls=[]
 while todo:
  pc=todo.pop()
  if pc in seen:continue
  if not entry<=pc<entry+4096:external.append(pc);continue
  assert len(seen)<2048
  size,kind,edges,call=flow(pc)
  seen[pc]=dict(va=pc,bytes=size,raw_hex=B[pc-BASE:pc-BASE+size].hex(),flow=kind,successors=edges)
  if call:calls.append(dict(site=pc,**call))
  todo.extend(edges)
 # Cross-check actual instruction bytes/lengths and readable mnemonics against
 # the existing read-only disassembler. Never uses its automatic function size.
 result=subprocess.run([str(R2),'-n','-q','-a','riscv','-b','32','-m','0x8000','-c',f'pdj 1800 @ {entry}','-c','q',str(P)],capture_output=True,text=True,encoding='utf-8',check=True)
 linear={i['addr']:i for i in json.loads(result.stdout)}
 for pc,row in seen.items():
  assert pc in linear and linear[pc]['size']==row['bytes'] and linear[pc]['bytes']==row['raw_hex']
  row['disassembly']=linear[pc]['opcode']
 for pc,row in seen.items():
  for covered in range(pc+2,pc+row['bytes'],2):assert covered not in seen,'Instruction overlap'
 start,end=min(seen),max(pc+row['bytes'] for pc,row in seen.items())
 occupied={n for pc,row in seen.items() for n in range(pc,pc+row['bytes'])}
 return dict(entry=entry,reachable_instruction_count=len(seen),captured_extent=capture(start,end),
   reachable_bytes=len(occupied),unvisited_bytes_within_extent=(end-start)-len(occupied),
   mret_sites=sorted(pc for pc,row in seen.items() if row['flow']=='mret'),
   other_terminals=[dict(va=pc,flow=row['flow']) for pc,row in seen.items() if not row['successors'] and row['flow']!='mret'],
   direct_edges_outside_bound=sorted(set(external)),calls=calls,instructions=[seen[pc] for pc in sorted(seen)],
   call_return_assumption='Callee return assumed only to identify caller continuation; callee implementation, no-return behavior and IRQ ABI are not proved')


def main():
 words=[struct.unpack_from('<I',B,off)[0] for off in range(0x38,0x180,4)]
 assert len(words)==82 and words[0]==BASE and words[2]==0x18738 and words[69]==0x186a8 and words[70:]==[0]*12
 assert B[0x18638-BASE:0x186aa-BASE]==b'\x01\xa0'*57
 assert B[0x18734-BASE:0x1874a-BASE]==bytes.fromhex('730020307300203001a0b7070020dc43829773002030')
 assert struct.unpack_from('<I',B,0x18710-BASE)[0]==0xffff0297
 assert struct.unpack_from('<I',B,0x18714-BASE)[0]==0x92828293
 computed_vector=0x18710+S(0xffff0000,32)+S(0x928,12);assert computed_vector==0x8038
 assert struct.unpack_from('<I',B,0x18718-BASE)[0]==0x0032e293 and struct.unpack_from('<I',B,0x1871c-BASE)[0]==0x30529073
 handlers={entry:graph(entry) for entry in [0x8448,0x8498,0x979e,0x12c24,0x16fb6,0x19bd4]}
 classes=collections.Counter();table=[]
 for i,value in enumerate(words):
  if value==0:kind='literal_zero';symbol=None;addend=None
  elif 0x18638<=value<0x186aa:kind='independent_self_loop';symbol='tsl9v4160_vector_loop_pool';addend=value-0x18638
  elif value in handlers:kind='external_handler_body';symbol='__tsl9v4160_handler_'+format(value,'x');addend=0
  elif value==0x8000:kind='image_entry';symbol='__tsl9v4160_image_entry';addend=0
  elif value==0x18738:kind='mret_stub';symbol='tsl9v4160_vector_mret_18738';addend=0
  elif value==0x1873c:kind='default_self_loop';symbol='tsl9v4160_default_loop_1873c';addend=0
  elif value==0x1873e:kind='RAM4_callback_wrapper';symbol='tsl9v4160_ram4_wrapper_1873e';addend=0
  else:raise AssertionError(hex(value))
  classes[kind]+=1
  table.append(dict(captured_word_index=i,slot_va=0x8038+i*4,file_offset=0x38+i*4,original_word=value,raw_hex=struct.pack('<I',value).hex(),classification=kind,
    planned_relocation=None if value==0 else dict(type='R_RISCV_32',symbol=symbol,addend=addend),logical_IRQ_name='unknown'))
 referenced={v for v in words if 0x18638<=v<0x186aa}
 stubpool=[dict(**capture(va,va+2),target=va,referenced_by_slots=[i for i,v in enumerate(words) if v==va]) for va in range(0x18638,0x186aa,2)]
 # This checker deliberately emits a finite captured view, never a hardware
 # vector-count declaration or a native component that silently chooses 70/82.
 report=dict(schema='ID2966-independent-vector-IRQ-capture-v1',source=dict(path=str(P),bytes=len(B),sha256=SHA(B)),
   startup_sources={name:SHA((D/name).read_bytes()) for name in ['src/startup.c','src/startup.h','evidence/startup-evidence.json']},
   disassembler=dict(path=str(R2),sha256=SHA(R2.read_bytes()),mode='read-only raw RV32; model base 0x8000'),
   vector_base_witness=dict(**capture(0x18710,0x18720),derived_address=computed_vector,low_mode_bits=3,mtvec_written_value=0x803b),
   image_entry_witness=dict(**capture(0x8000,0x8004),flow=flow(0x8000)[1],target=flow(0x8000)[2][0]),
   finite_captured_view=dict(**capture(0x8038,0x8180),word_count=82,nonzero_words=sum(v!=0 for v in words),zero_words=words.count(0),last_nonzero_index=69,
       nonzero_reaching_prefix_bytes=280,trailing_zero_bytes=48,trailing_zero_start=0x8150,next_code_witness=capture(0x8180,0x8190),
       logical_table_size_proved=False,logical_IRQ_count_proved=False,upper_boundary_status='70 words reach last nonzero slot; remaining12 zeros before code may be reserved vectors, alignment or other zero carrier.82 words are an exact bounded captured view only.'),
   classes=dict(classes),table=table,loop_pool=dict(**capture(0x18638,0x186aa),independent_two_byte_loops=57,referenced_loops=len(referenced),unreferenced_loops=[s['original_va'] for s in stubpool if not s['referenced_by_slots']],stubs=stubpool),
   local_stubs=[dict(**capture(0x18734,0x18738),meaning='standalone MRET after reset tail-JAL; not part of original138B reset; incoming provenance unresolved'),
    dict(**capture(0x18738,0x1873c),meaning='vector slot2 standalone MRET'),
    dict(**capture(0x1873c,0x1873e),meaning='slot3 C.J to self; no normal return'),
    dict(**capture(0x1873e,0x1874a),meaning='LUI a5,0x20000; LW a5,4(a5); C.JALR a5 at18744 links RA=18746; MRET at18746. Callback returns normally to MRET.',RAM_callback_pointer_address=0x20000004,callback_target='unknown',return_link=0x18746)],
   handlers=list(handlers.values()),relocation_plan=dict(nonzero_word_R32_count=sum(v!=0 for v in words),literal_zero_count=words.count(0),preserve_all_82_captured_words=True,
     loop_pool_single_allocation=True,shared_8448_target_single_allocation=True,
     RAM4_address_binding='Preserve4-byte LUI plus2-byte C.LW. If symbolic, use R_RISCV_HI20 on LUI against aligned address-only page base0x20000000, retain C.LW offset4 and assert base low12 bits zero. Do NOT apply R_RISCV_LO12_I to the16-bit C.LW. This does not provide pointer contents/callback body; arbitrary RAM-page relocation is not proved.',
     required_unimplemented_handler_symbols=['__tsl9v4160_handler_'+format(v,'x') for v in handlers],
     do_not_use='No guessed SDK IRQ names, dummy callbacks, anonymous zeros to hide dependencies, or compiler interrupt ABI substitution.'),
   IRQ_ABI_proved=False,actual_dispatch_extent_proved=False,physical_mtvec_mode_proved=False,target_ready=False,ota_verified=False,network=False,target_executed=False,emulation=False,hardware=False)
 (OUT/'vector-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(dict(captured_words=82,nonzero_words=sum(v!=0 for v in words),last_nonzero_slot=69,logical_extent_proved=False,self_loops=57,referenced_loops=len(referenced),handler_extents=[(hex(v['entry']),v['captured_extent']['bytes'],[hex(a) for a in v['mret_sites']]) for v in handlers.values()]),ensure_ascii=False))


if __name__=='__main__':main()
