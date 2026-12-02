"""R63 offline metadata inventory and admitted canonical-operand mapper."""
import argparse
import hashlib
import json
import re
import struct
from collections import Counter, deque
from pathlib import Path

BASE=Path("apk-analysis/tsl9-function-hardware")
OWN=BASE/"sixty-third-round/independent-critical-mapping"
PRIOR=BASE/"sixty-second-round"
CANON=Path("apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json")
PROTECTED={0x18caa,0x935c,0x87c4,0x85e2,0x16c6c,0x13b5c,0x170e2,0xaeec}


def identity(p):
    b=p.read_bytes();return {"path":p.as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def integer(v):return int(v,0)if isinstance(v,str)else v


def elf_metadata(p):
    """Only headers, symbols, strings and relocation records; no text decoding."""
    b=p.read_bytes();h=struct.unpack_from("<16sHHIIIIIHHHHHH",b,0)
    assert h[0][:6]==b"\x7fELF\x01\x01"and h[1]==1 and h[2]==243
    ss=[struct.unpack_from("<IIIIIIIIII",b,h[6]+i*h[11])for i in range(h[12])]
    ns=ss[h[13]];st=b[ns[4]:ns[4]+ns[5]]
    def text(strings,at):return strings[at:strings.find(b"\0",at)].decode("ascii")
    sections=[{"name":text(st,s[0]),"type":s[1],"offset":s[4],"bytes":s[5],"link":s[6],"info":s[7],"entsize":s[9]}for s in ss]
    tables={};symbols=[]
    for si,s in enumerate(ss):
        if s[1]!=2:continue
        z=ss[s[6]];strings=b[z[4]:z[4]+z[5]];rows=[]
        for at in range(s[4],s[4]+s[5],s[9]):
            name,value,size,info,other,sec=struct.unpack_from("<IIIBBH",b,at)
            r={"name":text(strings,name),"value":value,"size":size,"binding":info>>4,"type":info&15,"visibility":other&3,"section":sec}
            rows.append(r)
            if r["name"]:symbols.append(r)
        tables[si]=rows
    relocs=[]
    for s in sections:
        if s["type"]not in(4,9):continue
        for at in range(s["offset"],s["offset"]+s["bytes"],s["entsize"]):
            off,info=struct.unpack_from("<II",b,at);addend=struct.unpack_from("<i",b,at+8)[0]if s["type"]==4 else None
            sym=tables[s["link"]][info>>8]
            relocs.append({"section":sections[s["info"]]["name"],"section_index":s["info"],"offset":off,"type":info&255,"symbol":sym["name"],"defined":sym["section"]!=0,"addend":addend})
    return {"symbols":symbols,"sections":sections,"relocations":relocs,
            "file_symbols":[s["name"]for s in symbols if s["type"]==4]}


def body_rows(j):
    return [(k,i,r)for k,v in j.items()if k.endswith("_bodies")and isinstance(v,list)for i,r in enumerate(v)if isinstance(r,dict)and"original_va"in r]


def shortest(graph,start,target):
    q=deque([(start,[start])]);seen={start}
    while q:
        node,path=q.popleft()
        if node==target:return [hex(x)for x in path]
        for nxt in graph.get(node,[]):
            if nxt not in seen:seen.add(nxt);q.append((nxt,path+[nxt]))
    return None


def inventory():
    rp=PRIOR/"platform-c.json";j=load(rp);undefined=set(j["undefined_symbols"]);assert len(undefined)==136
    bodies=body_rows(j);byname={r.get("name",r.get("symbol")):r for k,i,r in bodies}
    graph={};ledger={s:[]for s in undefined};lookup={}
    for key,index,b in bodies:
        name=b.get("name",b.get("symbol"));va=integer(b["original_va"])
        for kind in("symbolic_jumps","pc_relative_pairs"):
            for pi,p in enumerate(b.get(kind,[])):
                target=p["original_target"]
                if kind=="symbolic_jumps":graph.setdefault(va,set()).add(target)
                if p["symbol"]not in undefined:continue
                off=p["offset"]if kind=="symbolic_jumps"else p["hi_offset"]
                ref={"kind":"direct-code"if kind=="symbolic_jumps"else"PC-address",
                     "caller":name,"original_caller_va":hex(va),"original_pc":hex(va+off),"original_target":hex(target),
                     "original_low_pc":None if kind=="symbolic_jumps"else hex(va+p["lo_offset"]),
                     "bytes":p.get("bytes"),"addend":p.get("addend",0),"symbol":p["symbol"],
                     "metadata_pointer":f"/{key}/{index}/{kind}/{pi}","metadata_file":rp.as_posix()}
                ledger[p["symbol"]].append(ref);lookup[(name,p["symbol"],off)]=ref
    reset_meta=BASE/"fifty-first-round/independent-runtime-memory/static-evidence.json";rm=load(reset_meta)
    assert rm["layout"]["rom_entry"]==0x40000
    assert any(r["site"]=="0x18484"and integer(r["target"])==0x40000 and r["rd"]==0 for r in rm["direct_edges"])
    reset_refs={"__tsl9_data_load":("0x1840e","0x1a7e0"),"__tsl9_data_start":("0x18416","0x20004000"),
                "__tsl9_data_end":("0x1841a","0x20004088"),"__tsl9_bss_start":("0x18432","0x20004088"),
                "__tsl9_bss_end":("0x18436","0x2000c950"),"__tsl9_rom_entry":("0x18484","0x40000")}
    for symbol,(site,target)in reset_refs.items():
        ledger[symbol].append({"kind":"ROM-handoff"if symbol=="__tsl9_rom_entry"else"reset-layout-role",
            "caller":"tsl9_reset_entry","original_caller_va":"0x183fe","original_pc":site,"original_target":target,
            "symbol":symbol,"metadata_file":reset_meta.as_posix(),
            "basis":"retained original reset role/operand metadata, not native-byte-offset arithmetic"})
    sources={Path(p).name:(Path(p),h)for p,h in j["source_sha256"].items()if Path(p).suffix==".c"}
    source_ids={};source_text={};declarations={s:[]for s in undefined};indirect=[]
    for name,(p,h)in sources.items():
        ident=identity(p);assert ident["sha256"]==h;source_ids[name]=ident;text=p.read_text(encoding="utf-8-sig");source_text[name]=text
        for m in re.finditer(r"\bextern\s+[^;]+;",text,re.S):
            decl=m.group(0)
            for symbol in undefined:
                if re.search(r"\b"+re.escape(symbol)+r"\b",decl):
                    declarations[symbol].append({"source":name,"line":text.count("\n",0,m.start())+1,
                        "declaration":" ".join(decl.split()),"function_carrier":bool(re.search(r"\b"+re.escape(symbol)+r"\s*\(",decl))})
        for n,line in enumerate(text.splitlines(),1):
            if not re.search(r"\b(jalr|jr)\s",line):continue
            m=re.search(r"#\s*original\s+(?:0x)?([0-9a-fA-F]+)",line)
            if m:indirect.append({"source":name,"line":n,"original_pc":hex(int(m[1],16)),"retained_assembler_line":line.strip()})
    refs={s:[]for s in undefined};components=[];function_sources={}
    for comp in j["components"]:
        p=Path(comp["object"]);ident=identity(p);assert ident["sha256"]==comp["object_sha256"]and ident["bytes"]==comp["object_bytes"]
        e=elf_metadata(p);names=[Path(n).name for n in e["file_symbols"]if Path(n).name in sources]
        name=names[0]if names else p.stem.rsplit("-",1)[0]+".c";assert name in sources
        funcs=[s for s in e["symbols"]if s["type"]==2 and s["section"]!=0]
        for f in funcs:function_sources[f["name"]]=name
        owned=set()
        for r in e["relocations"]:
            if r["symbol"]not in undefined:continue
            owners=[f for f in funcs if f["section"]==r["section_index"]and f["value"]<=r["offset"]<f["value"]+f["size"]]
            owners.sort(key=lambda f:(f["name"]not in byname,f["binding"]!=0,f["name"]))
            owner=owners[0]if owners else None;ref=dict(r);ref["component_source"]=name;ref["native_function"]=owner["name"]if owner else None
            rel=r["offset"]-owner["value"]if owner else None
            original=lookup.get((owner["name"],r["symbol"],rel))if owner else None
            if owner and owner["name"]=="tsl9_reset_entry"and r["symbol"]in reset_refs:
                original=next(x for x in ledger[r["symbol"]]if x["caller"]=="tsl9_reset_entry")
            ref["original_pc"]=original["original_pc"]if original else None
            ref["original_metadata_basis"]=original["metadata_pointer"]if original and"metadata_pointer"in original else original.get("basis")if original else None
            refs[r["symbol"]].append(ref);owned.add(r["symbol"])
        components.append({"object":ident,"source":name,"file_symbols":e["file_symbols"],"aggregate_UND_referenced":sorted(owned)})
    aggregate=[]
    for suffix in("c","cpp"):
        p=PRIOR/f"platform-{suffix}.json";r=load(p);o=Path(r["object"]);ident=identity(o)
        assert ident["sha256"]==r["object_sha256"]and ident["bytes"]==r["object_bytes"]
        actual={s["name"]for s in elf_metadata(o)["symbols"]if s["section"]==0 and s["name"]}
        assert actual==undefined==set(r["undefined_symbols"])
        aggregate.append({"receipt":identity(p),"ELF":ident,"UND_set_equal":True})
    direct=[r for rows in ledger.values()for r in rows if r["kind"]=="direct-code"]
    assert len(direct)==67 and len({r["symbol"]for r in direct})==66
    rows=[]
    for symbol in sorted(undefined):
        ds=[r for r in ledger[symbol]if r["kind"]=="direct-code"]
        addr=[r for r in ledger[symbol]if r["kind"]=="PC-address"]
        if symbol=="__tsl9_rom_entry":role="resident-ROM-handoff"
        elif ds:role="direct-code-callee"
        elif any(r["function_carrier"]for r in declarations[symbol]):role="declared-code-address-only"
        elif symbol.startswith(("tsl9_dispatch_reference_","tsl9_control_reference_","tsl9_mode_reference_")):role="opaque-address-only"
        elif declarations[symbol]or symbol in reset_refs:role="data-or-layout-address"
        else:role="unclassified-link-reference"
        targets=sorted({r["original_target"]for r in ledger[symbol]if"original_target"in r})
        numeric=[int(t,0)for t in targets]
        roots={"runtime_entry":0x8fe6,"BLE_init":0x8e82,"service_111d2":0x111d2,"service_11844":0x11844,"command_dispatch":0x14af8}
        paths={k:next((p for t in numeric if(p:=shortest(graph,v,t))),None)for k,v in roots.items()}
        rows.append({"symbol":symbol,"role":role,"actual_owner_sources":sorted({r["component_source"]for r in refs[symbol]}),
            "actual_native_relocations":refs[symbol],"original_metadata_references":ledger[symbol],"source_declarations":declarations[symbol],
            "numeric_original_targets":targets,"protected_body_reference":any(t in PROTECTED for t in numeric),
            "bounded_direct_graph_paths":paths,"direct_reference_count":len(ds),"address_reference_count":len(addr)})
    roles=dict(Counter(r["role"]for r in rows));orphans=[r["symbol"]for r in rows if not r["actual_native_relocations"]]
    exclusive=[r["symbol"]for r in rows if r["direct_reference_count"]and {x["original_caller_va"]for x in r["original_metadata_references"]if x["kind"]=="direct-code"}=={"0x14af8"}]
    unknown_sites=[{"symbol":r["symbol"],"source":x["component_source"],"native_function":x["native_function"],"section":x["section"],"offset":x["offset"]}for r in rows for x in r["actual_native_relocations"]if x["original_pc"]is None]
    inputs=[identity(PRIOR/"platform-c.json"),identity(PRIOR/"platform-cpp.json"),identity(reset_meta),
            identity(BASE/"thirtieth-round/README.md"),identity(BASE/"fifty-ninth-round/independent-rom-inventory/inventory-evidence.json")]
    result={"kind":"R63-all-R62-UND-owner-and-critical-triage","inputs":inputs,"source_identities":source_ids,
        "aggregate_ELFs":aggregate,"component_metadata":components,"UND_total":136,"classification_counts":roles,"symbols":rows,
        "direct_body_reference_totals":{"occurrences":67,"unique_symbols":66,"sole_immediate_dispatch_owner_symbols":len(exclusive),"sole_immediate_dispatch_owner_set":exclusive},
        "direct_occurrences_by_owner":dict(Counter(r["caller"]for r in direct)),"orphan_UND_without_component_relocation":orphans,
        "native_relocations_without_original_site_mapping":unknown_sites,
        "source_labelled_indirect_transfers":indirect,"indirect_limit":"A bounded list from existing labelled assembler source; no complete machine decode and no indirect target reachability inference.",
        "reachability_limit":"Known direct edges are potential syntactic paths, not proof a branch runs or a boot path is mandatory; absence of a path ignores ROM/RAM callbacks and indirect transfers.",
        "reset_role_metadata":{"file":reset_meta.as_posix(),"selected_layout":rm["layout"],"selected_direct_edges":rm["direct_edges"]},
        "execution":{"raw_firmware_read":False,"initialized_data_read":False,"compile":False,"target_execute_emulate":False,"network":False,"hardware":False}}
    output=OWN/"dependency-evidence.json";assert not output.exists();output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"receipt":identity(output),"UND":136,"roles":roles,"components":len(components),"direct_occurrences":67,"direct_unique":66,"dispatch_only_immediate":len(exclusive),"orphans":orphans,"unmapped_original_sites":len(unknown_sites),"source_indirect_sites":len(indirect)}))


def scope():
    canonical_identity=identity(CANON);assert canonical_identity["sha256"]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    code=[{k:r[k]for k in("addr","size","opcode","jump")if k in r}for r in load(CANON)if 0x15378<=r["addr"]<0x1611e]
    assert len(code)==1419 and sum(r["size"]for r in code)==3494
    for a,b in zip(code,code[1:]):assert a["addr"]+a["size"]==b["addr"]
    assert code[-1]["addr"]+code[-1]["size"]==0x1611e
    transfers=[];internal=[];pairs=[]
    for i,r in enumerate(code):
        m=re.fullmatch(r"(j|jal) (?:(\w+), )?(0x[0-9a-f]+)",r["opcode"])
        if m:
            t=int(m[3],0);x={"pc":hex(r["addr"]),"target":hex(t),"bytes":r["size"],"rd":"x0"if m[1]=="j"else(m[2]or"ra"),"opcode":r["opcode"]}
            (internal if 0x15378<=t<0x1611e else transfers).append(x)
        m=re.fullmatch(r"auipc (\w+), (0x[0-9a-f]+|[-0-9]+)",r["opcode"])
        if m:
            n=code[i+1];a=re.fullmatch(r"addi (\w+), (\w+), (-?(?:0x[0-9a-f]+|[0-9]+))",n["opcode"]);assert a and a[2]==m[1]
            t=(r["addr"]+(int(m[2],0)<<12)+int(a[3],0))&0xffffffff
            pairs.append({"hi_pc":hex(r["addr"]),"low_pc":hex(n["addr"]),"target":hex(t),"hi_opcode":r["opcode"],"low_opcode":n["opcode"]})
    assert len(transfers)==207 and all(r["bytes"]==4 for r in transfers)and len(internal)==2 and all(r["bytes"]==2 for r in internal)
    assert Counter(r["rd"]for r in transfers)=={"ra":37,"x0":170}
    assert len(pairs)==3 and {r["target"]for r in pairs}=={"0x152d2","0x1a378","0x99c6"}
    j=load(PRIOR/"platform-c.json");bodies=body_rows(j);byva={integer(r["original_va"]):r for k,i,r in bodies}
    und=set(j["undefined_symbols"]);targets=sorted({int(r["target"],0)for r in transfers});assert len(targets)==94
    compiled=elf_metadata(Path(j["object"]));symbols=compiled["symbols"];lookup={s["name"]:s for s in symbols}
    alias_specs={0x843a:("tsl9_rf_enabled_843a",6,"target_rf_timer.c"),0x9770:("tsl9_timer_mode_9770",12,"target_rf_timer.c"),
                 0x17048:("tsl9_rf_control_17048",154,"target_rf_timer.c"),0x12f58:("tsl9_settings_write_12f58",50,"target_settings_load.c")}
    mapped=[];new=[]
    for t in targets:
        hits=[r for k,i,r in bodies if integer(r["original_va"])<t<integer(r["original_va"])+r.get("expected_bytes",r.get("bytes",0))];assert not hits
        if t not in byva:
            found=[s for s in symbols if s["name"].endswith(f"_{t:x}")and not s["name"].startswith(".")]
            assert not any(s["section"]!=0 for s in found)
            mapped.append({"target":hex(t),"status":"unknown-direct-code; explicit UND required","existing_suffix_symbols":found});new.append(t)
        else:
            b=byva[t];name=b.get("name",b.get("symbol"));s=lookup[name]
            aliases=[a for a in symbols if a["binding"]==1 and a["type"]==2 and(a["section"],a["value"],a["size"])==(s["section"],s["value"],s["size"])and a["name"]!=name]
            mapped.append({"target":hex(t),"status":"new-hidden-same-body-alias-required"if t in alias_specs else"reuse-existing-defined-symbol",
                "private_or_public_symbol":s,"same_body_global_aliases":aliases,"expected_bytes":b.get("expected_bytes",b.get("bytes"))})
            if t in alias_specs:
                expected,size,source=alias_specs[t];assert name==expected and s["binding"]==0 and s["type"]==2 and s["size"]==size and aliases==[]
    assert len(new)==85 and len(targets)-len(new)==9
    original_und_targets={p["original_target"]for k,i,b in bodies for kind in("symbolic_jumps","pc_relative_pairs")for p in b.get(kind,[])if p["symbol"]in und}
    assert set(new).isdisjoint(original_und_targets)
    cpp=load(PRIOR/"platform-cpp.json");ce=elf_metadata(Path(cpp["object"]));cs={s["name"]:s for s in ce["symbols"]}
    for target,(name,size,source)in alias_specs.items():
        s=cs[name];assert s["binding"]==0 and s["type"]==2 and s["size"]==size
        assert not any(a["binding"]==1 and a["type"]==2 and a["name"]!=name and(a["section"],a["value"],a["size"])==(s["section"],s["value"],s["size"])for a in ce["symbols"])
    source_ids=[]
    for filename in sorted({v[2]for v in alias_specs.values()}):
        entries=[(p,h)for p,h in j["source_sha256"].items()if Path(p).name==filename];assert len(entries)==1
        p,h=entries[0];ident=identity(Path(p));assert ident["sha256"]==h;source_ids.append(ident)
    table=OWN.parent/"switch-table.json";tm=load(table);parent_code=OWN.parent/"service-code.json";pc=load(parent_code)
    assert tm["bytes"]==1012 and len(tm["entries"])==253 and len(tm["unique_targets"])==171
    assert tm["sha256"]=="17e17bcfd59251eafc6b2d9427c21149f7b60328b680b3d4ca90adfaa7e24e54"
    assert pc["passed"]and pc["instructions"]==1419 and pc["code_bytes"]==3494
    result={"kind":"R63-admitted-service-operand-dependency-map","inputs":[canonical_identity,identity(PRIOR/"platform-c.json"),identity(PRIOR/"platform-cpp.json"),identity(parent_code),identity(table)],
        "source_identities":source_ids,"scope":{"start":"0x15378","end_exclusive":"0x1611e","instructions":1419,"bytes":3494},
        "operands":code,"external_direct_transfers":transfers,"internal_compressed_jumps":internal,"direct_target_mapping":mapped,
        "PC_pairs":pairs,"opaque_address_only":[{"address":"0x152d2","contents_read":False},{"address":"0x99c6","contents_read":False}],
        "parent_selected_table_metadata_only":{"base":hex(tm["base"]),"end_exclusive":hex(tm["end_exclusive"]),"bytes":1012,"ordinals":253,"unique_targets":171,"reported_raw_sha256":tm["sha256"],"raw_hash_independently_recomputed":False,"raw_hex_or_ordinal_word_values_used":False},
        "closure_delta":{"old_15378_UND_to_define":"tsl9_runtime_unported_15378","external_direct_unique":94,"existing_body_starts":9,"new_aliases_required":4,"unknown_direct_targets":85,"overlap_with_prior_und_numeric_references":[],"new_unknown_direct_target_set":[hex(t)for t in new],"new_opaque_address_only":["0x152d2","0x99c6"],"selected_table_symbol_required":True},
        "limits":["No downstream original body or referenced data contents read.","Table data are parent-owned; only retained metadata/counts/hash are consumed, not raw_hex or ordinal words.","No new RV32 artifact compiled; mapping and alias requirements only.","85 newly exposed dependencies are not progress measured by a falling UND count."]}
    output=OWN/"scope-evidence.json";assert not output.exists();output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"receipt":identity(output),"external_transfers":207,"unique_targets":94,"existing_bodies":9,"new_aliases":4,"new_unknown_direct":85,"prior_und_overlap":0}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=("inventory","scope"));a=p.parse_args()
    inventory()if a.mode=="inventory"else scope()
