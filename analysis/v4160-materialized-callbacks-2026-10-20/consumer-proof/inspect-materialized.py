"""Read-only RV32 ELF/raw/operand inspection; not an instruction executor."""
from pathlib import Path
import hashlib, importlib.util, json, struct, subprocess, sys
sys.dont_write_bytecode = True
W = Path(__file__).resolve().parents[3]
OUT = Path(__file__).parent
BUILD = W/'experiments/tsl9-v4160-startup/build/data-anchor-extension-62eb9a5b02134b3e98aed253d3c82cc6'
SPEC = W/'experiments/tsl9-v4160-startup/evidence/data-anchor-integration.json'
FW = W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
ELFP = W/'apk-analysis/tsl9-v4160-direct-closure-2026-10-20/materialization-review/hostchecker.py'
R2 = Path('C:/Users/locky/Tools/radare2/bin/r2.exe')
SHA = lambda b: hashlib.sha256(b).hexdigest()
SX = lambda v,n: v-(1<<n) if v&(1<<(n-1)) else v

def main():
    image=FW.read_bytes(); assert SHA(image)=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    receipt_path=BUILD/'verification.json'; assert SHA(receipt_path.read_bytes())=='7a679a95e4a07e12d3a72e1b1a363780801940d517c621774f843bd7eda3b4dc'
    receipt=json.loads(receipt_path.read_text(encoding='utf-8')); spec=json.loads(SPEC.read_text(encoding='utf-8'))
    assert SHA(ELFP.read_bytes())=='bf71bbb3dfc4219cb7d9cf2724f43b3ed4c350888c0af355cfdfba9e94224652'
    p=importlib.util.spec_from_file_location('elf_readonly',ELFP); ep=importlib.util.module_from_spec(p);p.loader.exec_module(ep)
    obj=ep.elf(BUILD/'c/native-extension.o'); cpp=ep.elf(BUILD/'cpp/native-extension.o')
    assert obj['sha256']==cpp['sha256']=='409b69ab4d09c6a2a8d91c73305b60a72215ae4a99d85fe600dd4359c57f8e9c'
    und={s['name']:s for s in obj['symbols']if s['shndx']==0 and s['name']}; targets={k:v for k,v in spec['expected_undefined_symbols'].items()if k.startswith('__tsl9v4160_address_')}
    assert len(und)==60 and len(targets)==59 and set(und)==set(spec['expected_undefined_symbols'])
    assert len(obj['relocations'])==6302 and len(receipt['allocations'])==550
    sections={s['name']:s for s in obj['sections']};alloc=receipt['allocations']
    for name,a in alloc.items():
        s=sections[name];assert s['size']==a['bytes']and s['flags']==a['flags']
        if a['kind']!='RAM' and 'relative_table_' not in name:assert s['data']==image[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
    refs=[];windows=set();mixed_control=[];ROM_refs=[]
    for r in obj['relocations']:
        if r['target']=='__tsl9v4160_rom_entry':
            assert r['type']==17 and r['addend']==0
            a=alloc[r['section']];pc=a['originalVA']+r['offset'];v=int.from_bytes(image[pc-0x8000:pc-0x8000+4],'little');assert v&127==0x6f
            displacement=SX((v>>31)<<20|(v>>12&255)<<12|(v>>20&1)<<11|(v>>21&1023)<<1,21)
            assert(pc+displacement)&0xffffffff==0x40000
            ROM_refs.append(dict(**r,sourcePC=pc,numeric_target=0x40000,raw_hex=image[pc-0x8000:pc-0x8000+4].hex(),link_register=v>>7&31));windows.add((pc,pc+4));continue
        if r['target']not in targets:continue
        if r['type']!=23:
            assert r['target']in ('__tsl9v4160_address_1552a','__tsl9v4160_address_edf2')and r['type']in(16,17,44,45)and r['addend']==0
            a=alloc[r['section']];pc=a['originalVA']+r['offset'];n=2 if r['type']in(44,45)else 4
            assert r['type']==17 and n==4
            v=int.from_bytes(image[pc-0x8000:pc-0x8000+4],'little');assert v&127==0x6f
            displacement=SX((v>>31)<<20|(v>>12&255)<<12|(v>>20&1)<<11|(v>>21&1023)<<1,21)
            assert(pc+displacement)&0xffffffff==targets[r['target']]
            mixed_control.append(dict(**r,sourcePC=pc,raw_hex=image[pc-0x8000:pc-0x8000+n].hex(),numeric_target=targets[r['target']],link_register=v>>7&31));windows.add((pc,pc+n));continue
        assert r['addend']==0
        name=r['section'];a=alloc[name];pc=a['originalVA']+r['offset'];hi,lo=struct.unpack_from('<II',image,pc-0x8000);rd=hi>>7&31
        assert hi&127==0x17 and lo&0x707F==0x13 and lo>>7&31==lo>>15&31==rd
        numeric=(pc+(hi&0xFFFFF000)+SX(lo>>20,12))&0xffffffff;assert numeric==targets[r['target']]
        owns=[x for x in obj['relocations']if x['section']==name and x['offset']==r['offset']+4 and x['type']==24]
        assert len(owns)==1; anchor=obj['symbols'][owns[0]['symbol_index']]
        assert anchor['shndx']<len(obj['sections'])and obj['sections'][anchor['shndx']]['name']==name and anchor['value']==r['offset'] and owns[0]['addend']==0
        # Context is bounded by this actual captured section. It is not a complete def-use proof.
        stop=min(a['originalVA']+a['bytes'],pc+88);end=pc
        while end<stop:
            n=4 if int.from_bytes(image[end-0x8000:end-0x8000+2],'little')&3==3 else 2
            if end+n>stop:break
            end+=n
        windows.add((pc,end));refs.append(dict(symbol=r['target'],address=numeric,highPC=pc,lowPC=pc+4,register=rd,raw_pair_hex=image[pc-0x8000:pc-0x8000+8].hex(),section=name,HI20=r,own_LOW12I=owns[0],anchor=anchor,context_start=pc,context_end_exclusive=end))
    assert {x['symbol']for x in refs}==set(targets)
    for name in targets:assert und[name]['info']&15==0 and und[name]['size']==und[name]['value']==0
    windows=sorted(windows);command=[str(R2),'-a','riscv','-b','32','-m','0x8000','-q','-c','e scr.color=0; '+'; '.join(f'pDj {z-a} @ 0x{a:X}'for a,z in windows)+'; q',str(FW)]
    run=subprocess.run(command,capture_output=True,check=True);txt=run.stdout.decode();decoder=json.JSONDecoder();parts=[];pos=0
    while pos<len(txt):
        while pos<len(txt)and txt[pos].isspace():pos+=1
        if pos==len(txt):break
        part,pos=decoder.raw_decode(txt,pos);parts.append(part)
    assert len(parts)==len(windows);contexts={}
    for (a,z),rows in zip(windows,parts):
        pc=a
        for row in rows:
            n=4 if int.from_bytes(image[pc-0x8000:pc-0x8000+2],'little')&3==3 else 2
            assert row['addr']==pc and row['size']==n and row['bytes']==image[pc-0x8000:pc-0x8000+n].hex()and 'invalid'not in row['disasm']
            pc+=n
        assert pc==z;contexts[a]=rows
    for row in mixed_control+ROM_refs:row['r2_instruction']=contexts[row['sourcePC']][0]
    ledger=[]
    for name,address in sorted(targets.items(),key=lambda x:x[1]):
        rr=[dict(x,context=contexts[x['highPC']])for x in refs if x['symbol']==name]
        storage=[dict(section=n,**a)for n,a in alloc.items()if a['originalVA']<=address<a['originalVA']+a['bytes']]
        mixed=[x for x in mixed_control if x['target']==name]
        ledger.append(dict(symbol=name,address=address,role='mixed_direct_and_materialized'if mixed else'materialized_only_relocations',actual_UND=und[name],in_current_allocated_storage=storage,image_remaining_bytes=max(0,0x1ac00-address),references=rr,mixed_control_references=mixed))
    assert mixed_control==[]
    report=dict(schema='ID2966-materialized-callbacks59-bounded-consumer-ledger-v1',passed=True,firmware=dict(path=str(FW),sha256=SHA(image)),baseline_receipt=dict(path=str(receipt_path),sha256=SHA(receipt_path.read_bytes())),actual_C_object=dict(path=str(BUILD/'c/native-extension.o'),sha256=obj['sha256']),actual_CPP_object_sha256=cpp['sha256'],specification=dict(path=str(SPEC),sha256=SHA(SPEC.read_bytes())),ELF_reader=dict(path=str(ELFP),sha256=SHA(ELFP.read_bytes())),r2=dict(path=str(R2),sha256=SHA(R2.read_bytes()),command=command),inspect_script_sha256=SHA(Path(__file__).read_bytes()),actual_UND_count=len(und),materialized_only_UND_count=59,mixed_UND_count=0,reference_count=len(refs),ledger=ledger,ROM_symbol=und['__tsl9v4160_rom_entry'],ROM_references=ROM_refs,scope='Only actual HI20/own LOW12I references and bounded contexts in existing allocated code; no whole-image alias absence claim',target_execution=False,emulation=False,network=False,native_generated=False)
    (OUT/'raw-ledger.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    lines=[]
    for e in ledger:
        lines.append(f"\nADDRESS {e['address']:X} refs={len(e['references'])} storage={len(e['in_current_allocated_storage'])}")
        for r in e['references']:
            lines.append(f"  SITE {r['highPC']:X} x{r['register']} {r['section']}")
            lines.extend(f"    {x['addr']:05X} {x['bytes']:8} {x['disasm']}"for x in r['context'])
    (OUT/'contexts.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,UND=len(und),materialized=len(targets),references=len(refs),contexts=len(windows))))

if __name__=='__main__':main()
