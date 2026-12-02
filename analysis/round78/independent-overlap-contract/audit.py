"""Synthetic RV32 static overlap experiment. Never executes the target.

--run compiles/links authored synthetic fixtures once, saves evidence.
--seal only verifies retained identities and seals six non-build members.
--verify is read-only. No original BIN/canonical/data or network is opened.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
R77=W/"seventy-seventh-round"
BUILD=HERE/"build"
LLVM=Path("C:/Users/locky/AppData/Local/Android/Sdk/ndk/27.1.12297006/toolchains/llvm/prebuilt/windows-x86_64/bin")
GUARDS={}
COMMANDS=[]


def sha(b):return hashlib.sha256(b).hexdigest()


def identity(p):
    p=Path(p).resolve();b=p.read_bytes()
    GUARDS[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b)}
    return b


def load(p):return json.loads(identity(p).decode("utf-8-sig"))


def write(p,j):p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def parser():
    old=R77/"independent-data-integration-review"
    seal=load(old/"final-audit.json")
    assert seal["passed"] and seal["sealed"]
    m=next(m for m in seal["members"] if m["path"]=="audit.py")
    b=identity(old/"audit.py");assert len(b)==m["bytes"] and sha(b)==m["sha256"]
    spec=importlib.util.spec_from_file_location("retained_r77_elf_parser",old/"audit.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.ELF


def command(name,args):
    proc=subprocess.run([str(a) for a in args],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=40)
    out=(proc.stdout+proc.stderr).encode("utf-8")
    log=BUILD/(name+".log");log.write_bytes(out)
    rec={"name":name,"argv":[str(a) for a in args],"actual_exit":proc.returncode,
         "stdout_stderr_log":str(log),"log_bytes":len(out),"log_sha256":sha(out)}
    COMMANDS.append(rec)
    return rec


def compile_c(name,source,lang):
    out=BUILD/(name+".o")
    args=[LLVM/"clang.exe","--target=riscv32-unknown-elf","-march=rv32imac","-mabi=ilp32",
          "-ffreestanding","-fno-builtin","-fno-addrsig","-fno-ident","-fno-lto","-g0","-Oz","-mno-relax",
          "-std=c11" if lang=="c" else "-std=c++17","-x",lang,"-c",source,"-o",out]
    return command(name,args),out


def link(name,objects,script,relocatable=True):
    out=BUILD/(name+(".o" if relocatable else ".elf"))
    args=[LLVM/"ld.lld.exe","-m","elf32lriscv","--no-relax","--fatal-warnings"]
    args += ["-r"] if relocatable else ["--no-undefined","-e","fixture_old_user"]
    args += ["-T",script,"-o",out]+objects
    return command(name,args),out


def synthetic_asm(lines):
    def quoted(s):return '    "'+s.replace("\\","\\\\").replace('"','\\"')+'\\n"'
    return "__asm__(\n"+"\n".join(quoted(s) for s in lines)+"\n);\n"


def retained_metadata(ELF):
    j=load(R77/"unit-c.json");assert j["passed"]
    e=ELF(j["object"],j["object_bytes"],j["object_sha256"])
    # Access section/symbol/relocation metadata only. No data section extraction.
    groups={".rodata."+g["name"]:g for g in j["captured_data_groups"]}
    assert len(groups)==28 and sum(g["bytes"] for g in groups.values())==978
    references=[]
    for r in e.relocs:
        s=r["symbol"]
        if s["section"] in groups:
            references.append({"site_section":r["section"],"site_offset":r["offset"],"reloc_type":r["type"],
                               "target_symbol":s["name"],"target_bind":s["bind"],"target_type":s["type"],
                               "target_input_section":s["section"],"target_section_offset":s["value"],"addend":r["addend"]})
    return {"receipt":str(R77/"unit-c.json"),"object_bytes":j["object_bytes"],"object_sha256":j["object_sha256"],
            "groups":list(groups.values()),"provider_count":j["captured_data_providers"],
            "direct_relocations_to_captured_backing_metadata_only":references,
            "allocated_data_contents_read":False,
            "coverage_limit":"This names known references to admitted backing sections in this one compiled unit, not the whole future link or hidden external pointers."}


def semantic_relocs(e,stage):
    input_origins={".rodata.old_a":4,".rodata.old_b":16,".rodata.new_prefix":0,
                   ".rodata.new_gap":12,".rodata.new_suffix":20,".rodata.union":0}
    fs=e.functions()
    def owner(section,offset):
        candidates=[s for s in fs.values() if s["section"]==section and s["value"]<=offset<s["value"]+s["size"]]
        assert len(candidates)==1,(stage,section,offset)
        return candidates[0]
    normalized=[]
    hi={}
    for r in e.relocs:
        o=owner(r["section"],r["offset"])
        s=r["symbol"]
        point=s["value"]+r["addend"]
        site=[o["name"],r["offset"]-o["value"]]
        if r["type"]==23:
            if s["section_index"]==0:
                assert s["name"]=="fixture_missing_provider"
                target=["UND",s["name"],r["addend"]]
            else:
                assert s["section"] in input_origins,(stage,s)
                target=["synthetic_union_offset",input_origins[s["section"]]+point]
            hi[(r["section"],r["offset"])]=target
        else:
            assert r["type"]==24,(stage,r["type"])
            anchor=owner(s["section"],point)
            target=["HI_anchor",anchor["name"],point-anchor["value"]]
        normalized.append({"site":site,"type":r["type"],"target":target})
    for r in e.relocs:
        if r["type"]==24:
            s=r["symbol"];point=s["value"]+r["addend"]
            assert (s["section"],point) in hi,(stage,"LO12 anchor lacks HI20")
    return sorted(normalized,key=lambda x:(x["site"],x["type"]))


def check_output(ELF,inp,out):
    expected=bytes(range(24))
    group=out.bysection[".rodata.union"]
    assert (group["type"],group["flags"],group["size"],group["align"])==(1,2,24,1)
    actual=out.section_bytes(".rodata.union")
    assert actual==expected
    assert out.section_bytes(".rodata.guard")==bytes(range(160,164))
    assert not any(s["flags"]&3==3 for s in out.sections)
    assert not any(r["section"].startswith(".rodata") for r in out.relocs)
    assert out.undefined()==["fixture_missing_provider"]
    assert len(out.relocs)==12
    providers={"fixture_old_a":(4,8),"fixture_old_b":(16,4),"fixture_new_union":(0,24),"fixture_new_view":(8,10)}
    ps=[]
    for n,(offset,size) in providers.items():
        s=out.named[n]
        assert (s["section"],s["value"],s["size"],s["bind"],s["type"],s["visibility"])==(".rodata.union",offset,size,1,1,0)
        assert out.symbol_bytes(s)==expected[offset:offset+size]
        ps.append({"name":n,"section_offset":offset,"size":size,"GLOBAL_DEFAULT_OBJECT":True})
    fguards=[]
    for name,s in inp.functions().items():
        t=out.functions()[name];a,b=inp.symbol_bytes(s),out.symbol_bytes(t)
        assert a==b and (s["bind"],s["type"],s["visibility"],s["size"])==(t["bind"],t["type"],t["visibility"],t["size"])
        fguards.append({"name":name,"bytes":len(a),"sha256":sha(a)})
    ir,ore=semantic_relocs(inp,"input"),semantic_relocs(out,"output")
    assert ir==ore
    physical_ro=sum(s["size"] for s in out.sections if s["type"]==1 and s["flags"]==2)
    assert physical_ro==28 #24-byte union plus4-byte separate old guard.
    return {"passed":True,"union_bytes":24,"union_sha256":sha(actual),"physical_RO_bytes_including_guard":physical_ro,
            "providers":ps,"functions_unchanged":fguards,"normalized_semantic_relocations":ore,
            "relocations":12,"readonly_data_relocations":0,"true_UND_retained":["fixture_missing_provider"],
            "ELF_type":"ET_REL","serialized_section_address":group["addr"],
            "VMA_or_LMA_or_hardware_proved":False}


def run():
    assert not(HERE/"evidence.json").exists(),"Do not repeat successful producer; seal/verify retained evidence."
    BUILD.mkdir(exist_ok=True)
    ELF=parser()
    tools=[]
    for n in("clang.exe","ld.lld.exe"):
        b=identity(LLVM/n);tools.append({"path":str(LLVM/n),"bytes":len(b),"sha256":sha(b)})
        command(n+"-version",[LLVM/n,"--version"])
    source=identity(HERE/"fixture.c")
    marker=b"/* END_EXACT_OLD_PREFIX */\n"
    cut=source.index(marker)+len(marker)
    prefix=source[:cut]
    old=BUILD/"old.c";old.write_bytes(prefix)
    full=BUILD/"complement.c";full.write_bytes(source)
    assert full.read_bytes().startswith(old.read_bytes())
    ld=identity(HERE/"layout.ld").decode("utf-8")
    wrong=BUILD/"wrong-order.ld"
    a="    KEEP(*(.rodata.old_a))\n    KEEP(*(.rodata.new_gap))"
    b="    KEEP(*(.rodata.new_gap))\n    KEEP(*(.rodata.old_a))"
    assert a in ld;wrong.write_text(ld.replace(a,b),encoding="utf-8")
    duplicate_ld=BUILD/"duplicate.ld"
    duplicate_ld.write_text(ld.replace("    KEEP(*(.rodata.new_suffix))","    KEEP(*(.rodata.new_suffix))\n    KEEP(*(.rodata.full_duplicate))"),encoding="utf-8")
    dup=BUILD/"duplicate.c"
    dup.write_text(synthetic_asm([".section .rodata.full_duplicate,\"a\",@progbits",".byte "+",".join(map(str,range(24)))]),encoding="utf-8")
    bad=BUILD/"bad-byte.c"
    assert source.count(b".byte 0,1,2,3")==1
    bad.write_bytes(source.replace(b".byte 0,1,2,3",b".byte 99,1,2,3"))
    reassigned=BUILD/"reassigned.c"
    reassigned.write_bytes(prefix+synthetic_asm([
        ".section .rodata.full_union,\"a\",@progbits","fixture_full_union:",
        ".byte "+",".join(map(str,range(24))),
        ".set fixture_old_a,fixture_full_union+4",".set fixture_old_b,fixture_full_union+16",
    ]).encode("utf-8"))
    discard=BUILD/"discard.ld"
    discard.write_text('SECTIONS { .text : { *(.text.*) } .rodata.union : { KEEP(*(.rodata.full_union)) } .guard : { KEEP(*(.rodata.old_guard)) } /DISCARD/ : { *(.rodata.old_a) *(.rodata.old_b) *(.comment) } }\n',encoding="utf-8")
    result={"schema":"R78-synthetic-static-overlap-experiment-v1","passed":True,"target_ready":False,
            "scope":"synthetic static compiler/linker experiment; no original payload selected/read",
            "retained_R77_metadata":retained_metadata(ELF),"tools":tools,
            "source_prefix":{"bytes":len(prefix),"sha256":sha(prefix),"full_source_bytes":len(source),"prefix_exact":True},
            "partition":[[0,4,"new_prefix"],[4,12,"old_a"],[12,16,"new_gap"],[16,20,"old_b"],[20,24,"new_suffix"]],
            "new_payload_admission":False,"native_BIN_produced":False,"target_executed":False,"emulation":False,"network":False,"hardware":False,
            "languages":{}}
    assert [x for start,end,_ in result["partition"] for x in range(start,end)]==list(range(24))
    for lang in("c","c++"):
        key="c" if lang=="c" else "cpp"
        c,oldobj=compile_c(key+"-old",old,lang);assert c["actual_exit"]==0
        c,obj=compile_c(key+"-complement",full,lang);assert c["actual_exit"]==0
        i=ELF(obj)
        # Old compiled backing fragments and old code remain present in the
        # appended object, not merely source-text guards.
        oi=ELF(oldobj)
        for name in(".rodata.old_a",".rodata.old_b",".rodata.old_guard"):
            assert oi.section_bytes(name)==i.section_bytes(name)
        for name,s in oi.functions().items():
            assert oi.symbol_bytes(s)==i.symbol_bytes(i.functions()[name])
        c,output=link(key+"-coalesced",[obj],HERE/"layout.ld");assert c["actual_exit"]==0
        linked=ELF(output)
        proof=check_output(ELF,i,linked)
        input_views=[{"name":n,"section":i.named[n]["section"],"offset":i.named[n]["value"],"size":i.named[n]["size"],
                      "input_section_bytes":i.bysection[i.named[n]["section"]]["size"]} for n in("fixture_new_union","fixture_new_view")]
        assert all(x["offset"]+x["size"]>x["input_section_bytes"] for x in input_views)
        rc,reobj=compile_c(key+"-append-reassignment",reassigned,lang)
        reassignment={"compiler_exit":rc["actual_exit"],"compile_succeeded":rc["actual_exit"]==0}
        if rc["actual_exit"]==0:
            lc,reout=link(key+"-discard-old",[reobj],discard)
            reassignment["discard_link_exit"]=lc["actual_exit"]
            reassignment["discard_link_succeeded"]=lc["actual_exit"]==0
        wc,_=link(key+"-wrong-order",[obj],wrong);assert wc["actual_exit"]!=0
        dc,dupobj=compile_c(key+"-duplicate-data",dup,lang);assert dc["actual_exit"]==0
        dl,_=link(key+"-duplicate-allocation",[obj,dupobj],duplicate_ld);assert dl["actual_exit"]!=0
        bc,badobj=compile_c(key+"-bad-byte",bad,lang);assert bc["actual_exit"]==0
        bl,badout=link(key+"-bad-byte-linked",[badobj],HERE/"layout.ld");assert bl["actual_exit"]==0
        wrongbytes=ELF(badout).section_bytes(".rodata.union")
        assert wrongbytes!=bytes(range(24))
        strict,_=link(key+"-strict-final",[obj],HERE/"layout.ld",False)
        assert strict["actual_exit"]!=0
        diagnostic=(BUILD/(key+"-strict-final.log")).read_text(encoding="utf-8")
        assert "fixture_missing_provider" in diagnostic and "undefined symbol" in diagnostic
        result["languages"][key]={"passed":True,"positive":proof,"intermediate_input_provider_views":input_views,
                                  "append_reassignment_discard_trial":reassignment,
                                  "negative_checks":{"wrong_order_link_rejected":True,"duplicate_allocation_link_rejected":True,
                                                     "wrong_byte_link_succeeded_but_content_checker_rejected":True,
                                                     "strict_final_rejected_actual_missing_provider":True},
                                  "objects":[{"path":str(p),"bytes":len(identity(p)),"sha256":sha(p.read_bytes())} for p in(oldobj,obj,output,badout)]}
    # The public experiment is deterministic apart from generated file paths.
    result["commands"]=COMMANDS
    result["command_count"]=len(COMMANDS)
    result["input_guards"]=sorted(GUARDS.values(),key=lambda x:x["path"])
    result["all_targets_were_compile_or_link_only"]=True
    write(HERE/"evidence.json",result)
    print(json.dumps({"passed":True,"languages":2,"commands":len(COMMANDS),"positive_union_bytes":24,
                      "actual_strict_rejections":2,"target_ready":False}))


def verify_evidence(e):
    for x in e["input_guards"]:
        b=Path(x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"],x["path"]
    for x in e["commands"]:
        b=Path(x["stdout_stderr_log"]).read_bytes();assert len(b)==x["log_bytes"] and sha(b)==x["log_sha256"]
    assert e["passed"] and len(e["languages"])==2


def initializer_extension():
    """One additional, separately retained synthetic matrix; no rerun of --run."""
    assert not(HERE/"final-audit.json").exists()
    e=json.loads((HERE/"evidence.json").read_text(encoding="utf-8"));verify_evidence(e)
    assert "initializer_extension" not in e,"Do not repeat successful extension"
    GUARDS.update({x["path"]:x for x in e["input_guards"]})
    ELF=parser()
    source=(HERE/"fixture.c").read_bytes();mark=b"/* END_EXACT_OLD_PREFIX */\n";cut=source.index(mark)+len(mark)
    prefix=source[:cut]
    main=BUILD/"init-main.c"
    main.write_bytes(prefix+synthetic_asm([
        ".option push",".option norvc",".option norelax",
        ".section .rodata.ext_prefix,\"a\",@progbits",".global fixture_extended_union",".type fixture_extended_union,@object",
        "fixture_extended_union:",".byte 0,1,2,3",".size fixture_extended_union,48",
        ".section .rodata.ext_gap12,\"a\",@progbits",".byte 12,13,14,15",
        ".section .rodata.ext_gap20,\"a\",@progbits",".byte 20,21,22,23",
        ".section .rodata.ext_initializer,\"a\",@progbits",".global fixture_data_load",".type fixture_data_load,@object",
        "fixture_data_load:",".byte 24,25,26,27",".size fixture_data_load,4",
        ".section .rodata.ext_gap28,\"a\",@progbits",".byte 28,29,30,31",
        ".section .rodata.ext_tail40,\"a\",@progbits",".byte 40,41,42,43,44,45,46,47",
        ".global fixture_extended_view",".type fixture_extended_view,@object",
        ".set fixture_extended_view,fixture_backing_a+4",".size fixture_extended_view,34",
        ".section .text.extended_user,\"ax\",@progbits",".global fixture_extended_user",".type fixture_extended_user,@function",
        "fixture_extended_user:",".Lext_hi:","auipc a3,%pcrel_hi(fixture_extended_union)","addi a3,a3,%pcrel_lo(.Lext_hi)",
        ".Lext_view_hi:","auipc a4,%pcrel_hi(fixture_extended_view)","addi a4,a4,%pcrel_lo(.Lext_view_hi)",
        "ret",".size fixture_extended_user,.-fixture_extended_user",".option pop",
    ]).encode("utf-8"))
    initializer=synthetic_asm([
        ".section .rodata.init_image,\"a\",@progbits",".global fixture_data_load",".type fixture_data_load,@object",
        "fixture_data_load:",".byte 24,25,26,27",".size fixture_data_load,4",
    ]).encode("utf-8")
    ram_only=synthetic_asm([
        ".option push",".option norvc",".option norelax",
        ".section .bss.runtime_ram,\"aw\",@nobits",".global fixture_data_start",".type fixture_data_start,@object",
        "fixture_data_start:",".space 4",".size fixture_data_start,4",".space 8",
        ".global fixture_bss_end","fixture_bss_end:",
        ".section .text.copy_operands,\"ax\",@progbits",".global fixture_copy_operands",".type fixture_copy_operands,@function",
        "fixture_copy_operands:",".Lload_hi:","auipc a0,%pcrel_hi(fixture_data_load)","addi a0,a0,%pcrel_lo(.Lload_hi)",
        ".Lstart_hi:","auipc a1,%pcrel_hi(fixture_data_start)","addi a1,a1,%pcrel_lo(.Lstart_hi)",
        ".Lstack_hi:","auipc a2,%pcrel_hi(fixture_stack_top)","addi a2,a2,%pcrel_lo(.Lstack_hi)",
        "ret",".size fixture_copy_operands,.-fixture_copy_operands",".option pop",
    ]).encode("utf-8")
    oldmem=BUILD/"init-memory-old.c";oldmem.write_bytes(initializer+ram_only)
    newmem=BUILD/"init-memory-ram-only.c";newmem.write_bytes(ram_only)
    assert oldmem.read_bytes()[len(initializer):]==newmem.read_bytes()
    table_lines=[".section .rodata.old_semantic,\"a\",@progbits",".global fixture_switch_table",".type fixture_switch_table,@object","fixture_switch_table:"]
    for target in("fixture_old_user","fixture_extended_user"):
        table_lines += [".reloc .,R_RISCV_ADD32,"+target,".reloc .,R_RISCV_SUB32,fixture_copy_operands",".word 0"]
    table_lines += [".size fixture_switch_table,8"]
    table=BUILD/"init-semantic-table.c";table.write_text(synthetic_asm(table_lines),encoding="utf-8")
    frozen=BUILD/"init-frozen-table.c"
    frozen.write_text(synthetic_asm([".section .rodata.old_semantic,\"a\",@progbits",".global fixture_switch_table",".type fixture_switch_table,@object","fixture_switch_table:",".word 0,0",".size fixture_switch_table,8"]),encoding="utf-8")
    script=BUILD/"initializer.ld"
    script.write_text('''SECTIONS {
 .text 0x3000 : { *(.text.old_user) *(.text.extended_user) *(.text.copy_operands) }
 .rodata.union 0x1000 : ALIGN(1) {
  KEEP(*(.rodata.ext_prefix)) KEEP(*(.rodata.old_a)) KEEP(*(.rodata.ext_gap12)) KEEP(*(.rodata.old_b))
  KEEP(*(.rodata.ext_gap20)) KEEP(*(.rodata.ext_initializer)) KEEP(*(.rodata.ext_gap28))
  KEEP(*(.rodata.old_semantic)) KEEP(*(.rodata.ext_tail40))
 }
 .rodata.guard 0x2000 : { KEEP(*(.rodata.old_guard)) }
 .bss.runtime_ram 0x4000 (NOLOAD) : { KEEP(*(.bss.runtime_ram)) }
 /DISCARD/ : { *(.comment) *(.note.GNU-stack) }
}
ASSERT(SIZEOF(.rodata.union)==48,"union must allocate each source origin once")
ASSERT(fixture_data_load==ADDR(.rodata.union)+24,"initializer load origin changed")
ASSERT(fixture_switch_table==ADDR(.rodata.union)+32,"semantic table origin changed")
ASSERT(fixture_data_start==ADDR(.bss.runtime_ram),"copy destination changed")
ASSERT(fixture_bss_end==ADDR(.bss.runtime_ram)+12,"RAM extent changed")
''',encoding="utf-8")
    platform_script=BUILD/"initializer-platform.ld"
    platform_script.write_text("\n".join(line for line in script.read_text(encoding="utf-8").splitlines()
                                          if not line.startswith(("ASSERT(fixture_data_start","ASSERT(fixture_bss_end")))+"\n",encoding="utf-8")
    origins={".rodata.old_a":4,".rodata.old_b":16,".rodata.ext_prefix":0,".rodata.ext_gap12":12,
             ".rodata.ext_gap20":20,".rodata.ext_initializer":24,".rodata.init_image":24,
             ".rodata.ext_gap28":28,".rodata.old_semantic":32,".rodata.ext_tail40":40,".rodata.union":0}
    def relations(obj):
        fs=obj.functions()
        def owner(sec,point):
            matches=[s for s in fs.values() if s["section"]==sec and s["value"]<=point<s["value"]+s["size"]]
            assert len(matches)==1,(sec,point)
            return matches[0]
        rows=[]
        for r in obj.relocs:
            s=r["symbol"];p=s["value"]+r["addend"]
            if r["section"] in origins:site=["union",origins[r["section"]]+r["offset"]]
            else:
                o=owner(r["section"],r["offset"]);site=[o["name"],r["offset"]-o["value"]]
            if r["type"] in(35,39):target=["code_symbol",s["name"],r["addend"]]
            elif r["type"]==24:
                o=owner(s["section"],p);target=["HI_anchor",o["name"],p-o["value"]]
            else:
                assert r["type"]==23
                if s["name"] in("fixture_missing_provider","fixture_stack_top"):target=["UND",s["name"],r["addend"]]
                elif s["name"]=="fixture_data_load":target=["union",24+r["addend"]]
                elif s["name"]=="fixture_data_start":target=["RAM",r["addend"]]
                else:target=["union",origins[s["section"]]+p]
            rows.append({"site":site,"type":r["type"],"target":target})
        return rows
    expected=bytes(range(32))+bytes(8)+bytes(range(40,48))
    ext={"passed":True,"synthetic_initializer_bytes":4,"synthetic_union_bytes":48,"synthetic_semantic_table_bytes":8,
         "memory_source_refactor":{"old_source_bytes":len(initializer+ram_only),"old_sha256":sha(initializer+ram_only),
                                    "deleted_exact_initializer_prefix_bytes":len(initializer),"deleted_sha256":sha(initializer),
                                    "RAM_and_copy_consumer_tail_exactly_preserved":True,"whole_old_memory_prefix_preserved":False},
         "languages":{}}
    for lang in("c","c++"):
        key="c" if lang=="c" else "cpp";objects=[]
        for nm,src in(("main",main),("table",table),("memory-old",oldmem),("memory-ram",newmem),("frozen-table",frozen)):
            c,o=compile_c(key+"-init-"+nm,src,lang);assert c["actual_exit"]==0;objects.append(o)
        mainobj,tableobj,oldmemobj,memobj,frozenobj=objects
        c,platform=link(key+"-init-platform",[mainobj,tableobj],platform_script);assert c["actual_exit"]==0
        p=ELF(platform);assert p.section_bytes(".rodata.union")==expected
        c,final=link(key+"-init-memory",[platform,memobj],script);assert c["actual_exit"]==0
        f=ELF(final);assert f.section_bytes(".rodata.union")==expected
        assert len(f.relocs)==22 and sorted(r["type"] for r in f.relocs).count(35)==2 and sorted(r["type"] for r in f.relocs).count(39)==2
        merged=[]
        for obj in(mainobj,tableobj,memobj):merged.extend(relations(ELF(obj)))
        assert sorted(merged,key=str)==sorted(relations(f),key=str)
        assert f.undefined()==["fixture_missing_provider","fixture_stack_top"]
        for name,sec,value,size in[("fixture_data_load",".rodata.union",24,4),("fixture_data_start",".bss.runtime_ram",0,4),("fixture_switch_table",".rodata.union",32,8)]:
            s=f.named[name];assert(s["section"],s["value"],s["size"],s["bind"],s["type"],s["visibility"])==(sec,value,size,1,1,0)
        assert f.bysection[".bss.runtime_ram"]["type"]==8 and f.bysection[".bss.runtime_ram"]["size"]==12
        assert sum(s["size"] for s in f.sections if s["type"]==1 and s["flags"]==2)==52
        old_memory=ELF(oldmemobj);new_memory=ELF(memobj)
        assert f.symbol_bytes(f.named["fixture_data_load"])==old_memory.symbol_bytes(old_memory.named["fixture_data_load"])
        for name,s in old_memory.functions().items():
            assert old_memory.symbol_bytes(s)==new_memory.symbol_bytes(new_memory.functions()[name])==f.symbol_bytes(f.functions()[name])
        duplicate,_=link(key+"-init-duplicate-definition",[platform,oldmemobj],script);assert duplicate["actual_exit"]!=0
        raw,copied=link(key+"-init-frozen-byte-table",[mainobj,frozenobj,memobj],script);assert raw["actual_exit"]==0
        z=ELF(copied);assert z.section_bytes(".rodata.union")==expected and len(z.relocs)==18
        assert sorted(relations(z),key=str)!=sorted(relations(f),key=str)
        strict,_=link(key+"-init-strict-final",[platform,memobj],script,False);assert strict["actual_exit"]!=0
        log=(BUILD/(key+"-init-strict-final.log")).read_text(encoding="utf-8")
        assert "fixture_missing_provider" in log and "fixture_stack_top" in log
        ext["languages"][key]={"passed":True,"platform_data_load_prebound":True,"memory_init_definition_removed":True,
                               "initializer_exact_bytes_preserved":True,"load_OBJECT_size":4,"destination_OBJECT_size":4,
                               "load_is_RO_destination_is_NOBITS":True,"union_RO_bytes":48,"total_RO_with_guard":52,
                               "relocations":22,"ADD32":2,"SUB32":2,"all_semantic_relocations_preserved":True,
                               "true_UND":f.undefined(),"strict_final_rejected":True,
                               "duplicate_initializer_global_definition_rejected":True,
                               "identical_raw_table_bytes_without_ADD_SUB_relocations_rejected_by_checker":True,
                               "final_object":{"path":str(final),"bytes":len(identity(final)),"sha256":sha(final.read_bytes())}}
    # Read only public source/metadata paths named in the retained memory receipt.
    mj=load(R77/"memory-c.json")
    selected=[]
    for path,digest in mj["source_sha256"].items():
        if any(path.replace("\\\\","\\").endswith(n) for n in("src\\target_runtime_memory.c","src\\target_runtime_memory.h","layout\\runtime-memory.json")):
            b=identity(Path(path.replace("\\\\","\\")));assert sha(b)==digest
            selected.append({"path":str(Path(path.replace("\\\\","\\"))),"bytes":len(b),"sha256":sha(b)})
    ext["R77_memory_source_locations_from_receipt"]=selected
    ext["R77_initializer_producer_metadata_only"]={k:mj[k] for k in("initializer_bytes","initializer_sha256","aliases_bound","ram_nobits_bytes")}
    # Inspect the dangerous discard result already produced in the first matrix.
    discard_results={}
    for key in("c","cpp"):
        d=ELF(BUILD/(key+"-discard-old.o"))
        r=next(r for r in d.relocs if r["type"]==23 and r["offset"]==16)
        s=r["symbol"];assert s["index"]==0 and s["section_index"]==0 and r["addend"]==2
        discard_results[key]={"linker_exit":0,"checker_rejected":True,"site_old_user_offset":16,
                              "original_semantic_union_offset":6,"actual_symbol_index":0,
                              "actual_symbol_section":0,"actual_addend":2,
                              "reason":"Local backing target was discarded; global aliases remaining correct did not preserve this relocation."}
    e["discard_strategy_counterexample"]=discard_results
    e["initializer_extension"]=ext
    e["commands"].extend(COMMANDS);e["command_count"]=len(e["commands"])
    e["input_guards"]=sorted(GUARDS.values(),key=lambda x:x["path"])
    write(HERE/"evidence.json",e)
    print(json.dumps({"passed":True,"new_commands":len(COMMANDS),"total_commands":len(e["commands"]),
                      "initializer_languages":2,"semantic_ADD_SUB_pairs":2,"discard_semantic_counterexamples":2,"target_ready":False}))


def seal():
    assert not(HERE/"final-audit.json").exists()
    e=json.loads((HERE/"evidence.json").read_text(encoding="utf-8"));verify_evidence(e)
    assert e["initializer_extension"]["passed"] and len(e["commands"])==44
    # Post-producer readback of every retained synthetic command input/output.
    # This is not a claim that the initial producer had pre-run source guards.
    extra={}
    for command_record in e["commands"]:
        for arg in command_record["argv"]:
            p=Path(arg)
            if p.suffix.lower() in(".c",".ld",".o",".elf") and p.is_file():
                b=p.read_bytes();extra[str(p.resolve())]={"path":str(p.resolve()),"bytes":len(b),"sha256":sha(b)}
    prior={x["path"]:x for x in e["input_guards"]}
    for p,x in extra.items():
        if p in prior:assert prior[p]==x
        prior[p]=x
    e["post_producer_fixture_input_output_readback"]={"passed":True,"files":len(extra),
        "binding":"actual retained synthetic command paths after completed producers; no producer rerun"}
    e["input_guards"]=sorted(prior.values(),key=lambda x:x["path"])
    write(HERE/"evidence.json",e)
    verify_evidence(e)
    members=[]
    for n in("README.md","audit.py","fixture.c","layout.ld","evidence.json"):
        b=(HERE/n).read_bytes();members.append({"path":n,"bytes":len(b),"sha256":sha(b)})
    write(HERE/"final-audit.json",{"schema":"R78-independent-overlap-contract-seal-v1","passed":True,"sealed":True,
                                  "phase":"synthetic static R78 research only; retained R77 metadata baseline",
                                  "members":members,"input_guards":e["input_guards"],"non_build_files_including_this_receipt":6,
                                  "findings":[],"target_ready":False,"target_executed":False,"stop_after_seal":True})
    verify()


def verify():
    s=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"))
    for x in s["members"]:
        b=(HERE/x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    verify_evidence(json.loads((HERE/"evidence.json").read_text(encoding="utf-8")))
    names=sorted(p.name for p in HERE.iterdir() if p.is_file())
    assert names==sorted([x["path"] for x in s["members"]]+["final-audit.json"])
    b=(HERE/"final-audit.json").read_bytes()
    print(json.dumps({"passed":True,"non_build_files":len(names),"final_audit_bytes":len(b),"final_audit_sha256":sha(b),"target_ready":False}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--run",action="store_true");p.add_argument("--initializer",action="store_true");p.add_argument("--seal",action="store_true");p.add_argument("--verify",action="store_true");a=p.parse_args()
    assert sum((a.run,a.initializer,a.seal,a.verify))==1
    if a.run:run()
    elif a.initializer:initializer_extension()
    elif a.seal:seal()
    else:verify()
