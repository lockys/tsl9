"""C11/C++17 actual ELF/partial/witness checks; no target execution."""
from pathlib import Path
from collections import Counter
import hashlib,importlib.util,json,re,struct,subprocess,sys,uuid
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;W=HERE.parents[2]
PARSER=W/'apk-analysis/tsl9-v4160-platform-2026-10-20/vector-native-stage/audit-vector-native.py'
spec=importlib.util.spec_from_file_location('conditional_host_elf',PARSER);host=importlib.util.module_from_spec(spec);spec.loader.exec_module(host)
LLVM=Path('C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin')
SHA=lambda b:hashlib.sha256(b).hexdigest()
HELPER='__tsl9v4160_conditional_code_901a'
CANON='__tsl9v4160_address_901a'

def symbol_record(elf,name):
    index=next(k for k,s in enumerate(elf.symbols)if s['name']==name)
    tab=next(s for s in elf.sections if s['type']==2)
    at=tab['offset']+index*16
    _,value,size,info,other,shndx=struct.unpack_from('<IIIBBH',elf.raw,at)
    return dict(file_offset=at,value=value,size=size,info=info,other=other,shndx=shndx)

def inspect(path,plan,source):
    e=host.ELF(Path(path));assert e.kind==1,'actual ET_REL'
    sec=plan['sections'][0];actual=e.names[sec['name']]
    assert {s['name']for s in e.sections if s['flags']&2 and s['size']}=={sec['name']},'exact single physical code section'
    assert actual['type']==1 and actual['flags']==6 and actual['addr']==0 and actual['size']==96,'code section metadata'
    assert actual['data']==source[0x101a:0x107a]and SHA(actual['data'])==sec['sha256'],'exact original instruction bytes'
    assert not any(s['name'] in plan['canonical_symbols_required_to_remain_UND']and s['index']!=0 for s in e.symbols),'no canonical definition or alias'
    assert {s['name']for s in e.symbols if s['binding']==1 and s['index']!=0}=={HELPER},'only new NOTYPE storage identity'
    s=e.symbol[HELPER];sr=symbol_record(e,HELPER)
    assert s['binding']==1 and s['type']==0 and s['size']==0 and s['value']==0 and 0<s['index']<len(e.sections)and e.sections[s['index']]['name']==sec['name']and sr['other']==0,'NOTYPE zero-size default-visibility real-section identity'
    und={s['name']for s in e.symbols if s['name']and s['index']==0}
    assert und=={'__tsl9v4160_ram'},'only real existing RAM dependency'
    assert e.symbol['__tsl9v4160_ram']['type']==e.symbol['__tsl9v4160_ram']['size']==0
    got=Counter((r['section'],r['offset'],r['type'],host.normalized(e,r,plan))for r in e.relocs)
    want=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])for r in plan['relocations'])
    assert got==want and sum(got.values())==7,'exact semantic RELA multiset'
    # Independently decode relocation-bearing raw instructions, without trusting
    # a plan's list of sites or targets. Non-control instructions need no RELA.
    rawwant=Counter();off=0
    while off<96:
        pc=0x901a+off;half=struct.unpack_from('<H',actual['data'],off)[0];width=4 if half&3==3 else 2
        bits=int.from_bytes(actual['data'][off:off+width],'little');typ=None;target=None
        if width==4:
            op=bits&127
            if op==0x17:
                low=struct.unpack_from('<I',actual['data'],off+4)[0]
                assert low&127==0x13 and low>>15&31==bits>>7&31
                target=(pc+host.SX(bits&0xfffff000,32)+host.SX(low>>20,12))&0xffffffff
                rawwant[(sec['name'],off,23,target)]+=1;rawwant[(sec['name'],off+4,24,pc)]+=1
            elif op==0x63:
                typ=16;target=pc+host.SX(((bits>>31)&1)<<12|((bits>>25)&63)<<5|((bits>>8)&15)<<1|((bits>>7)&1)<<11,13)
            elif op==0x6f:
                typ=17;target=pc+host.SX(((bits>>31)&1)<<20|((bits>>21)&1023)<<1|((bits>>20)&1)<<11|((bits>>12)&255)<<12,21)
        elif bits&3==1 and bits>>13 in(1,5,6,7):
            if bits>>13 in(1,5):
                typ=45;target=pc+host.SX(((bits>>12)&1)<<11|((bits>>11)&1)<<4|((bits>>9)&3)<<8|((bits>>8)&1)<<10|((bits>>7)&1)<<6|((bits>>6)&1)<<7|((bits>>3)&7)<<1|((bits>>2)&1)<<5,12)
            else:
                typ=44;target=pc+host.SX(((bits>>12)&1)<<8|((bits>>10)&3)<<3|((bits>>5)&3)<<6|((bits>>3)&3)<<1|((bits>>2)&1)<<5,9)
        if typ is not None:rawwant[(sec['name'],off,typ,target)]+=1
        off+=width
    assert rawwant==got,'raw control/PCREL instruction coverage and target-plus-addend'
    hi=next(r for r in e.relocs if r['type']==23);lo=next(r for r in e.relocs if r['type']==24)
    assert hi['offset']==0x1a and lo['offset']==0x1e and host.normalized(e,hi,plan)==0x2000be08 and host.normalized(e,lo,plan)==0x9034,'actual own-HI LOW and carrier addend'
    return e

def main():
    plan=json.loads((HERE/'plan.json').read_text());cfg=json.loads((HERE/'cfg-proof.json').read_text())
    assert SHA((HERE/'cfg-proof.json').read_bytes())==plan['CFG_review_sha256']
    source=Path(cfg['source']['path']).read_bytes();assert SHA(source)==plan['source_firmware_sha256']==cfg['source']['sha256']
    for pin in cfg['evidence_pins']:assert SHA(Path(pin['path']).read_bytes())==pin['sha256']
    basepath=Path(cfg['baseline_receipt']);assert SHA(basepath.read_bytes())==cfg['baseline_receipt_sha256']==plan['baseline_receipt_sha256'];base=json.loads(basepath.read_text())
    assert len(base['allocations'])==599 and len(base['modes']['c']['undefined_symbols'])==23
    assert plan['code_bytes']==96 and plan['RO_bytes']==0 and len(plan['defined_symbols'])==1 and plan['defined_symbols'][0]['elf_type']==0
    assert plan['canonical_symbols_required_to_remain_UND']==cfg['canonical_symbols_required_to_remain_UND']and len(plan['canonical_symbols_required_to_remain_UND'])==16
    graph=cfg['graphs'][0];rows={n['va']:n for n in graph['instructions']};assert len(rows)==38 and graph['bytes']==96 and graph['hole_bytes']==0
    assert {v for pc,n in rows.items()for v in range(pc,pc+n['bytes'])}==set(range(0x901a,0x907a))
    assert not graph['old_storage_stop_edges']and not graph['outside_edges']and not graph['limits']and not graph['r2_mismatches']
    for old in base['allocations'].values():assert not set(range(0x901a,0x907a))&set(range(old['originalVA'],old['originalVA']+old['bytes']))
    hi,lo=struct.unpack_from('<II',source,0x1034);assert hi&127==0x17 and lo&127==0x13 and hi>>7&31==lo>>15&31==15
    assert (0x9034+host.SX(hi&0xfffff000,32)+host.SX(lo>>20,12))&0xffffffff==0x2000be08
    assert rows[0x9040]['raw_hex']=='d443'and rows[0x9042]['raw_hex']=='81ce'and rows[0x9058]['raw_hex']=='8296'
    assert graph['calls']==[dict(sourcePC=0x9058,register=13,link_register=1,return_address=0x905a)]
    alloc=base['allocations']|{s['name']:s for s in plan['sections']}
    work=HERE/'build'/uuid.uuid4().hex;work.mkdir(parents=True);modes={}
    for mode,lang,std in [('c','c','c11'),('cpp','c++','c++17')]:
        folder=work/mode;folder.mkdir();commands=[]
        flags=[LLVM/'clang.exe','--target=riscv32-unknown-elf','-march=rv32imac','-mabi=ilp32','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror']
        def run(args,label,ok=True):
            p=subprocess.run([str(x)for x in args],cwd=folder,capture_output=True,timeout=60);log=p.stdout+p.stderr;(folder/(label+'.log')).write_bytes(log)
            commands.append(dict(argv=[str(x)for x in args],exit=p.returncode,log_sha256=SHA(log)));assert(p.returncode==0)==ok,(label,log.decode('utf-8','replace'));return log
        obj=folder/'conditional-dispatcher-native.o';run(flags+['-x',lang,'-std='+std,'-c',HERE/'src/conditional_dispatcher_native.c','-o',obj],'compile');e=inspect(obj,plan,source)
        partial=folder/'conditional-dispatcher-partial.o';run([LLVM/'ld.lld.exe','-r',obj,'-o',partial],'partial');inspect(partial,plan,source)
        strict=folder/'STRICT-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',HERE/'component.ld',obj,'-o',strict],'strict',False)
        assert not strict.exists()and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))=={'__tsl9v4160_ram'}
        witness=folder/'ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',HERE/'component.ld','-T',HERE/'address-witness.ld',obj,'-o',witness],'numeric-witness')
        we=host.ELF(witness);sn=plan['sections'][0]['name'];assert we.names[sn]['addr']==0x901a and we.names[sn]['data']==source[0x101a:0x107a]
        baseobj=Path(base['modes'][mode]['integrated_object']);assert SHA(baseobj.read_bytes())==base['modes'][mode]['integrated_sha256'];be=host.ELF(baseobj)
        oldw=host.ELF(basepath.parent/mode/'ADDRESS-WITNESS-ONLY.elf');undmap={n:oldw.symbol[n]['value']for n in base['modes'][mode]['undefined_symbols']}
        merged=folder/'old599-plus-conditional-fragment.o';run([LLVM/'ld.lld.exe','-r',baseobj,obj,'-o',merged],'combine-existing');me=host.ELF(merged)
        assert {s['name']for s in me.symbols if s['name']and s['index']==0}==set(undmap),'all original23 UND preserved'
        for name in plan['canonical_symbols_required_to_remain_UND']:
            s=me.symbol[name];assert s['index']==s['type']==s['size']==0
        for name,a in base['allocations'].items():
            old=be.names[name];new=me.names[name]
            assert all(old[k]==new[k]for k in ('type','flags','size','data')),'old physical allocation unchanged'
        # Compare semantic addresses, not symbol indices, after actual partial linking.
        def normal(elf,r):
            s=r['symbol']
            if s['index']==0:return(undmap[s['name']]if s['name']else 0)+r['addend']
            if s['index']==0xfff1:return s['value']+r['addend']
            return alloc[elf.sections[s['index']]['name']]['originalVA']+s['value']+r['addend']
        oldcounter=Counter((r['section'],r['offset'],r['type'],normal(be,r))for r in be.relocs)
        newcounter=Counter((r['section'],r['offset'],r['type'],normal(me,r))for r in me.relocs)
        added=Counter((r['section'],r['offset'],r['type_number'],r['target_originalVA']+r['addend'])for r in plan['relocations'])
        assert sum(oldcounter.values())==6672 and newcounter==oldcounter+added and sum(newcounter.values())==6679
        for s in be.symbols:
            if s['binding']!=1 or not 0<s['index']<len(be.sections):continue
            ns=me.symbol[s['name']];assert all(s[k]==ns[k]for k in ('value','size','type','binding'))and be.sections[s['index']]['name']==me.sections[ns['index']]['name']
            assert symbol_record(be,s['name'])['other']==symbol_record(me,s['name'])['other']
        ram=me.symbol['__tsl9v4160_ram'];assert ram['type']==1 and ram['size']==35160 and me.sections[ram['index']]['type']==8
        layout=folder/'all-original-layout.ld';layout.write_text('/* ADDRESS-WITNESS ONLY; no firmware output. */\nSECTIONS {\n'+''.join(name+' '+hex(a['originalVA'])+' : { KEEP(*('+name+')) }\n'for name,a in sorted(alloc.items(),key=lambda x:x[1]['originalVA']))+'/DISCARD/ : { *(.comment) *(.note*) }\n}\n')
        numeric=folder/'old23-numeric-addresses.ld';numeric.write_text('/* Numeric bindings do not implement any original UND. */\n'+''.join(n+' = '+hex(va)+';\n'for n,va in sorted(undmap.items())))
        fullstrict=folder/'STRICT-original23-incomplete.elf';log=run([LLVM/'ld.lld.exe','--no-relax','--error-limit=0','-T',layout,merged,'-o',fullstrict],'old23-strict',False)
        assert not fullstrict.exists()and set(re.findall(r'undefined symbol: (\w+)',log.decode('utf-8','replace')))==set(undmap)
        fullw=folder/'COMBINED-ADDRESS-WITNESS-ONLY.elf';run([LLVM/'ld.lld.exe','--no-relax','-T',layout,'-T',numeric,merged,'-o',fullw],'combined-numeric-witness');fe=host.ELF(fullw)
        for name,a in alloc.items():
            if a['kind']=='RAM':continue
            ss=fe.names[name];assert ss['addr']==a['originalVA']and ss['data']==source[a['originalVA']-0x8000:a['originalVA']-0x8000+a['bytes']]
        negatives=[]
        def record(tag,path,**metadata):
            try:inspect(path,plan,source)
            except(AssertionError,KeyError,StopIteration)as exc:reason=str(exc)
            else:raise AssertionError('actual fixture passed: '+tag)
            negatives.append(dict(case=tag,path=str(path),sha256=SHA(path.read_bytes()),rejected_by_same_inspector=True,reason=reason,**metadata))
        sym=symbol_record(e,HELPER)
        for tag,at,fmt,value in [('helper_promoted_FUNC',sym['file_offset']+12,'B',18),('helper_SHN_ABS',sym['file_offset']+14,'H',0xfff1),('helper_nonzero_size',sym['file_offset']+8,'I',96),('helper_nondefault_visibility',sym['file_offset']+13,'B',2)]:
            bad=bytearray(e.raw);struct.pack_into('<'+fmt,bad,at,value);path=folder/(tag+'.negative-fixture');path.write_bytes(bad);actual=symbol_record(host.ELF(path),HELPER);record(tag,path,original_raw_symbol=sym,mutated_raw_symbol=actual)
        for tag,typ,field in [('wrong_HI_addend',23,'addend'),('wrong_LOW_S_type',24,'type'),('wrong_own_HI_anchor_addend',24,'addend'),('wrong_direct_branch_addend',44,'addend'),('missing_control_RELA',16,'type')]:
            row=next(r for r in e.relocs if r['type']==typ);bad=bytearray(e.raw);at=row['record_file_offset']
            if field=='type':info=struct.unpack_from('<I',bad,at+4)[0];struct.pack_into('<I',bad,at+4,(info&~255)|(25 if typ==24 else 0))
            else:struct.pack_into('<i',bad,at+8,row['addend']+2)
            path=folder/(tag+'.negative-fixture');path.write_bytes(bad);record(tag,path)
        bad=bytearray(e.raw);bad[e.names[sn]['offset']]^=1;path=folder/'changed_original_instruction.negative-fixture';path.write_bytes(bad);record('changed_original_instruction',path)
        rs=symbol_record(e,'__tsl9v4160_ram');bad=bytearray(e.raw);struct.pack_into('<I',bad,rs['file_offset']+4,0x20004000);struct.pack_into('<H',bad,rs['file_offset']+14,0xfff1);path=folder/'missing_RAM_ABS_masquerade.negative-fixture';path.write_bytes(bad);record('missing_RAM_numeric_ABS_masquerade',path,mutated_raw_symbol=symbol_record(host.ELF(path),'__tsl9v4160_ram'))
        # An actual same-section alias would resolve the original canonical identity:
        # it must be rejected even though no extra physical byte is introduced.
        alias=folder/'canonical-alias.c';alias.write_text((HERE/'src/conditional_dispatcher_native.c').read_text()+'\n__asm__(".globl '+CANON+'\\n.type '+CANON+',@notype\\n.set '+CANON+','+HELPER+'\\n.size '+CANON+',0\\n");\n')
        aliasobj=folder/'canonical-alias.o';run(flags+['-I',HERE/'src','-x',lang,'-std='+std,'-c',alias,'-o',aliasobj],'compile-canonical-alias');aliaself=host.ELF(aliasobj);ss=aliaself.symbol[CANON];assert ss['index']==aliaself.symbol[HELPER]['index']and ss['value']==0 and ss['type']==ss['size']==0;record('accidental_canonical_same_section_alias',aliasobj,actual_canonical_symbol=ss)
        extra=folder/'canonical-extra-storage.s';extra.write_text('.section .text.unproved,"ax",@progbits\n.globl '+CANON+'\n.type '+CANON+',@notype\n'+CANON+':\n.byte 0\n');eo=folder/'canonical-extra-storage.o';combined=folder/'canonical-extra-storage-combined.o';run(flags[:4]+['-x','assembler','-c',extra,'-o',eo],'compile-extra-storage');run([LLVM/'ld.lld.exe','-r',obj,eo,'-o',combined],'combine-extra-storage');record('extra_storage_and_canonical_definition',combined)
        assert len(negatives)==13 and len({r['path']for r in negatives})==13
        for n in negatives:assert SHA(Path(n['path']).read_bytes())==n['sha256']
        modes[mode]=dict(passed=True,object=str(obj),object_sha256=SHA(obj.read_bytes()),partial_object=str(partial),partial_sha256=SHA(partial.read_bytes()),code_bytes=96,RO_bytes=0,allocation_sections=1,new_NOTYPE_storage_labels=1,FUNC=0,relocations=7,undefined_symbols=['__tsl9v4160_ram'],strict_link_rejected=True,numeric_witness=str(witness),numeric_witness_sha256=SHA(witness.read_bytes()),combined_actual_object=str(merged),combined_actual_object_sha256=SHA(merged.read_bytes()),combined_allocations=600,combined_RELA=6679,combined_undefined_symbols=sorted(undmap),combined_strict_rejected=True,original599_allocations_and6672_semantic_RELA_preserved=True,all_original16_opaque_canonical_symbols_still_NOTYPE0_UND=True,combined_numeric_witness=str(fullw),combined_numeric_witness_sha256=SHA(fullw.read_bytes()),numeric_witness_is_firmware=False,negative_fixture_records=negatives,commands=commands)
    assert modes['c']['object_sha256']==modes['cpp']['object_sha256']and modes['c']['partial_sha256']==modes['cpp']['partial_sha256']and modes['c']['combined_actual_object_sha256']==modes['cpp']['combined_actual_object_sha256']
    names=['src/conditional_dispatcher_native.c','src/conditional_dispatcher_native.h','plan.json','cfg-proof.json','generate-native.py','audit-native.py','component.ld','address-witness.ld']
    result=dict(schema='ID2966-conditional-dispatcher-actual-audit-v1',passed=True,baseline_receipt=str(basepath),baseline_receipt_sha256=SHA(basepath.read_bytes()),source_firmware_sha256=SHA(source),source_files={n:SHA((HERE/n).read_bytes())for n in names},host_parser_sha256=SHA(PARSER.read_bytes()),tools={str(p):SHA(p.read_bytes())for p in [LLVM/'clang.exe',LLVM/'ld.lld.exe']},modes=modes,actual_negative_cases_per_language=13,all_final_original_bytes_equal=True,original_canonical_address_901a_implemented=False,resident_dispatch_ABI_proved=False,new_RAM_allocated=False,target_executed=False,emulation=False,network=False,hardware=False,native_BIN=False,target_ready=False,ota_verified=False)
    (work/'verification.json').write_text(json.dumps(result,indent=2)+'\n');(HERE/'latest-verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(passed=True,code=96,FUNC=0,NOTYPE=1,relocations=7,standalone_UND=1,combined_original_UND=23,negative_per_mode=13,C_CPP_equal=True,receipt=str(work/'verification.json'))))

if __name__=='__main__':main()
