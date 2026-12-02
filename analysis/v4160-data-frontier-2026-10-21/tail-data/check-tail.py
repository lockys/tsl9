"""Original tail literal identity and unguarded-table domains; static only."""
import argparse
import hashlib
import json
import runpy
import struct
import subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
W=HERE.parents[2]
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
R=W/'experiments/tsl9-v4160-startup/build/version-literal-extension-e18f9d93ea074c468930b7192aeeb65d/verification.json'
R2=Path(r'C:\Users\locky\Tools\radare2\bin\r2.exe')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def need(ok,msg):
    if not ok:raise AssertionError(msg)

def derive():
    need(sha(FW)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','Original firmware identity')
    need(sha(R)=='c90df8154b0b7bb514693128ac1a1968de54382c7cff40b675feddd5422780bf','Current641 identity')
    raw=FW.read_bytes(); report=json.loads(R.read_bytes())
    ELF=runpy.run_path(str(W/'experiments/tsl9-v4160-startup/verify.py'))['ELF']
    e=ELF(Path(report['modes']['c']['integrated_object']))
    sx=lambda n,b:n-(1<<b) if n&(1<<(b-1)) else n
    word=lambda pc:int.from_bytes(raw[pc-0x8000:pc-0x8000+4],'little')
    def critical(changes=None):
        changes=changes or {}; get=lambda pc:changes.get(pc,word(pc))
        hi,lo=get(0x131aa),get(0x131ae)
        need(hi&127==0x17 and (hi>>7)&31==11 and lo&0x707f==0x13 and
             (lo>>7)&31==11 and (lo>>15)&31==11 and
             (0x131aa+sx(hi&0xfffff000,32)+sx(lo>>20,12))&0xffffffff==0x1a69c,'Original a1 literal materialization')
        # Compressed LI a2=4; raw operand, not a presumed library prototype.
        need(raw[0x131a8-0x8000:0x131aa-0x8000]==bytes.fromhex('1146'),'Original requested a2=4')
        need(raw[0x131b4-0x8000:0x131b6-0x8000]==bytes.fromhex('8297'),'Original opaque indirect call')
    critical()
    literal=raw[0x1a69c-0x8000:0x1a6a1-0x8000]
    need(literal==b'1234\0','Original bounded ASCII+NUL literal5')
    need(not any(s['originalVA']<0x1a6a1 and 0x1a69c<s['originalVA']+s['bytes'] for s in report['allocations'].values()),'New literal has no existing allocation')
    name='__tsl9v4160_address_1a69c'; sym=e.symbol[name]
    need((sym['index'],sym['bind'],sym['type'],sym['size'],sym['value'])==(0,1,0,0,0),'Current literal is real UND')
    refs=[r for r in e.relocations if r['target']==name]
    need(len(refs)==1 and refs[0]['type']==23 and refs[0]['addend']==0 and
         report['allocations'][refs[0]['section']]['originalVA']+refs[0]['offset']==0x131aa,'Actual sole canonical HI')
    own=[r for r in e.relocations if r['section']==refs[0]['section'] and r['offset']==refs[0]['offset']+4 and r['type']==24]
    need(len(own)==1 and e.symbols[own[0]['symbol_index']]['index']==e.byname[refs[0]['section']]['index'] and
         e.symbols[own[0]['symbol_index']]['value']+own[0]['addend']==refs[0]['offset'],'Actual own LOW anchor')
    negative=[]
    for tag,pc,value in [('wrong_HI_register',0x131aa,word(0x131aa)^(1<<7)),('wrong_LOW_target',0x131ae,word(0x131ae)^(1<<20))]:
        try:critical({pc:value})
        except AssertionError as err:reason=str(err)
        else:raise AssertionError('Accepted raw materialization mutation')
        negative.append(dict(case=tag,PC=pc,rejected=True,reason=reason))
    contexts=[]
    for start,size in [(0x1316a,0x4c),(0x17832,0x3c),(0xa146,0x16)]:
        proc=subprocess.run([str(R2),'-q','-a','riscv','-b','32','-m','0x8000','-e','scr.color=0','-c',f'pDj {size} @ {start}; q',str(FW)],capture_output=True,timeout=30,check=False)
        need(proc.returncode==0,'Static disassembly result')
        rows=json.loads(proc.stdout); pc=start
        for row in rows:
            need(row['addr']==pc and row['bytes']==raw[pc-0x8000:pc-0x8000+row['size']].hex() and row['type']!='ill',f'Exact instruction source partition {start:X}/{pc:X}/{row["addr"]:X}')
            pc+=row['size']
        need(pc==start+size,'Exact context end')
        contexts.append(dict(VA=start,bytes=size,instructions=[dict(PC=r['addr'],raw_hex=r['bytes'],disassembly=r['opcode']) for r in rows]))
    # Bound the first sample only: a later modulo store is not a dominating guard.
    need(word(0x17832)&0x707f==0x4003 and (word(0x17832)>>15)&31==3 and word(0x17832)>>20==370,'First table index is fresh GP+370 U8')
    need(word(0xa146)&0x707f==0x4003 and (word(0xa146)>>15)&31==3 and word(0xa146)>>20==176,'Second table index is fresh GP+176 U8')
    for pc,rd,rs,shift in [(0x17836,12,15,2),(0xa14a,14,15,1)]:
        op=word(pc)
        need(op&0x707f==0x1013 and (op>>7)&31==rd and (op>>15)&31==rs and op>>20==shift,'Original index scale')
    for pc,rd,address in [(0x1783a,13,0x1aae8),(0xa14e,15,0x1ab48)]:
        hi,lo=word(pc),word(pc+4)
        need(hi&127==0x17 and (hi>>7)&31==rd and lo&0x707f==0x13 and
             (lo>>7)&31==rd and (lo>>15)&31==rd and
             (pc+sx(hi&0xfffff000,32)+sx(lo>>20,12))&0xffffffff==address,'Original table base')
    need(word(0x17842)&0xffff==0x96b2 and raw[0x17844-0x8000:0x17846-0x8000]==bytes.fromhex('9442'),'Original first table ADD and LW')
    need(raw[0xa156-0x8000:0xa158-0x8000]==bytes.fromhex('ba97') and
         word(0xa158)&0x707f==0x5003 and (word(0xa158)>>7)&31==15 and (word(0xa158)>>15)&31==15 and word(0xa158)>>20==0,'Original second table ADD and LHU')
    tables=[]
    for symbol,base,stride,width,readpc in [
        ('__tsl9v4160_address_1aae8',0x1aae8,4,4,0x17844),
        ('__tsl9v4160_address_1ab48',0x1ab48,2,2,0xa158)]:
        end=base+256*stride
        need(end>0x1ac00,'Actual entry-domain exceeds captured source')
        tables.append(dict(name=symbol,index_domain=list(range(256)),read_PC=readpc,
                           base=base,stride=stride,read_bytes=width,
                           first_sample_end_exclusive=end,source_end_exclusive=0x1ac00,
                           missing_source_bytes=end-0x1ac00,proposed_provider=False,
                           limit='First index not locally bounded. No global initialization/no-mutation invariant proved here.'))
    return dict(schema='ID2966-tail-data-role-proof-v1',passed=True,
                source=dict(path=str(FW),sha256=sha(FW)),current_receipt_sha256=sha(R),
                proposed_literal=dict(name=name,originalVA=0x1a69c,bytes=5,raw_hex=literal.hex(),
                  sha256=hashlib.sha256(literal).hexdigest(),representation='new NUL-terminated ASCII storage5',
                  caller_requested_a2=4,HI_PC=0x131aa,LOW_PC=0x131ae,call_PC=0x131b4,
                  literal_argument='a1',opaque_slot_address=0x4004c,
                  original_C_object_extent_proved=False,callee_read_extent_proved=False,
                  role='Finite literal data identity only; no assertion of purpose or resident ABI'),
                open_tables=tables,source_contexts=contexts,raw_negative_fixtures=negative,
                target_executed=False,emulation=False,network=False,hardware=False,
                native_modified=False,OTA_ready=False)

def main():
    p=argparse.ArgumentParser(); m=p.add_mutually_exclusive_group(required=True)
    m.add_argument('--write',action='store_true'); m.add_argument('--check',action='store_true'); args=p.parse_args()
    result=derive(); data=(json.dumps(result,indent=2)+'\n').encode(); target=HERE/'review.json'
    if args.write:
        with target.open('xb') as f:f.write(data)
    else:need(target.read_bytes()==data,'Byte-exact readonly proof replay')
    print(json.dumps(dict(passed=True,mode='write' if args.write else 'check',literal_bytes=5,open_tables=2,sha256=hashlib.sha256(data).hexdigest())))

if __name__=='__main__':main()
