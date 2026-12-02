"""Read-only cross-version raw-byte evidence; no target code execution/emulation."""
from pathlib import Path
import hashlib,json,struct
W=Path('C:/Users/locky/Documents/Codex/2026-10-13/rea-https-github-com-morluto-rea')
ROOT=W/'apk-analysis/tsl9-version-download-2026-10-20/all-returned-options'
RECEIPT=ROOT/'receipt.json';OLD=W/'apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin'
MODEL=Path('C:/Users/locky/Documents/projects/re-tsl9/experiments/tsl9-contract-model/src/dnd_actions.c')
OUT=Path(__file__).parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(x,msg):
    if not x:raise AssertionError(msg)
def sx(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
def jal_target(w,pc):
    check(w&127==0x6f and (w>>7)&31==0,'entry JAL x0')
    d=((w>>31)<<20)|(((w>>12)&255)<<12)|(((w>>20)&1)<<11)|(((w>>21)&1023)<<1)
    return (pc+sx(d,21))&0xffffffff
old=OLD.read_bytes();pattern=old[0x214:0x23e]
check(len(pattern)==42 and sha(OLD)=='32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc','baseline source')
disasm=[
 (0,'93874105','addi a5,gp,84'),(4,'9c43','lw a5,0(a5)'),(6,'03c74700','lbu a4,4(a5)'),(10,'8147','li a5,0'),
 (12,'218b','andi a4,a4,8'),(14,'01ef','bnez a4,routine+0x26'),(16,'0947','li a4,2'),(18,'8147','li a5,0'),
 (20,'6369a700','bltu a4,a0,routine+0x26'),(24,'9387010c','addi a5,gp,192'),(28,'aa97','add a5,a5,a0'),
 (30,'83c71700','lbu a5,1(a5)'),(34,'93b73700','sltiu a5,a5,3'),(38,'3e85','mv a0,a5'),(40,'8280','ret')]
check(b''.join(bytes.fromhex(x[1]) for x in disasm)==pattern,'complete disassembly byte partition')
rows=[]
receipt=json.loads(RECEIPT.read_text(encoding='utf-8-sig'))
for image in receipt['images']:
    candidates=[(n,r) for n,r in image['files'].items() if n.endswith('-decoded.bin')]
    check(len(candidates)==1,'one decoded image per record');name,record=candidates[0]
    path=ROOT/image['directory']/name;raw=path.read_bytes()
    check(len(raw)==record['bytes'] and sha(path)==record['sha256'],'each input pinned size/hash')
    check(raw[:4]!=b'\x7fELF' and raw[:2]!=b'MZ','raw noncontainer image')
    base=0x1000 if len(raw)==12288 else 0x8000
    target=jal_target(struct.unpack_from('<I',raw)[0],base);offset=target-base
    check(0<=offset<len(raw)-8,'entry target lies in source span')
    a,b=struct.unpack_from('<II',raw,offset);gp=None
    if a&127==0x17 and (a>>7)&31==3 and b&127==0x13 and (b>>7)&31==3 and (b>>15)&31==3 and (b>>12)&7==0:
        gp=(target+sx(a&0xfffff000,32)+sx(b>>20,12))&0xffffffff
    hits=[];p=raw.find(pattern)
    while p>=0:hits.append(p);p=raw.find(pattern,p+1)
    check(len(hits)<=1,'pattern uniqueness in each source')
    row=dict(FirmwareID=image['FirmwareID'],server_version_label=image['server_version_label'],source=str(path),source_bytes=len(raw),source_sha256=sha(path),model_base=hex(base),format='raw image consistent with RV32IMAC, anchored by JAL entry plus matching known code where available; not proof of physical MCU',entry_JAL_x0_target=hex(target),entry_target_first_GP_pair_value=hex(gp) if gp is not None else None,format_base_status='existing 0x8000 Runtime /0x1000 BOOT analysis models; no physical mapping proved',exact_predicate_matches=len(hits))
    if hits:
        row.update(predicate_offset=hits[0],predicate_model_VA=hex(base+hits[0]),predicate_end_exclusive_offset=hits[0]+42,predicate_bytes=42,predicate_sha256=hashlib.sha256(raw[hits[0]:hits[0]+42]).hexdigest(),predicate_hex=raw[hits[0]:hits[0]+42].hex(),matching_scope='only this complete42-byte routine',config_pointer_slot=hex(gp+84) if gp is not None else 'GP+84',config_byte='(*config_pointer)+4',three_state_byte_addresses=[hex(gp+193+i) for i in range(3)] if gp is not None else ['GP+193','GP+194','GP+195'])
    else:row.update(status='no exact 42-byte match; no equivalent or replacement function identified; do not infer removal, altered semantics, or hardware variant from this alone')
    rows.append(row)
matches=[r for r in rows if r['exact_predicate_matches']]
check(len(rows)==22 and len(matches)==15,'finite input and match cohort')
check(next(r for r in rows if r['FirmwareID']==2581)['source_sha256']==sha(OLD),'2581 equals retained baseline')
report=dict(schema='cross-version-readonly-predicate-evidence-v1',passed=True,source_receipt_sha256=sha(RECEIPT),baseline=dict(path=str(OLD),sha256=sha(OLD),offset=0x214,model_VA='0x8214',end_exclusive_model_VA='0x823E',bytes=42,sha256_slice=hashlib.sha256(pattern).hexdigest()),semantic_model_source=dict(path=str(MODEL),sha256=sha(MODEL),lines=[154,158]),instructions=[dict(relative_offset=o,baseline_PC=hex(0x8214+o),bytes_hex=h,instruction=s) for o,h,s in disasm],versions=rows,matched_count=15,unmatched_runtime_IDs=[r['FirmwareID'] for r in rows if not r['exact_predicate_matches'] and r['source_bytes']!=12288],unmatched_12KB_IDs=[r['FirmwareID'] for r in rows if not r['exact_predicate_matches'] and r['source_bytes']==12288],semantic_contract=dict(config_access='read config pointer from GP+84, then unsigned byte at pointer+4',disabled_bit='bit3/0x08 yields0',index='full unsigned RV32 a0; >2 yields0, including signed-negative bit patterns',state='unsigned byte at GP+193+index; <3 yields1, otherwise0',result='a0 is exactly0 or1',effects='loads only; no stores, calls, MMIO constants, peripheral commands or authentication actions in this42B',scope='used as a predicate by existing DND model; no caller behavior or whole-firmware equivalence claimed'),unknowns=['Device/model applicability and exact identity/version association beyond server labels','Three nonmatching Runtime images have no recovered replacement function in this bounded pass','Caller behavior, memory validity/concurrent mutation and semantics outside42B','ROM ABI, unretained lookup-tail completeness, hardware/OTA behavior'],target_executed=False,emulation=False,network=False,hardware=False,D_modified=False)
p=OUT/'evidence.json';check(not p.exists(),'new evidence only');p.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(passed=True,images=22,unique_matched_images=15,predicate_sha256=hashlib.sha256(pattern).hexdigest(),unmatched_runtime_IDs=report['unmatched_runtime_IDs'],evidence=str(p))))
