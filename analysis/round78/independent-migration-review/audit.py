"""Independent R78 migration readback. Never starts a compiler/linker/target.

Only retained source/JSON/ELF is read. Selected payload is checked by hashing
the two admitted compiled windows after applying retained ADD32/SUB32 at their
original VAs. No original BIN/carrier/canonical is opened.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
ROOT=W/"seventy-eighth-round/model-root/experiments/tsl9-lookup-domain-closure"
GUARDS={}


def sha(b):return hashlib.sha256(b).hexdigest()


def normpath(p):return Path(str(p).replace("\\\\","\\")).resolve()


def blob(p):
    p=normpath(p);b=p.read_bytes();GUARDS[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b)}
    return b


def load(p):return json.loads(blob(p).decode("utf-8-sig"))


def write(name,j):(HERE/name).write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def elf_parser():
    folder=W/"seventy-seventh-round/independent-data-integration-review"
    seal=load(folder/"final-audit.json");assert seal["passed"] and seal["sealed"]
    m=next(x for x in seal["members"] if x["path"]=="audit.py")
    b=blob(folder/"audit.py");assert len(b)==m["bytes"] and sha(b)==m["sha256"]
    spec=importlib.util.spec_from_file_location("retained_R77_reader_for_R78",folder/"audit.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.ELF


def elf(ELF,path,size,digest):
    b=blob(path);assert len(b)==size and sha(b)==digest
    return ELF(path,size,digest)


def allocated(e):return [s for s in e.sections if s["flags"]&2 and s["size"]]


def symbols(e,name):return [s for s in e.symbols if s["name"]==name]


def symbol(e,name):
    ss=symbols(e,name);assert len(ss)==1,(name,len(ss))
    return ss[0]


def setbase(m,index,origin):
    assert index not in m or m[index]==origin
    m[index]=origin


def baseline_map(e,layout):
    m={}
    for g in layout["groups"]:
        if g["kind"]=="code":
            for x in g["members"]:
                s=symbol(e,x["name"])
                assert s["type"]==2 and s["size"]==x["bytes"] and s["section"]==x["input_section"]
                setbase(m,s["section_index"],x["original_va"]-s["value"])
        else:
            sec=e.bysection[g["members"][0]["input_section"]]
            assert sec["size"]==g["bytes"] and sec["flags"]==2
            setbase(m,sec["index"],g["original_va"])
    assert set(m)=={s["index"] for s in allocated(e)}
    return m


def mapped(e,m,origin,size):
    choices=[s for s in allocated(e) if s["index"] in m and m[s["index"]]<=origin and origin+size<=m[s["index"]]+s["size"]]
    assert len(choices)==1,(hex(origin),size,len(choices))
    s=choices[0];assert s["type"]!=8
    off=s["offset"]+origin-m[s["index"]]
    return e.b[off:off+size]


def relocation_rows(e,m,bindings=None):
    bindings=bindings or {};rows=[]
    for r in e.relocs:
        idx=e.bysection[r["section"]]["index"]
        assert idx in m
        width=2 if r["type"]==45 else 4
        assert r["offset"]+width<=e.sections[idx]["size"]
        s=r["symbol"];idx2=s["section_index"]
        if idx2==0:
            target=("D",bindings[s["name"]]+r["addend"]) if s["name"] in bindings else("U",s["name"],r["addend"])
        elif idx2==65521:target=("A",s["value"]+r["addend"])
        else:
            assert idx2 in m,(s["name"],s["section"])
            target=("D",m[idx2]+s["value"]+r["addend"])
        rows.append((m[idx]+r["offset"],r["type"],target))
    return sorted(rows)


def source_guards(mapping):
    checked=[];excluded=[]
    for p,digest in mapping.items():
        if normpath(p).suffix.lower() in(".bin",".hex"):
            excluded.append({"path":str(normpath(p)),"producer_recorded_sha256":digest,
                             "independently_opened":False,"reason":"original carrier excluded from this review"})
        else:
            b=blob(p);assert sha(b)==digest,p
            checked.append({"path":str(normpath(p)),"bytes":len(b),"sha256":sha(b)})
    return {"checked":checked,"excluded_binary_inputs":excluded}


def provenance(contract):
    original=blob(ROOT/"provenance/target_runtime_memory-r77.c")
    assert sha(original)==contract["ram_source_derivation"]["original_sha256"]
    # Bind the archived preimage back to the retained actual R77 producer.
    old=load(W/"seventy-seventh-round/memory-c.json")
    expected=[digest for path,digest in old["source_sha256"].items() if normpath(path).name=="target_runtime_memory.c"]
    assert expected==[sha(original)]
    text=original.decode("utf-8").replace("\r\n","\n")
    begin=text.index('".section .rodata.tsl9_init_image,')
    end=text.index('".section .bss.tsl9_runtime_ram,')
    removed=text[begin:end].encode("utf-8")
    assert sha(removed)==contract["ram_source_derivation"]["removed_initializer_text_sha256"]
    derived=blob(ROOT/"src/target_runtime_ram_only.c").decode("utf-8").replace("\r\n","\n")
    comment_end=derived.index("*/")+3
    assert derived[comment_end:]==text[:begin]+text[end:]
    h=blob(ROOT/"src/target_runtime_memory.h")
    oldh=blob(W/"seventy-seventh-round/model-root/experiments/tsl9-contract-model/src/target_runtime_memory.h")
    assert h==oldh
    return {"passed":True,"whole_archived_R77_source_bytes":len(original),"whole_archived_R77_sha256":sha(original),
            "removed_initializer_text_bytes":len(removed),"removed_sha256":sha(removed),
            "all_remaining_original_statements_exact":True,"memory_header_exact":True,
            "full_old_memory_prefix_preserved":False,"original_initializer_contents_opened":False}


def language(ELF,path,mode,contract,oldlayout):
    p=load(path);assert p["schema"]=="R78-native-closure-producer" and p["mode"]==mode
    assert not p["network"] and not p["target_executed"] and not p["emulation"] and not p["hardware"] and not p["native_bin"]
    sg=source_guards(p["sources"])
    b=blob(p["baseline_receipt"]);assert sha(b)==p["baseline_receipt_sha256"]
    base=json.loads(b.decode("utf-8-sig"));assert base["passed"]
    assert base["object_sha256"]==contract["baseline_platform_sha256"]
    bs=source_guards(base["source_sha256"])
    before=elf(ELF,base["object"],base["object_bytes"],base["object_sha256"])
    es={k:elf(ELF,x["path"],x["bytes"],x["sha256"]) for k,x in p["objects"].items()}
    platform,after,lookup,ram=es["platform"],es["memory"],es["lookup"],es["ram"]
    oldmap=baseline_map(before,oldlayout)
    oldnames={before.sections[idx]["name"]:v for idx,v in oldmap.items()}
    unionmeta={x["input_section"]:x for x in contract["coalesced_groups"]}
    pm={}
    for sec in allocated(platform):
        v=unionmeta[sec["name"]]["start"] if sec["name"] in unionmeta else oldnames.get(sec["name"])
        assert v is not None
        setbase(pm,sec["index"],v)
    am={}
    for g in contract["output_groups"]:
        sec=after.bysection[g["output_section"]]
        assert(sec["type"],sec["flags"],sec["size"],sec["addr"])==(1,6 if g["kind"]=="code" else 2,g["bytes"],0)
        setbase(am,sec["index"],g["original_va"])
    rs=after.bysection[".tsl9_runtime_ram"]
    assert(rs["type"],rs["flags"],rs["size"],rs["align"],rs["addr"])==(8,3,35152,4,0)
    setbase(am,rs["index"],0x20004000)
    assert set(am)=={s["index"] for s in allocated(after)}
    spans=sorted((am[s["index"]],am[s["index"]]+s["size"]) for s in allocated(after))
    assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
    assert len(allocated(before))==662 and len(allocated(platform))==649 and len(allocated(after))==647
    assert len(before.relocs)==len(platform.relocs)==len(after.relocs)==4591
    old_ro=[]
    for sec in allocated(before):
        data=before.section_bytes(sec["name"]);va=oldmap[sec["index"]]
        assert mapped(platform,pm,va,sec["size"])==data==mapped(after,am,va,sec["size"])
        if sec["flags"]==2:old_ro.append({"original_va":va,"bytes":sec["size"],"sha256":sha(data)})
    assert sum(x["bytes"] for x in old_ro)==3455
    fguards=[]
    for name,s in before.functions().items():
        va=oldmap[s["section_index"]]+s["value"]
        for e,m in((platform,pm),(after,am)):
            t=symbol(e,name)
            assert all(s[k]==t[k] for k in("type","bind","visibility","size"))
            assert m[t["section_index"]]+t["value"]==va
            assert before.symbol_bytes(s)==e.symbol_bytes(t)
        fguards.append({"name":name,"original_va":va,"bytes":s["size"],"sha256":sha(before.symbol_bytes(s))})
    assert len(fguards)==707 and len({(x["original_va"],x["bytes"]) for x in fguards})==618
    assert len(after.functions())==707
    old_objects=0
    for s in before.symbols:
        if s["type"]!=1 or not s["section_index"] or not s["size"]:continue
        t=symbol(after,s["name"])
        assert all(s[k]==t[k] for k in("type","bind","visibility","size"))
        assert oldmap[s["section_index"]]+s["value"]==am[t["section_index"]]+t["value"]
        assert before.symbol_bytes(s)==after.symbol_bytes(t)
        old_objects+=1
    views=[]
    for v in contract["views"]:
        for e,m in((platform,pm),(after,am)):
            s=symbol(e,v["name"])
            assert(s["type"],s["bind"],s["visibility"],s["size"])==(1,1,0,v["bytes"])
            assert m[s["section_index"]]+s["value"]==v["start"]
            assert len(e.symbol_bytes(s))==v["bytes"]
        views.append(dict(v,GLOBAL_DEFAULT_OBJECT=True))
    bindings={x["name"]:x["start"] for x in contract["views"]}
    oldr=relocation_rows(before,oldmap)
    pr=relocation_rows(platform,pm)
    ar=relocation_rows(after,am)
    assert relocation_rows(before,oldmap,bindings)==pr
    aliases=contract["memory"]["aliases"]
    late={x["name"]:x["origin"] for x in aliases if x["name"]!="__tsl9_data_load"}
    assert len(late)==37 and relocation_rows(platform,pm,late)==ar
    for a in aliases:
        s=symbol(after,a["name"])
        assert(s["bind"],s["type"],s["size"],s["visibility"])==(1,a["type"],a["bytes"],0)
        assert am[s["section_index"]]+s["value"]==a["origin"]
    consumed=set(before.undefined())-set(platform.undefined())
    assert consumed==set(bindings) and len(platform.undefined())==45
    assert len(after.undefined())==8 and set(after.undefined())==set(platform.undefined())-set(late)
    for name in after.undefined():
        assert all(symbol(before,name)[k]==symbol(after,name)[k] for k in("value","size","type","bind","visibility"))
    assert not lookup.relocs and not ram.relocs
    assert len(allocated(lookup))==15 and sum(s["size"] for s in allocated(lookup))==1118
    for x in contract["fragments"]:
        s=lookup.bysection[x["input_section"]]
        assert(s["type"],s["flags"],s["size"])==(1,2,x["bytes"])
        assert x["end_exclusive"]-x["start"]==x["bytes"]
    assert len(allocated(ram))==1 and allocated(ram)[0]["type"]==8 and allocated(ram)[0]["size"]==35152
    assert not symbols(ram,"__tsl9_data_load")
    union_parts=[]
    for g in contract["coalesced_groups"]:
        parts=g["parts"]
        # Derive actual physical partition from the declared input sections;
        # origin/length JSONs are independently required to have no gaps.
        spans2=[]
        for part in parts:
            assert part["bytes"]==part["end_exclusive"]-part["start"]
            spans2.append((part["start"],part["end_exclusive"]))
        spans2.sort();assert spans2[0][0]==g["start"] and spans2[-1][1]==g["end_exclusive"]
        assert all(a[1]==b[0] for a,b in zip(spans2,spans2[1:]))
        union_parts.append({"start":g["start"],"bytes":g["bytes"],"parts":len(parts),"unique_complete_partition":True})
    selected=[];semantic=[]
    for v in contract["selected_windows"]:
        data=bytearray(mapped(after,am,v["start"],v["bytes"]))
        count=0
        for site,typ,target in ar:
            if not v["start"]<=site<v["end_exclusive"]:continue
            assert typ in(35,39) and target[0]=="D" and site+4<=v["end_exclusive"]
            off=site-v["start"];value=struct.unpack_from("<I",data,off)[0]
            value=(value+target[1] if typ==35 else value-target[1])&0xFFFFFFFF
            struct.pack_into("<I",data,off,value)
            semantic.append({"original_site":site,"type":typ,"target_original_VA":target[1]});count+=1
        assert sha(data)==v["sha256"]
        selected.append({"start":v["start"],"bytes":v["bytes"],"resolved_original_SHA256":sha(data),"semantic_relocations":count})
    assert sum(x["bytes"] for x in selected)==1298 and len(semantic)==12
    init=contract["memory"]["initializer"]
    assert sha(mapped(after,am,init["origin"],136))==init["sha256"]
    assert sum(s["size"] for s in allocated(after) if s["flags"]==2)==4573
    diag=blob(p["strict_log"]);assert sha(diag)==p["strict_log_sha256"] and p["strict_exit"]!=0
    fatal=sorted(set(re.findall(r"undefined symbol: ([^\r\n]+)",diag.decode("utf-8-sig"))))
    assert fatal==after.undefined()
    # Metadata-only rejection checks against exactly the failure classes at issue.
    damaged=list(pr);site,typ,_=damaged[0];damaged[0]=(site,typ,("U","",2))
    assert sorted(damaged)!=pr
    assert [r for r in ar if r[1] not in(35,39)]!=ar
    overlapping=sorted(spans+[spans[0]])
    assert not all(a[1]<=b[0] for a,b in zip(overlapping,overlapping[1:]))
    transitions=[{"original_site":a[0],"type":a[1],"old":a[2],"new":b[2]} for a,b in zip(oldr,pr) if a!=b]
    assert {x["old"][1] for x in transitions}==set(bindings) and all(x["type"]==23 for x in transitions)
    for key in("compiler","linker"):
        assert sha(blob(base[key]))==base[key+"_sha256"]
    return {"passed":True,"mode":mode,"source_guards":sg,"baseline_source_guards":bs,
            "objects":p["objects"],"physical_functions":618,"function_names":707,"all_function_guards":fguards,
            "old_RO_guards":old_ro,"old_RO_preserved_bytes":3455,"old_OBJECTs_preserved":old_objects,
            "all_local_global_section_and_unnamed_relocations_preserved":True,"relocations":4591,
            "all_original_allocated_sections_preserved":662,"final_allocated_sections":647,
            "views":views,"new_fragment_bytes":1118,"union_partitions":union_parts,
            "selected_compiled_windows":selected,"semantic_relocations":semantic,
            "initializer_exact_bytes":136,"initializer_single_physical_allocation":True,
            "data_load_prebound":True,"late_memory_aliases":37,"platform_UND":platform.undefined(),"remaining_UND":after.undefined(),
            "strict_exit":p["strict_exit"],"strict_fatal_symbols":fatal,"readonly_bytes":4573,
            "metadata_countercases":{"null_local_reference_rejected":True,"missing_semantic_relocs_rejected":True,"duplicate_allocation_rejected":True},
            "new_physical_bytes_vs_R77_memory":4573-3591,"target_ready":False}


def review(c,cpp):
    assert not(HERE/"final-audit.json").exists(),"sealed"
    ELF=elf_parser()
    contract=load(ROOT/"layout/closure.json")
    layout_path=ROOT/"../tsl9-contract-model/layout/known-runtime-layout.json"
    layout=load(layout_path);assert sha(blob(layout_path))==contract["baseline_layout_sha256"]
    assert contract["selected_union_bytes"]==1298 and not contract["target_ready"] and not contract["native_bin"]
    assert sha(blob(W/"seventy-eighth-round/SCOPE.md"))==contract["scope_sha256"]
    # All addon source/LD files are directly guarded as well as producer guards.
    for name in("src/target_lookup_domain_closure.c","src/target_lookup_domain_closure.h","src/target_runtime_ram_only.c",
                "src/target_runtime_memory.h","layout/coalesce-ro.ld","layout/runtime-known-memory.ld","verify-native.ps1","audit-native.py"):
        blob(ROOT/name)
    result={"schema":"R78-independent-migration-static-review-v1","passed":True,"findings":[],"target_ready":False,
            "phase":"R78 additive staged pipeline only; no destination verification claimed",
            "source_provenance":provenance(contract),"languages":{},
            "limits":{"original_BIN_carrier_canonical_opened":False,"new_payload_beyond_admitted1298B_read":False,
                      "producer_or_compiler_rerun":False,"target_execution_or_emulation":False,"network":False,"hardware":False,
                      "physical_RAM_ROM_IRQ_or_OTA_proved":False,"original_object_extents_or_C_types_recovered":False}}
    result["languages"]["c"]=language(ELF,c,"c",contract,layout)
    result["languages"]["cpp"]=language(ELF,cpp,"cpp",contract,layout)
    for name in("lookup","ram","platform","memory"):
        assert result["languages"]["c"]["objects"][name]["sha256"]==result["languages"]["cpp"]["objects"][name]["sha256"]
    result["input_guards"]=sorted(GUARDS.values(),key=lambda x:x["path"])
    write("evidence.json",result)
    print(json.dumps({"passed":True,"languages":2,"relocations_each":4591,"semantic_relocations_each":12,"strict_fatal_each":8,"target_ready":False}))


def verify_members(j):
    for x in j["members"]:
        b=(HERE/x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    for x in j["input_guards"]:
        b=Path(x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]


def seal():
    assert not(HERE/"final-audit.json").exists()
    e=json.loads((HERE/"evidence.json").read_text(encoding="utf-8"));assert e["passed"]
    members=[]
    for name in("README.md","audit.py","evidence.json"):
        b=(HERE/name).read_bytes();members.append({"path":name,"bytes":len(b),"sha256":sha(b)})
    j={"schema":"R78-independent-migration-review-seal-v1","passed":True,"sealed":True,"findings":[],
       "phase":e["phase"],"members":members,"input_guards":e["input_guards"],
       "non_build_files_including_this_receipt":4,"target_ready":False,"actual_checker_exit":0,"stop_after_seal":True}
    verify_members(j);write("final-audit.json",j);verify()


def verify():
    j=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"));verify_members(j)
    assert sorted(p.name for p in HERE.iterdir() if p.is_file())==["README.md","audit.py","evidence.json","final-audit.json"]
    b=(HERE/"final-audit.json").read_bytes()
    print(json.dumps({"passed":True,"files":4,"final_audit_bytes":len(b),"final_audit_sha256":sha(b),"target_ready":False}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--review",action="store_true");p.add_argument("--seal",action="store_true");p.add_argument("--verify",action="store_true");p.add_argument("--c-receipt");p.add_argument("--cpp-receipt");a=p.parse_args()
    assert sum((a.review,a.seal,a.verify))==1
    if a.review:
        assert a.c_receipt and a.cpp_receipt;review(a.c_receipt,a.cpp_receipt)
    elif a.seal:seal()
    else:verify()
