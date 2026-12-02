"""Canonical operands plus existing R60 source/ELF metadata. No target run."""
import hashlib
import json
import re
import runpy
from collections import Counter
from pathlib import Path

OWN = Path("apk-analysis/tsl9-function-hardware/sixty-first-round/independent-callee-mapping")
BASE = Path("apk-analysis/tsl9-function-hardware")
PRIOR = BASE / "sixtieth-round"
CANON = Path("apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json")
SPANS = ((0x8386,0x843a,68),(0x10bdc,0x10c16,22),(0x10cfe,0x10d2e,16),
         (0x10d2e,0x10f74,207),(0x17dfa,0x17e26,13),(0x94e6,0x952c,23),
         (0x10af6,0x10b5c,40),(0x17d52,0x17dfa,53))
DATA_BASES = {0x2000c790:"__tsl9_config_records",0x2000bfd0:"__tsl9_ble_service_state_24",
              0x2000bfe8:"__tsl9_ble_connections_36",0x2000c91c:"__tsl9_feature_state_c91c",
              0x2000bebc:"__tsl9_timer_state"}
PRIVATE = {0x13cac:("tsl9_ble_queue_route_13cac",28,"target_ble_queue_callbacks.c"),
           0x12ef6:("tsl9_settings_write_12ef6",50,"target_settings_load.c"),
           0x93ee:("tsl9_timer_prepare_93ee",68,"target_rf_timer.c"),
           0x9388:("tsl9_timer_start_9388",68,"target_rf_timer.c")}
REUSE = {0x8cfa:("tsl9_ble_frame_8cfa","tsl9_internal_ble_frame_8cfa",280,"target_bridge_frame.c"),
         0x9102:("tsl9_sgpio_register_9102","tsl9_internal_scheduler_register_9102",300,"target_scheduler_gpio.c")}


def identity(p):
    b=p.read_bytes()
    return {"path":p.as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def integer(x):
    return int(x,0) if isinstance(x,str) else x


def main():
    assert identity(CANON)["sha256"]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    canonical=load(CANON)
    scopes=[];pairs=[];transfers=[]
    for lo,hi,count in SPANS:
        code=[{k:r[k] for k in ("addr","size","opcode","jump") if k in r}
              for r in canonical if lo<=r["addr"]<hi]
        assert len(code)==count and sum(r["size"] for r in code)==hi-lo
        assert code[0]["addr"]==lo and code[-1]["addr"]+code[-1]["size"]==hi
        for a,b in zip(code,code[1:]): assert a["addr"]+a["size"]==b["addr"]
        for i,r in enumerate(code):
            m=re.fullmatch(r"auipc (\w+), (0x[0-9a-f]+|[-0-9]+)",r["opcode"])
            if m:
                n=code[i+1]
                a=re.fullmatch(r"addi (\w+), (\w+), (-?(?:0x[0-9a-f]+|[0-9]+))",n["opcode"])
                b=re.fullmatch(r"(\w+) (\w+), (-?(?:0x[0-9a-f]+|[0-9]+))\((\w+)\)",n["opcode"])
                assert a or b
                assert (a[2] if a else b[4])==m[1]
                low=int(a[3] if a else b[3],0)
                target=(r["addr"]+(int(m[2],0)<<12)+low)&0xffffffff
                pairs.append({"root":hex(lo),"hi_pc":hex(r["addr"]),"low_pc":hex(n["addr"]),
                    "hi_opcode":r["opcode"],"low_opcode":n["opcode"],"target":hex(target),
                    "low_form":"S" if n["opcode"].split()[0] in ("sb","sh","sw") else "I"})
            m=re.fullmatch(r"(j|jal) (?:(\w+), )?(0x[0-9a-f]+)",r["opcode"])
            if m:
                target=int(m[3],0);rd="x0" if m[1]=="j" else (m[2] or "ra")
                if lo<=target<hi and rd=="x0": continue # internal local branch
                transfers.append({"root":hex(lo),"pc":hex(r["addr"]),"opcode":r["opcode"],
                    "target":hex(target),"rd":rd,"bytes":r["size"],
                    "relocation_type":45 if r["size"]==2 else 17,
                    "self_recursion":target==lo and rd!="x0"})
        scopes.append({"start":hex(lo),"end_exclusive":hex(hi),"instructions":len(code),"bytes":hi-lo,
            "operands":code})
    assert sum(s["instructions"] for s in scopes)==442 and sum(s["bytes"] for s in scopes)==1252
    assert len(pairs)==28 and len(transfers)==15
    compressed=[t for t in transfers if t["bytes"]==2]
    assert {(t["pc"],t["target"],t["rd"]) for t in compressed}=={
        ("0x94ec","0x93ee","ra"),("0x9524","0x9388","x0"),("0x17df6","0x17d52","ra")}
    tails=[t for t in transfers if t["rd"]=="x0" and t["bytes"]==4]
    assert {t["pc"] for t in tails}=={"0x10eac","0x10f66","0x17d76","0x17e22"}
    j=load(PRIOR/"platform-c.json")
    bodies=[(k,n,r) for k,v in j.items() if k.endswith("_bodies") and isinstance(v,list)
            for n,r in enumerate(v) if isinstance(r,dict) and "original_va" in r]
    origins={}
    for base,symbol in DATA_BASES.items():
        choices=[]
        for key,index,body in bodies:
            for pi,p in enumerate(body.get("pc_relative_pairs",[])):
                if p["symbol"]==symbol and p["original_target"]-p["addend"]==base:
                    assert p["anchor_verified"]
                    choices.append({"file":(PRIOR/"platform-c.json").as_posix(),
                        "json_pointer":f"/{key}/{index}/pc_relative_pairs/{pi}","body":body["name"],
                        "original_hi_pc":hex(integer(body["original_va"])+p["hi_offset"]),
                        "original_low_pc":hex(integer(body["original_va"])+p["lo_offset"]),
                        "original_target":hex(p["original_target"]),"symbol":symbol,"addend":p["addend"],
                        "numeric_base":hex(base),"anchor_verified":True})
        assert choices
        choices.sort(key=lambda x:(abs(x["addend"]),int(x["original_hi_pc"],0)))
        origins[symbol]=choices[0]
    def data_mapping(target):
        base=(0x2000c91c if 0x2000c91c<=target<=0x2000c93c else
              0x2000bebc if target==0x2000becc else 0x2000c790 if target==0x2000c790 else
              0x2000bfe8 if target==0x2000bfe8 else 0x2000bfd0)
        assert target in (0x2000c790,0x2000bfd0,0x2000bfd8,0x2000bfe8,0x2000becc,
                          0x2000c91c,0x2000c91e,0x2000c91f,0x2000c920,0x2000c924,0x2000c92a,0x2000c93c)
        return {"target":hex(target),"symbol":DATA_BASES[base],"addend":target-base,"base":hex(base),
                "origin":origins[DATA_BASES[base]],"pair_sites":[p["hi_pc"] for p in pairs if int(p["target"],0)==target]}
    ram_map=[data_mapping(t) for t in sorted({int(p["target"],0) for p in pairs if int(p["target"],0)>=0x20000000})]
    assert len(ram_map)==12
    self_pairs=[p for p in pairs if p["target"]=="0x17d52"]
    assert {p["hi_pc"] for p in self_pairs}=={"0x17d6e","0x17dd2"}
    opaque=[p for p in pairs if p["target"]=="0x95ec"]
    assert len(opaque)==1
    helper=PRIOR/"independent-event-mapping/map.py"
    # Reuse only the previously retained standard ELF symbol-table reader, not a target model.
    elf_symbols=runpy.run_path(str(helper),run_name="r61_metadata_reader")["elf_symbols"]
    elfs=[]
    for suffix in ("c","cpp"):
        receipt=PRIOR/f"platform-{suffix}.json";r=load(receipt);p=Path(r["object"])
        ident=identity(p);assert ident["sha256"]==r["object_sha256"] and ident["bytes"]==r["object_bytes"]
        symbols=elf_symbols(p);names={s["name"]:s for s in symbols};private=[];reused=[]
        for target,(name,size,source) in PRIVATE.items():
            s=names[name];assert s["binding"]==0 and s["type"]==2 and s["size"]==size and s["section"]!=0
            aliases=[a for a in symbols if a["name"]!=name and a["type"]==2 and a["binding"]==1 and
                     (a["section"],a["value"],a["size"])==(s["section"],s["value"],s["size"])]
            assert aliases==[]
            private.append({"target":hex(target),"symbol":s,"global_same_body_aliases":aliases,"source_filename":source})
        for target,(old,alias,size,source) in REUSE.items():
            a=names[alias];o=names[old]
            assert a["binding"]==1 and a["visibility"]==2 and a["type"]==2 and a["size"]==size
            assert (a["section"],a["value"],a["size"])==(o["section"],o["value"],o["size"])
            reused.append({"target":hex(target),"private":o,"alias":a,"source_filename":source})
        suffix_matches={hex(t):[s for s in symbols if s["name"].endswith(f"_{t:x}") and not s["name"].startswith(".")]
                        for t in (0x8386,0x10bdc,0x10cfe,0x10d2e,0x17dfa,0x94e6,0x17a22,0x95ec)}
        assert suffix_matches["0x17a22"]==[] and suffix_matches["0x95ec"]==[]
        data_symbols=[names[s] for s in DATA_BASES.values()];assert all(s["section"]==0 for s in data_symbols)
        elfs.append({"receipt":identity(receipt),"elf":ident,"private_alias_requirements":private,
            "existing_shared_aliases":reused,"selected_suffix_matches":suffix_matches,"data_symbols":data_symbols})
    sources=[]
    needed={v[2] for v in PRIVATE.values()}|{v[3] for v in REUSE.values()}
    allnames={v[0] for v in PRIVATE.values()}|{n for v in REUSE.values() for n in v[:2]}
    for filename in sorted(needed):
        matches=[(path,h)for path,h in j["source_sha256"].items()if Path(path).name==filename];assert len(matches)==1
        path,expected=matches[0];p=Path(path);ident=identity(p);assert ident["sha256"]==expected
        lines=[{"line":n,"text":line}for n,line in enumerate(p.read_text(encoding="utf-8-sig").splitlines(),1)
               if any(name in line for name in allnames)and("void "in line or"alias("in line)]
        sources.append({"identity":ident,"selected_declaration_alias_lines":lines})
    oldbindings=[]
    for key,index,body in bodies:
        if integer(body["original_va"])!=0x11844:continue
        for kind in ("symbolic_jumps","pc_relative_pairs"):
            for pi,ref in enumerate(body.get(kind,[])):
                if ref["original_target"]in {lo for lo,hi,n in SPANS}:
                    oldbindings.append({"json_pointer":f"/{key}/{index}/{kind}/{pi}","reference":ref})
    out={"kind":"R61-independent-selected-callee-symbol-and-operand-map","inputs":[identity(CANON),identity(PRIOR/"platform-c.json"),identity(PRIOR/"platform-cpp.json"),identity(helper)],
         "canonical_operand_only":True,"original_byte_fields_extracted":False,"spans":scopes,"instructions":442,"byte_extent":1252,
         "pairs":pairs,"pair_count":28,"ram_map":ram_map,"base_origins":origins,"self_address_pairs":self_pairs,
         "opaque_address_95ec":{"pair":opaque[0],"contents_read":False,"role":"address-only unknown; no callback/function assertion"},
         "direct_transfers":transfers,"direct_transfer_count":15,"compressed_transfers":compressed,"four_byte_rd0_tails":tails,
         "expected_linker_contract_count":71,"expected_contract_basis":"15 direct relocations + 2*28 HI/LO pairs; prediction, no R61 artifact compiled here",
         "ELF_metadata":elfs,"source_identities":sources,"existing_handler_bindings":oldbindings,
         "limits":["Original bytes, initialized data and new downstream bodies not read.","Numeric base/addend reuse is not structure identity, allocation or physical ABI proof.",
                   "17A22 remains an explicit unknown direct callee; 95EC is opaque address only.","No target compile, execution, emulation, network or hardware.",
                   "Initial maximum windows were exploratory and superseded by the eight selected scopes; canonical8516 illegal crossing8518 is outside final scopes."]}
    output=OWN/"mapping-evidence.json";output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"receipt":identity(output),"instructions":442,"bytes":1252,"pairs":28,"direct":15,
                      "compressed":compressed,"rd0_4byte":len(tails),"RAM_targets":len(ram_map),"expected_relocations":71}))


if __name__=="__main__":main()
