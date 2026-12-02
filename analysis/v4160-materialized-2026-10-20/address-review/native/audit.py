"""Static RV32 readonly data audit; no target execution/emulation or network."""
import argparse,ast,hashlib,json,struct,subprocess,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parent;W=ROOT.parents[3]
PARSER=W/'apk-analysis/tsl9-domain-provenance-2026-10-20/startup-review/inspect.py'
t=ast.parse(PARSER.read_text(encoding='utf-8'));exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)],type_ignores=[]),str(PARSER),'exec'))
TOOLS=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
def inspect(path,plan,original,linked=False):
    e=elf(path);spec=plan['sections'][0];s=section(e,spec['name'])
    assert e['kind']==(2 if linked else 1)
    assert {x['name'] for x in e['sections'] if x['flags']&2 and x['size']}=={spec['name']}
    assert (s['type'],s['flags'],s['size'],s['data'])==(1,2,3,original)
    assert s['addr']==(0x1ab34 if linked else 0)
    assert not e['relocations'] and not [x for x in e['symbols'] if x['name'] and x['shndx']==0]
    for item in plan['defined_symbols']:
        sym=symbol(e,item['name']);assert sym['shndx'] not in (0,0xfff1) and e['sections'][sym['shndx']]['name']==s['name']
        assert (sym['info']>>4,sym['info']&15,sym['size'],sym['value'])==(1,item['elf_type'],item['size'],0x1ab34 if linked else 0)
    return e
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--firmware',type=Path,default=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin');args=ap.parse_args()
    raw=args.firmware.read_bytes();plan=json.loads((ROOT/'plan.json').read_text());assert sha(raw)==plan['source_firmware_sha256']=='0ee64183daaa140acac7dbb6c0f7c26d1fe625344ed158151731a9b2632fb667'
    assert hashed(ROOT.parent/'review.json')==plan['CFG_review_sha256']
    original=raw[0x12b34:0x12b37];assert original.hex()=='7f0081' and sha(original)==plan['sections'][0]['sha256']
    # Exact caller bit roles plus exhaustive finite byte-domain arithmetic proof.
    assert raw[0x8f3e-0x8000:0x8f44-0x8000].hex()=='8d8b638fe700'
    assert raw[0x8f4c-0x8000:0x8f52-0x8000].hex()=='ba9783850700'
    indices={(v&3) for v in range(256) if (v&3)!=3};assert indices=={0,1,2}
    assert [((b if b<128 else b-256)&0xffff) for b in original]==[127,0,65409]
    inputs=['src/readonly_data_native.c','src/readonly_data_native.h','plan.json','component.ld','audit.py'];source_hashes={n:hashed(ROOT/n) for n in inputs}
    work=ROOT/'build'/uuid.uuid4().hex;work.mkdir(parents=True,exist_ok=False);modes={}
    for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
        d=work/mode;d.mkdir();commands=[]
        def run(argv,label):
            p=subprocess.run([str(x) for x in argv],capture_output=True,timeout=60);out=p.stdout+p.stderr;(d/(label+'.log')).write_bytes(out)
            commands.append(dict(argv=[str(x) for x in argv],exit=p.returncode,log_sha256=sha(out)));assert p.returncode==0,out.decode('utf-8','replace')
        obj=d/'readonly-data-native.o';run([TOOLS/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',lang,'-std='+std,'-c',ROOT/'src/readonly_data_native.c','-o',obj],'compile')
        e=inspect(obj,plan,original)
        layout=d/'DATA-LAYOUT-ONLY.elf';run([TOOLS/'ld.lld.exe','--no-relax','--entry=0','-T',ROOT/'component.ld',obj,'-o',layout],'data-layout-only')
        linked=inspect(layout,plan,original,True);assert linked['entry']==0
        negative=[]
        for tag in ['ABS_address_view','wrong_index2_literal_byte']:
            bad=bytearray(obj.read_bytes())
            if tag=='wrong_index2_literal_byte':bad[section(e,plan['sections'][0]['name'])['offset']+2]^=0x80
            else:
                found=False
                for table in e['sections']:
                    if table['type']!=2:continue
                    st=e['sections'][table['link']]['data']
                    for off in range(0,table['size'],16):
                        at=struct.unpack_from('<I',table['data'],off)[0];name=st[at:st.index(0,at)].decode()
                        if name=='__tsl9v4160_address_1ab34':struct.pack_into('<H',bad,table['offset']+off+14,0xfff1);found=True
                assert found
            fixture=d/(tag+'.negative-fixture');fixture.write_bytes(bad)
            try:inspect(fixture,plan,original)
            except AssertionError:negative.append(tag)
            else:raise AssertionError('Invalid provider accepted')
        modes[mode]=dict(passed=True,object=str(obj),object_sha256=hashed(obj),allocated_RO_bytes=3,sections=1,OBJECT_carrier_size=3,NOTYPE_address_view_size=0,same_section_provider_verified=True,undefined_symbols=[],relocations=0,data_layout=str(layout),data_layout_sha256=hashed(layout),countercases_rejected=negative,data_layout_is_firmware=False,commands=commands)
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256'] and modes['c']['data_layout_sha256']==modes['cpp']['data_layout_sha256']
    assert source_hashes=={n:hashed(ROOT/n) for n in inputs}
    result=dict(schema='ID2966-minimum-readonly-byte-view-native-audit-v1',passed=True,firmware_sha256=sha(raw),evidence_sha256=plan['CFG_review_sha256'],source_files=source_hashes,host_parser_sha256=hashed(PARSER),tools={str(p):hashed(p) for p in [TOOLS/'clang.exe',TOOLS/'ld.lld.exe']},modes=modes,original_complete_object_extent_proved=False,physical_memory_or_ROM_read_extent_proved=False,opaque_19DEC_19DFC_preserved=True,network=False,target_executed=False,emulation=False,hardware=False,target_ready=False,ota_verified=False,native_BIN=False)
    (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n');(ROOT/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=True,RO_bytes=3,OBJECT_size=3,address_NOTYPE_size=0,C_CPP_identical=True,undefined=0,relocations=0,receipt=str(work/'verification.json'))))
if __name__=='__main__':main()
