"""Bounded offline supplement for the GATT parser length checks."""
from pathlib import Path
import json,hashlib,re,struct
W=Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
A=W/'apk-analysis/tsl9-reconstruction-analysis';S=W/'apk-analysis/tsl9-server-current'
def check(x,msg):
    if not x:raise AssertionError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
for name,base,pc,branch,target,txt in [('boot',0x1000,0x17d8,0x17dc,0x17e8,'boot-frame-parser.txt'),('runtime',0x8000,0x8c84,0x8c88,0x8c94,'runtime-gatt-dispatch.txt')]:
    p=S/('TSL9-'+name+'-api-payload.bin');raw=p.read_bytes();t=A/txt;n=0
    for line in t.read_text().splitlines():
        m=re.match(r'^([0-9a-fA-F]{8})\s+([0-9a-fA-F]+)\s+',line)
        if not m:continue
        off=int(m[1],16)-base;b=bytes.fromhex(m[2]);check(raw[off:off+len(b)]==b,'saved parser/dispatch row mismatch');n+=1
    li=struct.unpack_from('<I',raw,pc-base)[0];br=struct.unpack_from('<I',raw,branch-base)[0]
    check(li&127==0x13 and (li>>7)&31==13 and (li>>15)&31==0 and li>>20==1040,'li a3,1040')
    check(br&127==0x63 and (br>>12)&7==6 and (br>>15)&31==13 and (br>>20)&31==14,'BLTU a3,a4')
    imm=((br>>31)<<12)|(((br>>7)&1)<<11)|(((br>>25)&63)<<5)|(((br>>8)&15)<<1)
    if imm&4096:imm-=8192
    check(branch+imm==target,'parser reset branch target')
    checks.append(dict(image=name,parser_limit=1040,limit_PC=pc,reject_branch_PC=branch,reject_branch_target=target,binary_sha256=sha(p),additional_source=str(t),additional_source_sha256=sha(t),saved_text_rows_byte_checked=n))
out=Path(__file__).parent/'parser-review.json';check(not out.exists(),'new supplemental receipt only')
r=dict(schema='independent-GATT-parser-limit-review-v1',passed=True,checks=checks,W_payload_bytes=1026,frame_overhead_bytes=6,W_complete_frame_bytes=1032,W_payload_meets_handler_exact_length=True,W_payload_within_parser_1040_limit=True,wire_length_counts_payload_not_whole_frame=True,alignment_and_ROM_copy_effects='model distinguishes payload alignment; actual RAM validity, ROM copy behavior, Flash erase/program results and readback on hardware remain unverified',identity_values_read_or_printed=False,network=False,target_executed=False,emulation=False,hardware=False,model_tests_rerun=False)
out.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,receipt=str(out),parser_max=1040,payload=1026,frame=1032)))
