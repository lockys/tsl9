"""Offline replay of source-bound Flash-chain observations; never runs RV32 code."""
from pathlib import Path
import hashlib, json, runpy, sys

HERE = Path(__file__).resolve().parent
W = HERE.parents[2]
ROOT = W/'experiments/tsl9-v4160-startup'
FW = W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
RP = ROOT/'build/data-anchor-extension-a137702d5f1041ec919699a600e75a60/verification.json'
SDK = W/'apk-analysis/tsl9-function-hardware/hardware/wch-ch32v20x_flash.c'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def inspect():
    raw = FW.read_bytes()
    assert sha(FW) == '0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert sha(RP) == 'b7c1f42a25b5cc7b1824ae58a8764d7357865f4e31d285527f3c7b5e55712515'
    receipt = json.loads(RP.read_bytes())
    ELF = runpy.run_path(str(ROOT/'verify.py'))['ELF']
    decoder = runpy.run_path(str(ROOT/'verify-dependencies.py'))['direct_target']
    b = lambda pc,n: raw[pc-0x8000:pc-0x8000+n]
    word = lambda pc: int.from_bytes(b(pc,4),'little')
    sext = lambda v,n: v-(1<<n) if v&(1<<(n-1)) else v
    def lui(pc,rd):
        v=word(pc);assert v&127 == 0x37 and (v>>7)&31 == rd
        return v&0xfffff000
    def addi(pc,rd,rs):
        v=word(pc);assert v&0x707f == 0x13 and (v>>7)&31 == rd and (v>>15)&31 == rs
        return sext(v>>20,12)
    def caddi(pc,rd):
        v=int.from_bytes(b(pc,2),'little');assert v&3 == 1 and v>>13 == 0 and (v>>7)&31 == rd
        return sext(((v>>12)&1)<<5|((v>>2)&31),6)
    key1 = (lui(0x18e98,13)+addi(0x18ea0,13,13))&0xffffffff
    key2 = (lui(0x18ea4,14)+addi(0x18eaa,14,14))&0xffffffff
    assert (key1,key2,lui(0x18e9c,15)) == (0x45670123,0xcdef89ab,0x40022000)
    key_writes=[]
    for pc,rs,offset in [(0x18ea8,13,4),(0x18eae,14,4),(0x18eb0,13,36),(0x18eb2,14,36)]:
        v=int.from_bytes(b(pc,2),'little')
        assert v&3 == 0 and v>>13 == 6 and 8+((v>>7)&7) == 15 and 8+((v>>2)&7) == rs
        imm=((v>>10)&7)<<3|((v>>6)&1)<<2|((v>>5)&1)<<6
        assert imm == offset
        key_writes.append(dict(PC=pc,raw_hex=b(pc,2).hex(),address=0x40022000+offset,value=key1 if rs==13 else key2))
    calls=[]
    for pc,target in [(0x197c8,0x18e98),(0x197ce,0x18ec4),(0x197d8,0x18ef2),(0x197dc,0x18eb6),(0x197e2,0x19764)]:
        assert decoder(pc,4,word(pc)) == (17,target)
        calls.append(dict(sourcePC=pc,targetPC=target,raw_hex=b(pc,4).hex()))
    assert addi(0x18f16,12,0) == 256 and caddi(0x18f30,15) == 4
    assert decoder(0x18f32,4,word(0x18f32)) == (16,0x18f1a)
    ranges=[(0x18e98,30),(0x18eb6,14),(0x18ec4,46),(0x18ef2,100)]
    modes={}
    for mode,row in receipt['modes'].items():
        path=Path(row['integrated_object']);assert sha(path)==row['integrated_sha256'];elf=ELF(path);providers=[]
        for address,size in ranges:
            owner=[(name,r)for name,r in receipt['allocations'].items()if r['originalVA']==address and r['bytes']==size and r['kind']=='code']
            assert len(owner)==1
            name,allocation=owner[0];section=elf.byname[name];symbol=elf.symbol[f'__tsl9v4160_call_{address:x}']
            assert section['data']==b(address,size) and section['flags']==6
            assert (symbol['index'],symbol['type'],symbol['size'],symbol['value']) == (section['index'],2,size,0)
            providers.append(dict(originalVA=address,bytes=size,section=name,source_sha256=hashlib.sha256(b(address,size)).hexdigest(),actual_elf_type=2))
        assert not any(r['originalVA']<=0x19764<r['originalVA']+r['bytes']for r in receipt['allocations'].values())
        modes[mode]=dict(actual_object_sha256=sha(path),existing_providers=providers,new_direct_dependency=0x19764)
    text=SDK.read_text(encoding='utf-8',errors='replace');lines=text.splitlines()
    names=['FLASH_Unlock_Fast','FLASH_Lock_Fast','FLASH_ErasePage_Fast','FLASH_ProgramPage_Fast']
    sdk_functions={name:next(i+1 for i,s in enumerate(lines)if s.startswith('void '+name+'('))for name in names}
    assert all(token in text for token in ['0x45670123','0xCDEF89AB','CR_PAGE_ER','CR_PAGE_PG','CR_PG_STRT','0xFFFFFF00'])
    observations=[
        dict(range=[0x18e98,0x18eb6],effect='writes both fixed keys to 0x40022004 and 0x40022024',evidence_PCs=[x['PC']for x in key_writes]),
        dict(range=[0x18eb6,0x18ec4],effect='read-modify-write 0x40022010 with bit15 set',evidence_PCs=[0x18eba,0x18ebc,0x18ebe,0x18ec0]),
        dict(range=[0x18ec4,0x18ef2],effect='aligns input address down to 256; selects bit17, writes address register+0x14, sets bit6, polls status+0x0c bit0, clears bit17',evidence_PCs=[0x18eca,0x18ece,0x18ed6,0x18eda,0x18ee0,0x18ee4,0x18eec]),
        dict(range=[0x18ef2,0x18f56],effect='selects bit16, waits status bits0/1, copies word offsets0..252, sets bit21, waits bit0, clears bit16',evidence_PCs=[0x18ef8,0x18f04,0x18f0e,0x18f16,0x18f1e,0x18f26,0x18f30,0x18f32,0x18f38,0x18f50]),
    ]
    return dict(schema='ID2966-original-flash-chain-evidence-v1',passed=True,source=dict(path=str(FW),sha256=sha(FW)),baseline_receipt=dict(path=str(RP),sha256=sha(RP)),checker_sha256=sha(Path(__file__)),ELF_reader_sha256=sha(ROOT/'verify.py'),direct_decoder_sha256=sha(ROOT/'verify-dependencies.py'),modes=modes,wrapper=dict(entry=0x197be,end_exclusive=0x197f0,bytes=50,source_sha256=hashlib.sha256(b(0x197be,50)).hexdigest(),direct_calls=calls,source_argument_register='original a2 copied to a1 before 0x18ef2',return_path='original wrapper sets a0=0 after 0x19764 returns; no operation result validation proved'),key_writes=key_writes,source_disassembly_observations=observations,program_loop=dict(limit=256,step=4,word_stores=64,conditional_on='normal helper execution and hardware polling loops terminating',source_bound_width=4),retained_vendor_comparison=dict(path=str(SDK),sha256=sha(SDK),function_lines=sdk_functions,inference='source patterns correspond to retained WCH fast Flash helpers; this does not identify the physical MCU'),limits=['original ROM record/callback ABI not proved','197BE as an actual OTA entry or complete updater path not proved','physical Flash geometry and hardware applicability not proved','hardware success, error handling and timing not validated'],target_execution=False,emulation=False,network=False,hardware=False,flash_write_performed=False,OTA_ready=False)


if __name__ == '__main__':
    report=inspect();payload=json.dumps(report,indent=2)+'\n';target=HERE/'flash-chain.json'
    if '--check' in sys.argv:
        assert target.read_bytes()==payload.encode('utf-8')
        print(json.dumps(dict(passed=True,readonly_byte_exact=True,flash_write_performed=False)))
    else:
        print('\n'.join(['*** Begin Patch','*** Add File: '+target.relative_to(W).as_posix()]+['+'+line for line in payload.splitlines()]+['*** End Patch']))
