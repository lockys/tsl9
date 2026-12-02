"""Compile RV32 objects, inspect ELF and resolve relocation arithmetic on host only."""
import argparse,collections,hashlib,json,runpy,struct,subprocess,sys,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
ROOT=W/'experiments/tsl9-v4160-startup'
FW=W/'exports/TSL-firmware-options-22-BINs-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin'
READER=W/'apk-analysis/tsl9-v4160-literal-contract-2026-10-21/native-stage-review/check-stage.py'
ENGINE=ROOT/'verify-reachable-code-extension.py'
CLANG=Path(r'C:\Users\locky\AppData\Local\Android\Sdk\ndk\27.1.12297006\toolchains\llvm\prebuilt\windows-x86_64\bin\clang.exe')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
digest=lambda b:hashlib.sha256(b).hexdigest()
read=lambda p:json.loads(Path(p).read_bytes())
enc=lambda j:(json.dumps(j,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
MASKS={16:0xfe000f80,23:0xfffff000,24:0xfff00000,45:0x1ffc}

def setup():
    plan=read(HERE/'residual-entry-plan.json');raw=FW.read_bytes();assert digest(raw)==plan['source_firmware_sha256']
    stagepath=W/'exports/v4160-reachable-code-stage.json';stage=read(stagepath);prior=read(Path(stage['receipt']))
    assert sha(stagepath)==plan['baseline_stage']['sha256']
    assert sha(Path(stage['receipt']))==stage['receipt_sha256']==plan['baseline_receipt_sha256']
    assert prior['source_files']['verify-reachable-code-extension.py']==sha(ENGINE)
    assert sha(READER)=='735035e6f90e08ac05320833cb30537d52c42dbcde6140c09287867352d73a0a'
    for f in('source','header'):assert sha(HERE/plan[f])==plan[f+'_sha256']
    for row in plan['proofs']:
        p=HERE.parent/row['scope']/row['seal'];assert sha(p)==row['sha256']and read(p)['sealed']
        assert sha(p.parent/row['ledger'])==row['ledger_sha256']
        for member in read(p)['members']:
            child=(p.parent/member['path']).resolve();assert child.is_relative_to(p.parent.resolve())and child.stat().st_size==member['bytes']and sha(child)==member['sha256']
    old=runpy.run_path(str(ENGINE),run_name='frozen_static_gates_only')
    parser=runpy.run_path(str(READER),run_name='sealed_ELF_metadata_only')
    parentpath=W/plan['baseline_object']['path'];assert sha(parentpath)==plan['baseline_object']['sha256']
    parent=parser['elf'](parentpath);assert len(parent['relas'])==8267 and len(parser['und'](parent))==23
    assert not({x['name']for x in plan['defined_symbols']}&{s['name']for s in parent['symbols']if s['name']}),'new private names cannot alias any old symbol'
    expected=old['source_gate'](plan,raw,prior)
    assert sum(expected.values())==13 and len(plan['sections'])==4 and plan['RO_bytes']==0 and not plan['existing_original_VA_fixed_tables']
    return plan,raw,prior,old,parser,expected

def audit(path,plan,raw,old,parser,expected):
    e=parser['elf'](path);assert e['kind']==1
    old['gate'](old['ELF'](path),plan,allowed_definitions={s['name']for s in plan['defined_symbols']})
    allocations={s['name']:s for s in plan['sections']}
    actual={s['name']:s for s in e['sections']if s['flags']&2 and s['size']}
    assert set(actual)==set(allocations) and sum(s['size']for s in actual.values())==120
    defs=[s for s in e['symbols']if s['name']and s['bind']in(1,2)and s['section']!=0]
    assert len(defs)==4 and all(s['type']==0 and s['size']==0 and s['bind']==1 and s['other']==0 and s['value']==0 for s in defs)
    und=[s for s in e['symbols']if s['name']and s['section']==0]
    assert len(und)==1 and und[0]['name']=='__tsl9v4160_ram'and und[0]['type']==0 and und[0]['size']==0 and und[0]['other']==0
    assert all(not s['name']or s['section']!=0xfff1 or s['bind']==0 for s in e['symbols'])
    def address(s):
        if s['section']==0:return plan['expected_undefined_symbols'][s['name']]['originalVA']
        assert 0<s['section']<len(e['sections'])
        return allocations[e['sections'][s['section']]['name']]['originalVA']+s['value']
    actual_sem=collections.Counter((r['section'],r['offset'],r['type'],(address(r['symbol'])+r['addend'])&0xffffffff)for r in e['relas'])
    assert actual_sem==expected and len(e['relas'])==13
    rawrelas={}
    for sec in e['sections']:
        if sec['type']==4:
            for off in range(sec['offset'],sec['offset']+sec['size'],12):
                at,info,addend=struct.unpack_from('<IIi',e['raw'],off)
                name=e['sections'][sec['info']]['name'];rawrelas[(name,at,info&255)]=off
    assert len(rawrelas)==13
    buffers={name:bytearray(s['data'])for name,s in actual.items()};hi={}
    for r in e['relas']:
        pc=allocations[r['section']]['originalVA']+r['offset']
        if r['type']==23:hi[pc]=(address(r['symbol'])+r['addend'])&0xffffffff
    low_cert=[]
    for r in e['relas']:
        name,at,t=r['section'],r['offset'],r['type'];pc=allocations[name]['originalVA']+at
        n=2 if t==45 else 4;word=int.from_bytes(buffers[name][at:at+n],'little');target=(address(r['symbol'])+r['addend'])&0xffffffff
        if t==23:
            delta=(target-pc)&0xffffffff;bits=(delta+0x800)&0xfffff000
        elif t==24:
            assert target in hi and r['symbol']['section']==actual[name]['index'],'LOW references its actual local HI site'
            assert target==pc-4 and (struct.unpack_from('<I',raw,target-0x8000)[0]&127)==0x17
            delta=(hi[target]-target)&0xffffffff;bits=(delta&0xfff)<<20
            low_cert.append(dict(LOW_PC=pc,HI_PC=target,target_originalVA=hi[target],actual_symbol=r['symbol']['name'],symbol_section=name))
        elif t==16:
            delta=target-pc;assert -4096<=delta<=4094 and delta%2==0;u=delta&0x1fff
            bits=((u>>12)&1)<<31|((u>>5)&63)<<25|((u>>1)&15)<<8|((u>>11)&1)<<7
        elif t==45:
            delta=target-pc;assert -2048<=delta<=2046 and delta%2==0;u=delta&0xfff
            bits=((u>>11)&1)<<12|((u>>4)&1)<<11|((u>>8)&3)<<9|((u>>10)&1)<<8|((u>>6)&1)<<7|((u>>7)&1)<<6|((u>>1)&7)<<3|((u>>5)&1)<<2
        else:raise AssertionError('unsupported relocation')
        buffers[name][at:at+n]=((word&~MASKS[t])|bits).to_bytes(n,'little')
    restored=[]
    for name,data in buffers.items():
        sec=allocations[name];a=sec['originalVA'];assert bytes(data)==raw[a-0x8000:a-0x8000+sec['bytes']]
        restored.append(dict(section=name,originalVA=a,bytes=len(data),sha256=digest(data),source_bytes_equal=True))
    return dict(passed=True,ELF_class=32,ELF_type=1,ELF_machine=243,allocated_sections=4,allocated_code_bytes=120,allocated_RO_bytes=0,semantic_RELA=13,relocation_types=dict(sorted(collections.Counter(str(r['type'])for r in e['relas']).items())),global_symbols=[dict(name=s['name'],elf_type=s['type'],size=s['size'],bind=s['bind'],other=s['other'],section=e['sections'][s['section']]['name'],section_offset=s['value'])for s in defs],undefined_symbols=['__tsl9v4160_ram'],own_HI_LOW=low_cert,host_static_relocation_source_equality=restored,numeric_addresses_are_not_providers=True),e,rawrelas

def negative_cases(folder,path,plan,raw,old,parser,expected):
    _,e,rawrelas=audit(path,plan,raw,old,parser,expected)
    helper=next(s for s in e['symbols']if s['name']=='__tsl9v4160_residual_entry_10c34')
    low=next(r for r in e['relas']if r['type']==24);ram=next(s for s in e['symbols']if s['name']=='__tsl9v4160_ram')
    branch=next(r for r in e['relas']if r['type']==16);table=next(s for s in e['sections']if s['type']==4)
    def changed(at,b):v=bytearray(e['raw']);v[at:at+len(b)]=b;return bytes(v)
    cases=[('private_anchor_FUNC',changed(helper['file_offset']+12,bytes([(helper['info']&0xf0)|2]))),
           ('private_anchor_SHN_ABS',changed(helper['file_offset']+14,struct.pack('<H',0xfff1))),
           ('private_anchor_size2',changed(helper['file_offset']+8,struct.pack('<I',2))),
           ('RET_opcode_changed',changed(e['byname']['.text.tsl9v4160.residual_entry_10c34']['offset'],b'\x82\x00')),
           ('direct_target_addend2',changed(rawrelas[(branch['section'],branch['offset'],branch['type'])]+8,struct.pack('<i',branch['addend']+2))),
           ('LOW_wrong_HI_symbol',changed(rawrelas[(low['section'],low['offset'],low['type'])]+4,struct.pack('<I',(ram['index']<<8)|24))),
           ('missing_last_RELA',changed(e['shoff']+table['index']*40+20,struct.pack('<I',table['size']-12)))]
    result=[]
    for name,data in cases:
        p=folder/(name+'.negative-fixture');p.write_bytes(data);assert p.read_bytes()==data
        try:audit(p,plan,raw,old,parser,expected)
        except (AssertionError,KeyError,IndexError,ValueError)as error:
            result.append(dict(name=name,path=str(p),bytes=len(data),sha256=sha(p),rejected=True,reason=str(error)or type(error).__name__))
        else:raise AssertionError('countercase accepted: '+name)
    return result

def build():
    assert not(HERE/'final-audit.json').exists(),'sealed scope is immutable'
    plan,raw,prior,old,parser,expected=setup();work=HERE/'build'/uuid.uuid4().hex;work.mkdir(parents=True)
    modes={};sourcepins={n:sha(HERE/n)for n in['src/residual_entry_native.c','src/residual_entry_native.h','residual-entry-plan.json','generate-native.py','verify-native.py']}
    for mode,language,std in [('c','c','c11'),('cpp','c++','c++17')]:
        folder=work/mode;folder.mkdir();obj=folder/'residual-entry.o'
        argv=[str(CLANG),'--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-x',language,'-std='+std,'-c',str(HERE/plan['source']),'-o',str(obj)]
        p=subprocess.run(argv,cwd=folder,capture_output=True,timeout=60);log=folder/'compile.log';log.write_bytes(p.stdout+b'\nSTDERR\n'+p.stderr);assert p.returncode==0,p.stderr.decode(errors='replace')
        result,_,_=audit(obj,plan,raw,old,parser,expected)
        negatives=negative_cases(folder,obj,plan,raw,old,parser,expected)
        modes[mode]=dict(passed=True,object=str(obj),object_sha256=sha(obj),compile=dict(argv=argv,exit_code=p.returncode,log=str(log),log_sha256=sha(log)),audit=result,actual_countercases=negatives)
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256'],'C/C++ object byte identity'
    assert all(sha(HERE/n)==h for n,h in sourcepins.items()),'producer source drift'
    result=dict(schema='ID2966-residual-entry-standalone-native-v1',passed=True,source_sha256=sourcepins,source_firmware_sha256=digest(raw),baseline_receipt=plan['baseline_receipt'],baseline_receipt_sha256=plan['baseline_receipt_sha256'],frozen_source_gate_path=str(ENGINE),frozen_source_gate_sha256=sha(ENGINE),ELF_reader_path=str(READER),ELF_reader_sha256=sha(READER),compiler=dict(path=str(CLANG),sha256=sha(CLANG)),modes=modes,C_CPP_object_bytes_equal=True,code_bytes=120,RO_bytes=0,physical_sections=4,private_NOTYPE0_anchors=4,semantic_RELA=13,actual_negatives_per_mode=7,original_canonical_UND_required_to_remain=plan['canonical_symbols_required_to_remain_UND'],canonical_UND_closed=[],whole_native_integration_performed=False,linker_run=False,firmware_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,OTA_ready=False)
    out=work/'verification.json';out.write_bytes(enc(result));print(json.dumps(dict(passed=True,receipt=str(out),sha256=sha(out),code_bytes=120,RO_bytes=0,semantic_RELA=13,actual_negatives_per_mode=7,C_CPP_object_bytes_equal=True,native_BIN=False)))

def check(path):
    before=Path(path).read_bytes();r=json.loads(before);assert r['passed']and r['schema']=='ID2966-residual-entry-standalone-native-v1'
    plan,raw,prior,old,parser,expected=setup()
    for n,h in r['source_sha256'].items():assert sha(HERE/n)==h
    assert sha(ENGINE)==r['frozen_source_gate_sha256']and sha(READER)==r['ELF_reader_sha256']and sha(CLANG)==r['compiler']['sha256']
    for mode in('c','cpp'):
        row=r['modes'][mode];p=Path(row['object']);assert sha(p)==row['object_sha256']and sha(Path(row['compile']['log']))==row['compile']['log_sha256']
        result,_,_=audit(p,plan,raw,old,parser,expected);assert result==row['audit']
        for case in row['actual_countercases']:
            fixture=Path(case['path']);assert fixture.stat().st_size==case['bytes']and sha(fixture)==case['sha256']and case['rejected']
            try:audit(fixture,plan,raw,old,parser,expected)
            except(AssertionError,KeyError,IndexError,ValueError):pass
            else:raise AssertionError('stored countercase accepted')
    assert r['modes']['c']['object_sha256']==r['modes']['cpp']['object_sha256']and Path(path).read_bytes()==before
    print(json.dumps(dict(passed=True,readonly=True,receipt=str(path),sha256=sha(path),semantic_RELA=13,actual_negatives=14,native_BIN=False)))

if __name__=='__main__':
    ap=argparse.ArgumentParser();g=ap.add_mutually_exclusive_group(required=True);g.add_argument('--build',action='store_true');g.add_argument('--check',type=Path);a=ap.parse_args()
    build()if a.build else check(a.check)
