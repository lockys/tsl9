"""Bounded offline RV32 instruction and direct-CFG evidence. Never executes firmware."""
from pathlib import Path
import hashlib,json,struct,subprocess
W=Path(__file__).resolve().parents[3]
OUT=Path(__file__).parent
R2=Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
FW=W/'apk-analysis/tsl9-version-download-2026-10-20/all-returned-options/ID-2966-V4.1.60/ID-2966-V4.1.60-decoded.bin'
OLD=W/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
BASE=0x8000; START=0x1874a; END=0x18834
def sha(b):return hashlib.sha256(b).hexdigest()
def sx(v,n):return v-(1<<n) if v>>(n-1) else v
def jal_target(v,pc):
    d=(v>>31)<<20|((v>>12)&255)<<12|((v>>20)&1)<<11|((v>>21)&1023)<<1
    return pc+sx(d,21)
def decode_control(b,pc):
    v=int.from_bytes(b,'little')
    if len(b)==4 and v&127==0x63:
        d=(v>>31)<<12|((v>>7)&1)<<11|((v>>25)&63)<<5|((v>>8)&15)<<1
        f=v>>12&7
        return dict(kind={0:'beq',1:'bne',4:'blt',5:'bge',6:'bltu',7:'bgeu'}[f],rs1=v>>15&31,rs2=v>>20&31,target=pc+sx(d,13),relocation='R_RISCV_BRANCH (16)')
    if len(b)==4 and v&127==0x6f:
        return dict(kind='jal',rd=v>>7&31,target=jal_target(v,pc),relocation='R_RISCV_JAL (17)')
    if len(b)==4 and v&127==0x67:return dict(kind='jalr',rd=v>>7&31,rs1=v>>15&31,imm=sx(v>>20,12))
    if len(b)==2 and v&3==1 and v>>13 in (6,7):
        d=((v>>12)&1)<<8|((v>>10)&3)<<3|((v>>5)&3)<<6|((v>>3)&3)<<1|((v>>2)&1)<<5
        return dict(kind='c.beqz' if v>>13==6 else 'c.bnez',rs1=8+(v>>7&7),target=pc+sx(d,9),relocation='R_RISCV_RVC_BRANCH (44)')
    if len(b)==2 and v&3==1 and v>>13 in (1,5):
        d=((v>>12)&1)<<11|((v>>11)&1)<<4|((v>>9)&3)<<8|((v>>8)&1)<<10|((v>>7)&1)<<6|((v>>6)&1)<<7|((v>>3)&7)<<1|((v>>2)&1)<<5
        return dict(kind='c.jal' if v>>13==1 else 'c.j',rd=1 if v>>13==1 else 0,target=pc+sx(d,12),relocation='R_RISCV_RVC_JUMP (45)')
    if len(b)==2 and v&0xf07f==0x8002:
        return dict(kind='c.jr',rs1=v>>7&31,return_via_ra=(v>>7&31)==1)
    if len(b)==2 and v&0xf07f==0x9002:return dict(kind='c.jalr',rs1=v>>7&31)
    return None
raw=FW.read_bytes(); old=OLD.read_bytes()
assert sha(raw)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
assert sha(old)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc'
blob=raw[START-BASE:END-BASE]; assert len(blob)==234
args=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c',f'e scr.color=0; pDj {len(blob)} @ {hex(START)}; q',str(FW)]
proc=subprocess.run(args,capture_output=True,check=True)
decoded=json.loads(proc.stdout.decode()); (OUT/'r2-instructions.json').write_text(json.dumps(decoded,indent=2)+'\n')
textproc=subprocess.run([str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; pD 254 @ 0x1874A; q',str(FW)],capture_output=True,check=True)
(OUT/'r2-disassembly.txt').write_bytes(textproc.stdout)
rows=[]; controls=[]; pos=START
for op in decoded:
    assert op['addr']==pos
    f=pos-BASE; half=int.from_bytes(raw[f:f+2],'little'); width=4 if half&3==3 else 2
    assert width==op['size'] and width in (2,4)
    b=raw[f:f+width]; assert b.hex()==op['bytes']
    row=dict(VA=pos,file_offset=f,offset=pos-START,size=width,bytes=b.hex(),disassembly=op['disasm'])
    c=decode_control(b,pos)
    if c:
        row['control']=c; controls.append(dict(VA=pos,offset=pos-START,bytes=b.hex(),**c))
    rows.append(row); pos+=width
assert pos==END
direct=[r for r in controls if 'target' in r]
assert [(r['VA'],r['target']) for r in direct]==[(0x187b0,0x187b8),(0x187b4,0x187a2),(0x187c2,0x18830),(0x187ce,0x1882c),(0x1880c,0x18806),(0x18828,0x18824),(0x18832,0x187ca)]
assert len(controls)==8 and controls[-2]['VA']==0x1882e and controls[-2]['kind']=='c.jr' and controls[-2]['return_via_ra']
boundaries={r['VA'] for r in rows};assert all(START<=r['target']<END and r['target'] in boundaries for r in direct)
# Exact original startup JAL (already established reset entry); avoid guessing old helper location.
old_call_pc=0x183fe+118; old_call=struct.unpack_from('<I',old,old_call_pc-BASE)[0]
assert old_call&0xfff==0xef
old_start=jal_target(old_call,old_call_pc); old_chunk=old[old_start-BASE:old_start-BASE+len(blob)]
mmio={0:[0x1874e,0x1875a,0x18766,0x18770,0x18772,0x1877c,0x18794,0x1879a,0x187a2,0x187bc,0x187fc,0x18804,0x18806],4:[0x1875c,0x18764,0x1877e,0x18788,0x187d6,0x187de,0x187e0,0x187e2,0x187e4,0x187ea,0x187ec,0x187f0,0x187f2,0x187fa,0x18810,0x18818,0x1881a,0x18820,0x18824],8:[0x1878e]}
byva={r['VA']:r for r in rows}
mmio_rows=[]
for offset,vas in mmio.items():
    for va in vas:
        r=byva[va];assert r['disassembly'].startswith(('lw ','sw '))
        mmio_rows.append(dict(**r,numeric_address=0x40021000+offset,physical_semantics_proved=False))
report=dict(schema='independent-ID2966-clock-static-evidence-v1',passed=True,source_path=str(FW),source_sha256=sha(raw),source_bytes=len(raw),model_base=BASE,range_start=START,range_end_exclusive=END,file_offset_start=START-BASE,file_offset_end_exclusive=END-BASE,function_bytes=len(blob),function_sha256=sha(blob),function_hex=blob.hex(),instruction_count=len(rows),width_counts={str(n):sum(r['size']==n for r in rows) for n in (2,4)},instruction_partition=rows,control_flow=controls,all_direct_targets_internal_and_aligned=True,external_direct_calls=[],indirect_calls=[],indirect_return_only='0x1882E: c.jr ra',cold_tail='0x18830 sw zero,12(sp); 0x18832 c.j 0x187CA; belongs to same function',next_start='0x18834 begins distinct entry and is not covered by this function',MMIO_numeric_base=0x40021000,MMIO_accesses=sorted(mmio_rows,key=lambda r:r['VA']),old_comparison=dict(source_sha256=sha(old),reset_call_VA=old_call_pc,reset_call_bytes=old_call.to_bytes(4,'little').hex(),derived_clock_VA=old_start,same_length_slice_sha256=sha(old_chunk),byte_identical=old_chunk==blob,scope='Exact 234B comparison, not whole-firmware equivalence'),tool=dict(path=str(R2),sha256=sha(R2.read_bytes()),command=args),limits=['Model VA is based on previously established source address model, not proof of physical mapping','MMIO constants/masks and polling are preserved; peripheral identity, clock frequency, timeout timing and hardware effects are unknown','Instruction partition and CFG show no external call, but not proof of hardware success or full firmware closure','No source/D mutation, target execution, emulation, hardware or network'],target_execution=False,emulation=False,network=False)
(OUT/'review.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('function_sha256','instruction_count','width_counts','old_comparison')},indent=2))
