"""Bounded static startup/template checks; no target execution or emulation."""
from pathlib import Path
import hashlib,json,struct
OUT=Path(__file__).resolve().parent
WORK=OUT.parents[1]
SOURCE=WORK/'apk-analysis/tsl9-version-download-2026-10-20/all-returned-options'
receipt=SOURCE/'receipt.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
sx=lambda x,n:x-(1<<n) if x&(1<<(n-1)) else x
u32=lambda b,o:struct.unpack_from('<I',b,o)[0]
def need(value,why):
    if not value:raise AssertionError(why)
def jal(word):
    need(word&127==0x6f and (word>>7)&31==0,'first JAL x0')
    return sx(((word>>31)<<20)|(((word>>12)&255)<<12)|(((word>>20)&1)<<11)|(((word>>21)&1023)<<1),21)
def pair(raw,o,pc,rd):
    a,b=u32(raw,o),u32(raw,o+4)
    need(a&127==0x17 and (a>>7)&31==rd,'AUIPC destination')
    need(b&127==0x13 and (b>>7)&31==rd and (b>>15)&31==rd and (b>>12)&7==0,'own ADDI destination/source')
    return (pc+sx(a&0xfffff000,32)+sx(b>>20,12))&0xffffffff
rows=[];selected=None
for item in json.loads(receipt.read_text(encoding='utf-8'))['images']:
    names=[n for n in item['files'] if n.endswith('-decoded.bin')];need(len(names)==1,'unique decoded carrier')
    raw=(SOURCE/item['directory']/names[0]).read_bytes();seal=item['files'][names[0]]
    need(len(raw)==seal['bytes'] and sha(raw)==seal['sha256'],'input size/SHA')
    entry=jal(u32(raw,0));need(0<=entry and entry+146<=len(raw),'startup span available')
    # Independent vector/address-model cross-check rather than using the r2 -m option.
    vector40=u32(raw,0x40);base=vector40-(entry+142)
    row=dict(FirmwareID=item['FirmwareID'],label=item['server_version_label'],bytes=len(raw),sha256=sha(raw),
        entry_file_offset=entry,base_from_vector_stub=hex(base),header_word38=hex(u32(raw,0x38)))
    try:
        need(base==u32(raw,0x38) and base in (0x1000,0x8000),'vector/header analysis base agreement')
        p=base+entry;reset=raw[entry:entry+138]
        # Address pairs are decoded independently. Copy/clear instruction shapes
        # are additionally checked below against the selected source template.
        gp=pair(raw,entry,p,3);sp=pair(raw,entry+8,p+8,2);load=pair(raw,entry+16,p+16,10)
        end=pair(raw,entry+56,p+56,11);vec=pair(raw,entry+102,p+102,5);main=pair(raw,entry+122,p+122,5)
        dataendword=u32(raw,entry+28);bssstartword=u32(raw,entry+52)
        need(dataendword&0xfffff==0x18613 and bssstartword&0xfffff==0x18513,'ADDI from GP for data-end/BSS-start')
        datalen=sx(dataendword>>20,12);bssstart=sx(bssstartword>>20,12)
        need(datalen==bssstart and 0<datalen<=1024 and datalen%4==0,'word-copy/clear boundary')
        need(gp+datalen<end<=sp,'numeric RAM ordering only')
        lo=load-base;need(0<=lo and lo+datalen<=len(raw),'initializer in actual carrier')
        romword=u32(raw,entry+134);rom=(p+134+jal(romword))&0xffffffff
        clockword=u32(raw,entry+118)
        need(clockword&127==0x6f and (clockword>>7)&31==1,'clock JAL ra')
        clock=(p+118+jal(clockword&~0xf80))&0xffffffff
        need(raw[entry+138:entry+146]==bytes.fromhex('7300203073002030'),'two mret stubs after reset')
        # These are fixed loop opcodes and branch displacements, not just two
        # numeric endpoints assumed to imply a copy or clear operation.
        loop_fixed={24:'93850100',32:'63fac500',36:'83220500',40:'23a05500',44:'1105',46:'9105',48:'e3eac5fe',64:'6377b500',68:'23200500',72:'1105',74:'e36db5fe'}
        need(all(reset[o:o+len(bytes.fromhex(h))]==bytes.fromhex(h) for o,h in loop_fixed.items()),'exact word-copy/word-clear loop template')
        row.update(passed=True,loop_template_checked=True,entry_model_VA=hex(p),gp=hex(gp),sp_address_expectation=hex(sp),
            initializer_model_address=hex(load),initializer_file_offset=lo,initializer_bytes=datalen,
            initializer_sha256=sha(raw[lo:lo+datalen]),data_start=hex(gp),data_end=hex(gp+datalen),
            bss_start=hex(gp+datalen),bss_end=hex(end),bss_bytes=end-gp-datalen,ram_carrier_bytes=end-gp,
            mtvec_base=hex(vec),main_address_expectation=hex(main),clock_address_expectation=hex(clock),
            ROM_address_expectation=hex(rom),reset_bytes=138,reset_sha256=sha(reset))
        if item['FirmwareID']==2966:
            selected=dict(**row,reset_hex=reset.hex(),initializer_hex=raw[lo:lo+datalen].hex())
    except AssertionError as exc:row.update(passed=False,reason=str(exc))
    rows.append(row)
need(selected is not None and selected['sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667','pinned selected ID2966')
report=dict(schema='22-image-startup-address-evidence-v1',source_receipt_sha256=sha(receipt.read_bytes()),
    rows=rows,selected=selected,scope='numeric address/loop/template evidence, no physical mapping/MCU/ABI/stack validity proved',
    firmware_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False)
(OUT/'startup-evidence.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(selected=selected,images=len(rows),passed_rows=sum(r['passed'] for r in rows))))
