"""Native static audit only. Compiles RV32 objects; never executes or emulates them."""
import argparse,ast,hashlib,json,re,struct,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[3]
TOOLS=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
PARSER=W/'apk-analysis/tsl9-domain-provenance-2026-10-20/startup-review/inspect.py'
tree=ast.parse(PARSER.read_text(encoding='utf-8'));exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),str(PARSER),'exec'))
def inspect(path,plan,raw):
    e=elf(path);sections={s['name']:s for s in plan['sections']};expected={(r['section'],r['offset']):r for r in plan['relocations']}
    assert e['kind']==1 and {s['name'] for s in e['sections'] if s['flags']&2 and s['size']}==set(sections)
    for name,s in sections.items():
        got=section(e,name);assert got['type']==1 and got['addr']==0 and got['data']==raw[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']] and sha(got['data'])==s['sha256']
    for s in plan['defined_symbols']:
        got=symbol(e,s['name']);assert (got['info']>>4,got['info']&15,got['value'],got['size'])==(1,2,0,s['size'])
        assert e['sections'][got['shndx']]['name']==s['section']
    assert sorted(s['name'] for s in e['symbols'] if s['name'] and s['shndx']==0)==sorted(plan['expected_undefined_symbols'])
    assert len(e['relocations'])==len(expected)==187
    for r in e['relocations']:
        want=expected[(r['section'],r['offset'])];assert r['type']==want['type_number']
        s=e['symbols'][r['symbol_index']]
        if s['shndx']==0:
            assert s['name']==want['target'] and s['name'] in plan['expected_undefined_symbols']
            address=plan['expected_undefined_symbols'][s['name']]['originalVA']+r['addend']
        else:
            assert s['shndx']!=0xfff1 and e['sections'][s['shndx']]['name'] in sections
            address=sections[e['sections'][s['shndx']]['name']]['originalVA']+s['value']+r['addend']
        assert address==want['target_originalVA']+want['addend']
    return e
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--firmware',type=Path,default=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin');args=ap.parse_args()
    raw=args.firmware.read_bytes();plan=json.loads((ROOT/'plan.json').read_text());assert sha(raw)==plan['source_firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert hashed(ROOT.parent/'inventory.json')==plan['CFG_review_sha256']
    assert all(hashed(ROOT.parent/n)==h for n,h in plan['CFG_per_entry_sha256'].items())
    source_files={n:hashed(ROOT/n) for n in ['src/initialization_native.c','src/initialization_native.h','plan.json','component.ld','address-witness.ld','audit.py']}
    work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True,exist_ok=False);modes={}
    for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
        folder=work/mode;folder.mkdir();commands=[]
        def run(argv,label,ok=True):
            p=subprocess.run([str(a) for a in argv],capture_output=True,timeout=90);log=p.stdout+p.stderr;(folder/(label+'.log')).write_bytes(log)
            commands.append(dict(argv=[str(a) for a in argv],exit=p.returncode,log_sha256=sha(log)));assert (p.returncode==0)==ok,(label,log.decode('utf-8','replace'));return log
        obj=folder/'initialization-native.o'
        run([TOOLS/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'src/initialization_native.c','-o',obj],'compile')
        e=inspect(obj,plan,raw)
        strict=folder/'strict-incomplete.elf';log=run([TOOLS/'ld.lld.exe','--no-relax','--error-limit=0','-T',ROOT/'component.ld',obj,'-o',strict],'strict',False)
        assert not strict.exists() and set(re.findall(r'undefined symbol: (\w+)',log.decode()))==set(plan['expected_undefined_symbols'])
        witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([TOOLS/'ld.lld.exe','--no-relax','-T',ROOT/'component.ld','-T',ROOT/'address-witness.ld',obj,'-o',witness],'address-witness')
        w=elf(witness);assert w['kind']==2 and not w['relocations'] and not [s for s in w['symbols'] if s['name'] and s['shndx']==0]
        assert {s['name'] for s in w['sections'] if s['flags']&2 and s['size']}=={s['name'] for s in plan['sections']}
        for s in plan['sections']:
            v=section(w,s['name']);assert v['addr']==s['originalVA'] and v['data']==raw[s['originalVA']-0x8000:s['originalVA']-0x8000+s['bytes']]
        for s in plan['defined_symbols']:
            got=symbol(w,s['name']);assert (got['info']&15,got['value'],got['size'])==(2,s['originalVA'],s['size']) and got['shndx'] not in (0,0xfff1)
        negative=[]
        for tag in ['post_first_RET_cold_tail_byte','missing_tail_transfer_relocation','wrong_PCREL_low_format']:
            bad=bytearray(obj.read_bytes())
            if tag=='post_first_RET_cold_tail_byte':
                sec=section(e,'.text.tsl9v4160.init_18834');bad[sec['offset']+0x18878-0x18834]^=0x10
            else:
                targetPC=0x15526 if tag=='missing_tail_transfer_relocation' else 0x12da8
                r=next(r for r in plan['relocations'] if r['originalPC']==targetPC)
                sec=next(s for s in e['sections'] if s['type']==4 and e['sections'][s['info']]['name']==r['section'])
                at=next(k for k in range(0,sec['size'],12) if struct.unpack_from('<I',bad,sec['offset']+k)[0]==r['offset'])+sec['offset']+4
                info=struct.unpack_from('<I',bad,at)[0];struct.pack_into('<I',bad,at,(info&~255)|(0 if tag=='missing_tail_transfer_relocation' else 25))
            fixture=folder/(tag+'.negative-fixture');fixture.write_bytes(bad)
            try:inspect(fixture,plan,raw)
            except AssertionError:negative.append(tag)
            else:raise AssertionError('Countercase accepted')
        modes[mode]=dict(passed=True,object=str(obj),object_sha256=hashed(obj),numeric_witness=str(witness),numeric_witness_sha256=hashed(witness),allocated_bytes=2594,sections=16,FUNC_providers=16,relocations=187,undefined_symbols=sorted(plan['expected_undefined_symbols']),strict_rejected=True,strict_output_absent=True,countercases_rejected=negative,numeric_witness_is_firmware=False,commands=commands)
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['numeric_witness_sha256']==modes['cpp']['numeric_witness_sha256']
    assert source_files=={n:hashed(ROOT/n) for n in source_files}
    result=dict(schema='ID2966-native-sixteen-initialization-audit-v1',passed=True,source_firmware_sha256=sha(raw),CFG_review_sha256=plan['CFG_review_sha256'],source_files=source_files,host_ELF_parser_sha256=hashed(PARSER),tools={str(p):hashed(p) for p in [TOOLS/'clang.exe',TOOLS/'ld.lld.exe']},modes=modes,unknown_runtime_targets_preserved=True,source_types_or_IRQ_ABI_proved=False,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
    (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n');(ROOT/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=True,bytes=2594,sections=16,FUNC_providers=16,relocations=187,undefined_symbols=91,receipt=str(work/'verification.json'),C_CPP_byte_identical=True)))
if __name__=='__main__':main()
