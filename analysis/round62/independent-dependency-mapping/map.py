"""R62 operand and existing-source/ELF metadata mapping; no target execution."""
import hashlib
import json
import re
import runpy
from pathlib import Path

OWN=Path("apk-analysis/tsl9-function-hardware/sixty-second-round/independent-dependency-mapping")
PRIOR=Path("apk-analysis/tsl9-function-hardware/sixty-first-round")
CANON=Path("apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json")
SPANS=((0x17a22,0x17a84,29),(0x95ec,0x9636,24))
EXPECTED_ELF={"c":(114872,"ae44a9bae051759284e228df00409c4d96e35d291a28a252ccbbcc1b44a54b71"),
              "cpp":(114992,"f32f8661af36edab61f031acb2f5e63e0b5ffafa30b2945036759c665ca739df")}


def identity(p):
    b=p.read_bytes()
    return {"path":p.as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def integer(x):
    return int(x,0)if isinstance(x,str)else x


def main():
    assert identity(CANON)["sha256"]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    canonical=load(CANON);scopes=[];pairs=[];transfers=[]
    for lo,hi,expected_count in SPANS:
        code=[{k:r[k]for k in("addr","size","opcode","jump")if k in r}for r in canonical if lo<=r["addr"]<hi]
        assert len(code)==expected_count and sum(r["size"]for r in code)==hi-lo
        assert code[0]["addr"]==lo and code[-1]["addr"]+code[-1]["size"]==hi
        for a,b in zip(code,code[1:]):assert a["addr"]+a["size"]==b["addr"]
        for i,r in enumerate(code):
            m=re.fullmatch(r"auipc (\w+), (0x[0-9a-f]+|[-0-9]+)",r["opcode"])
            if m:
                n=code[i+1];a=re.fullmatch(r"addi (\w+), (\w+), (-?(?:0x[0-9a-f]+|[0-9]+))",n["opcode"])
                b=re.fullmatch(r"(\w+) (\w+), (-?(?:0x[0-9a-f]+|[0-9]+))\((\w+)\)",n["opcode"])
                assert a or b
                assert(a[2]if a else b[4])==m[1]
                target=(r["addr"]+(int(m[2],0)<<12)+int(a[3]if a else b[3],0))&0xffffffff
                pairs.append({"root":hex(lo),"hi_pc":hex(r["addr"]),"low_pc":hex(n["addr"]),
                    "hi_opcode":r["opcode"],"low_opcode":n["opcode"],"target":hex(target),
                    "low_form":"S"if n["opcode"].split()[0]in("sb","sh","sw")else"I"})
            m=re.fullmatch(r"(j|jal) (?:(\w+), )?(0x[0-9a-f]+)",r["opcode"])
            if m:
                target=int(m[3],0);rd="x0"if m[1]=="j"else(m[2]or"ra")
                if lo<=target<hi and rd=="x0":continue
                transfers.append({"root":hex(lo),"pc":hex(r["addr"]),"opcode":r["opcode"],
                    "target":hex(target),"rd":rd,"bytes":r["size"],"relocation_type":45 if r["size"]==2 else 17})
        scopes.append({"start":hex(lo),"end_exclusive":hex(hi),"instructions":len(code),"bytes":hi-lo,"operands":code})
    assert sum(r["instructions"]for r in scopes)==53 and sum(r["bytes"]for r in scopes)==172
    assert len(pairs)==2 and len(transfers)==3
    assert {(r["hi_pc"],r["low_pc"],r["target"],r["low_form"])for r in pairs}=={
        ("0x17a32","0x17a36","0x2000c91c","I"),("0x95f4","0x95f8","0x2000becc","S")}
    assert {(r["pc"],r["target"],r["rd"],r["bytes"])for r in transfers}=={
        ("0x17a7a","0x12864","ra",4),("0x95f2","0x93ee","ra",2),("0x962e","0x9388","x0",2)}
    j=load(PRIOR/"platform-c.json")
    bodies=[(k,i,r)for k,v in j.items()if k.endswith("_bodies")and isinstance(v,list)for i,r in enumerate(v)if isinstance(r,dict)and"original_va"in r]
    overlaps=[]
    for lo,hi,_ in SPANS:
        matched=[]
        for key,index,body in bodies:
            start=integer(body["original_va"]);length=body.get("expected_bytes",body.get("bytes",0))
            if start<hi and lo<start+length:matched.append({"ledger":key,"name":body.get("name",body.get("symbol")),"original_va":hex(start),"bytes":length})
        assert matched==[]
        overlaps.append({"start":hex(lo),"end_exclusive":hex(hi),"R61_native_body_intersections":matched})
    mapping=[]
    for target,base,symbol in((0x2000c91c,0x2000c91c,"__tsl9_feature_state_c91c"),(0x2000becc,0x2000bebc,"__tsl9_timer_state")):
        origins=[]
        for key,index,body in bodies:
            for pi,p in enumerate(body.get("pc_relative_pairs",[])):
                if p["symbol"]==symbol and p["original_target"]-p["addend"]==base:
                    assert p["anchor_verified"]
                    origins.append({"file":(PRIOR/"platform-c.json").as_posix(),"json_pointer":f"/{key}/{index}/pc_relative_pairs/{pi}",
                        "body":body["name"],"original_hi_pc":hex(integer(body["original_va"])+p["hi_offset"]),
                        "original_low_pc":hex(integer(body["original_va"])+p["lo_offset"]),"original_target":hex(p["original_target"]),
                        "symbol":symbol,"addend":p["addend"],"base":hex(base),"anchor_verified":True})
        assert origins;origins.sort(key=lambda p:(abs(p["addend"]),int(p["original_hi_pc"],0)))
        mapping.append({"target":hex(target),"symbol":symbol,"addend":target-base,"base":hex(base),"origin":origins[0]})
    prior_mapping=PRIOR/"independent-callee-mapping/mapping-evidence.json"
    assert identity(prior_mapping)["sha256"]=="27823488a27ac2ef9364189c74ccbcc3ebaddb530642a5f8100aa14b8bfe5ee5"
    pe=load(prior_mapping);expected_reader=next(r for r in pe["inputs"]if r["path"].endswith("/independent-event-mapping/map.py"))
    reader=Path(expected_reader["path"]);assert identity(reader)==expected_reader
    elf_symbols=runpy.run_path(str(reader),run_name="r62_metadata_reader")["elf_symbols"]
    elfs=[]
    for suffix in("c","cpp"):
        rp=PRIOR/f"platform-{suffix}.json";r=load(rp);p=Path(r["object"]);ident=identity(p)
        assert(ident["bytes"],ident["sha256"])==EXPECTED_ELF[suffix]
        assert ident["sha256"]==r["object_sha256"]and ident["bytes"]==r["object_bytes"]
        symbols=elf_symbols(p);byname={s["name"]:s for s in symbols}
        public=byname["tsl9_runtime_unported_12864"]
        assert public["binding"]==1 and public["type"]==2 and public["section"]!=0 and public["size"]==86
        reused=[]
        for old,alias in(("tsl9_timer_prepare_93ee","tsl9_internal_timer_prepare_93ee"),("tsl9_timer_start_9388","tsl9_internal_timer_start_9388")):
            o=byname[old];a=byname[alias]
            assert a["binding"]==1 and a["visibility"]==2 and a["type"]==2 and a["size"]==68
            assert(a["section"],a["value"],a["size"])==(o["section"],o["value"],o["size"])
            reused.append({"private":o,"alias":a})
        data=[byname[r["symbol"]]for r in mapping];assert all(s["section"]==0 for s in data)
        oldroots={hex(t):[s for s in symbols if s["name"].endswith(f"_{t:x}")and not s["name"].startswith(".")]for t in(0x17a22,0x95ec)}
        assert all(s["section"]==0 for rows in oldroots.values()for s in rows)
        elfs.append({"receipt":identity(rp),"elf":ident,"public_direct_reuse":public,"existing_hidden_aliases":reused,
                     "data_symbols":data,"old_root_bindings":oldroots})
    sources=[]
    wanted={"target_can_transmit.c","target_rf_timer.c"}
    names=("tsl9_runtime_unported_12864","tsl9_timer_prepare_93ee","tsl9_timer_start_9388","tsl9_internal_timer_prepare_93ee","tsl9_internal_timer_start_9388")
    for filename in sorted(wanted):
        rows=[(p,h)for p,h in j["source_sha256"].items()if Path(p).name==filename];assert len(rows)==1
        path,h=rows[0];p=Path(path);ident=identity(p);assert ident["sha256"]==h
        lines=[{"line":n,"text":line}for n,line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(),1)if any(s in line for s in names)and("void "in line or"alias("in line)]
        sources.append({"identity":ident,"declaration_alias_lines":lines})
    oldreferences=[]
    for key,index,body in bodies:
        for kind in("symbolic_jumps","pc_relative_pairs"):
            for pi,p in enumerate(body.get(kind,[])):
                if p["original_target"]in(0x17a22,0x95ec):oldreferences.append({"json_pointer":f"/{key}/{index}/{kind}/{pi}","reference":p})
    result={"kind":"R62-independent-two-dependency-map","inputs":[identity(CANON),identity(PRIOR/"platform-c.json"),identity(PRIOR/"platform-cpp.json"),identity(prior_mapping),identity(reader)],
            "scope_basis":"Parent narrowed exact spans; this package checks operand continuity and metadata mapping, not fresh raw CFG.",
            "scopes":scopes,"instructions":53,"byte_extent":172,"PC_pairs":pairs,"direct_transfers":transfers,"self_references":[],
            "data_reuse":mapping,"new_data_symbols_required":0,"new_aliases_required":0,"unknown_direct_dependencies":[],
            "existing_native_overlap_checks":overlaps,"ELF_metadata":elfs,"source_identities":sources,"existing_root_reference_names":oldreferences,
            "expected_relocation_contracts":7,"expected_relocation_basis":"3 direct transfers + 2 HI/LO pairs; no R62 compilation here",
            "safety":{"new_raw_firmware_reads":False,"referenced_data_contents_read":False,"unadmitted_downstream_body_reads":False,"compilation":False,"execution_emulation":False,"network":False,"hardware":False},
            "limits":["Existing native interval no-overlap does not establish original CFG boundaries.","Numeric data-base/addend relations are not allocation/struct/physical ABI proof.","A former opaque95EC address binding becomes a proven code entry only in separately admitted root analysis; preserve exact linking name."]}
    output=OWN/"mapping-evidence.json";output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"receipt":identity(output),"instructions":53,"bytes":172,"pairs":2,"direct":3,"new_aliases":0,"new_data":0,
                      "old_root_symbols":elfs[0]["old_root_bindings"],"expected_relocations":7}))


if __name__=="__main__":main()
