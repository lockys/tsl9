"""Static instruction-width/control-flow evidence, no target execution."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parent;WORK=ROOT.parents[1]
BIN=WORK/'apk-analysis/tsl9-version-download-2026-10-20/all-returned-options/ID-2966-V4.1.60/ID-2966-V4.1.60-decoded.bin'
raw=BIN.read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest()
if len(raw)!=76800 or sha(raw)!='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667':raise ValueError('Source identity')
sx=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
start,end=0x1874a,0x18834;body=raw[start-0x8000:end-0x8000];rows=[];control=[];p=0
while p<len(body):
    h=int.from_bytes(body[p:p+2],'little');n=4 if h&3==3 else 2
    if p+n>len(body):raise ValueError('Split instruction')
    w=int.from_bytes(body[p:p+n],'little');kind=None;target=None
    if n==4 and w&127==0x63:
        kind='BRANCH';delta=sx(((w>>31)<<12)|(((w>>7)&1)<<11)|(((w>>25)&63)<<5)|(((w>>8)&15)<<1),13);target=start+p+delta
    elif n==2 and h&3==1 and h>>13 in (6,7):
        kind='RVC_BRANCH';delta=sx((((h>>12)&1)<<8)|(((h>>10)&3)<<3)|(((h>>5)&3)<<6)|(((h>>3)&3)<<1)|(((h>>2)&1)<<5),9);target=start+p+delta
    elif n==2 and h&3==1 and h>>13==5:
        kind='RVC_JUMP';delta=sx((((h>>12)&1)<<11)|(((h>>11)&1)<<4)|(((h>>9)&3)<<8)|(((h>>8)&1)<<10)|(((h>>7)&1)<<6)|(((h>>6)&1)<<7)|(((h>>3)&7)<<1)|(((h>>2)&1)<<5),12);target=start+p+delta
    elif (n==4 and w&127 in (0x6f,0x67)) or (n==2 and h&3==1 and h>>13==1):
        raise ValueError('Unexpected direct/indirect call')
    elif n==2 and h&0xf07f==0x8002:
        if h!=0x8082:raise ValueError('Unexpected register jump')
        kind='RETURN'
    row=dict(offset=p,model_VA=hex(start+p),bytes=n,hex=body[p:p+n].hex())
    if kind:
        row.update(control=kind,target_model_VA=hex(target) if target is not None else None)
        control.append(row.copy())
        if target is not None and not(start<=target<end):raise ValueError('External branch')
    rows.append(row);p+=n
expected={0x187b0:0x187b8,0x187b4:0x187a2,0x187c2:0x18830,0x187ce:0x1882c,0x1880c:0x18806,0x18828:0x18824,0x18832:0x187ca}
if {int(r['model_VA'],16):int(r['target_model_VA'],16) for r in control if r['control']!='RETURN'}!=expected:raise ValueError('Control-flow cohort')
if [r['model_VA'] for r in control if r['control']=='RETURN']!=['0x1882e']:raise ValueError('Return site')
report=dict(schema='ID2966-native-clock-static-evidence-v1',firmware_path=str(BIN),firmware_sha256=sha(raw),model_base='0x8000',start=hex(start),end_exclusive=hex(end),bytes=len(body),sha256=sha(body),raw_hex=body.hex(),instruction_count=len(rows),instructions=rows,control=control,external_calls_observed=0,MMIO_numeric_base='0x40021000',MMIO_offsets=[0,4,8],physical_clock_model_proved=False,hardware=False,target_executed=False,emulation=False,network=False)
(ROOT/'clock-evidence.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
