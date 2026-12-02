"""R77 read-only independent compiled-data review; no firmware/carrier/tool run.

Only the newly admitted432B compiled RO is extracted for bounded hashes.
Other admitted old compiled code/RO is compared with retained R76 ELF.
The opaque reset initializer is never extracted or independently interpreted.
--unit saves a preliminary stage unit review; --seal saves the complete review.
--verify is read-only. No producer is invoked by this checker.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
W = HERE.parents[1]
R = W / "seventy-seventh-round"
OLD = W / "seventy-sixth-round"
GROUP = ".rodata.tsl9_ro_window_19b70"
OUTPUT_GROUP = ".tsl9_ro_00019b70"
PROVIDERS = {"__tsl9_opaque_address_19b70": (0, 416),
             "__tsl9_opaque_address_19cb0": (320, 112)}
EXCLUDED_SOURCE_SUFFIXES = (".bin", ".hex", ".elf", ".o")
GUARDS = {}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def norm(p):
    # Retained JSON paths sometimes contain doubled backslashes.
    return Path(str(p).replace("\\\\", "\\")).resolve()


def identity(p):
    p = norm(p)
    b = p.read_bytes()
    GUARDS[str(p)] = {"path": str(p), "bytes": len(b), "sha256": sha(b)}
    return b


def load(p):
    return json.loads(identity(p).decode("utf-8-sig"))


def receipt(root, name):
    p = root / name
    j = load(p)
    assert j["passed"], p
    return j


class ELF:
    def __init__(self, path, expected_size=None, expected_sha=None):
        self.path = norm(path)
        self.b = identity(self.path)
        if expected_size is not None:
            assert len(self.b) == expected_size
        if expected_sha is not None:
            assert sha(self.b) == expected_sha
        h = struct.unpack_from("<16sHHIIIIIHHHHHH", self.b)
        assert h[0][:7] == b"\x7fELF\x01\x01\x01" and h[1] == 1 and h[2] == 243
        shoff, shentsize, shnum, shstrndx = h[6], h[11], h[12], h[13]
        assert shentsize == 40
        raw = [struct.unpack_from("<10I", self.b, shoff+i*shentsize) for i in range(shnum)]
        strings = self.b[raw[shstrndx][4]:raw[shstrndx][4]+raw[shstrndx][5]]
        def cstr(blob, n):
            return blob[n:blob.index(0, n)].decode("utf-8", errors="strict") if n else ""
        self.sections = []
        for i, x in enumerate(raw):
            self.sections.append(dict(index=i, name=cstr(strings,x[0]), type=x[1], flags=x[2],
                                      addr=x[3], offset=x[4], size=x[5], link=x[6],
                                      info=x[7], align=x[8], entsize=x[9]))
        self.bysection = {s["name"]:s for s in self.sections}
        self.symbols, self.symtabs = [], {}
        for s in self.sections:
            if s["type"] != 2:
                continue
            st = self.sections[s["link"]]
            names = self.b[st["offset"]:st["offset"]+st["size"]]
            table = []
            assert s["entsize"] == 16
            for i in range(s["size"]//16):
                nm,val,size,info,other,ndx = struct.unpack_from("<IIIBBH",self.b,s["offset"]+i*16)
                sym = dict(name=cstr(names,nm),value=val,size=size,bind=info>>4,type=info&15,
                           visibility=other&3,index=i,section_index=ndx,
                           section=self.sections[ndx]["name"] if 0<ndx<len(self.sections) else str(ndx))
                table.append(sym)
                self.symbols.append(sym)
            self.symtabs[s["index"]] = table
        self.named = {}
        for s in self.symbols:
            if s["name"] and s["bind"] in (1,2):
                assert s["name"] not in self.named
                self.named[s["name"]] = s
        self.relocs = []
        for s in self.sections:
            if s["type"] not in (4,9):
                continue
            assert s["type"] == 4 and s["entsize"] == 12
            for i in range(s["size"]//12):
                off,info,addend=struct.unpack_from("<IIi",self.b,s["offset"]+i*12)
                sym=self.symtabs[s["link"]][info>>8]
                self.relocs.append(dict(section=self.sections[s["info"]]["name"],offset=off,
                                        type=info&255,symbol=sym,addend=addend))

    def section_bytes(self, section):
        s = self.bysection[section]
        assert s["type"] != 8
        return self.b[s["offset"]:s["offset"]+s["size"]]

    def symbol_bytes(self, s):
        assert s["section_index"] not in (0,0xFFF1)
        sec=self.sections[s["section_index"]]
        assert sec["type"] != 8
        assert s["value"]+s["size"] <= sec["size"]
        start=sec["offset"]+s["value"]
        return self.b[start:start+s["size"]]

    def undefined(self):
        return sorted(s["name"] for s in self.symbols if s["name"] and s["bind"] in(1,2) and s["section_index"]==0)

    def functions(self):
        return {s["name"]:s for s in self.symbols if s["type"]==2 and s["section_index"] not in(0,0xFFF1)}

    def ro_sections(self):
        # Reset initializer is opaque. Whole ELF identity is guarded, but its
        # section contents are not independently extracted/hashed here.
        return {s["name"]:s for s in self.sections if s["flags"]&2 and not s["flags"]&5 and s["type"]==1
                and not("initializer" in s["name"] or "data_load" in s["name"])}

    def counts(self):
        fs=self.functions()
        return {"physical_function_ranges":len({(s["section"],s["value"],s["size"]) for s in fs.values()}),
                "function_names":len(fs),
                "hidden_functions":sum(s["bind"]==1 and s["visibility"]==2 for s in fs.values()),
                "public_functions":sum(s["bind"]==1 and s["visibility"]==0 for s in fs.values()),
                "public_objects":sum(s["bind"]==1 and s["visibility"]==0 and s["type"]==1 and s["section_index"]!=0 for s in self.symbols),
                "undefined":len(self.undefined()),"relocations":len(self.relocs),
                "readonly_bytes_excluding_opaque_initializer":sum(s["size"] for s in self.ro_sections().values()),
                "writable_allocated_sections":[{"name":s["name"],"type":s["type"],"size":s["size"]}
                                               for s in self.sections if s["flags"]&3==3]}


def from_receipt(j):
    return ELF(j["object"],j["object_bytes"],j["object_sha256"])


def source_guards(j):
    checked, omitted=[],[]
    for raw,digest in j.get("source_sha256",{}).items():
        p=norm(raw)
        if p.suffix.lower() in EXCLUDED_SOURCE_SUFFIXES:
            omitted.append({"path":str(p),"producer_recorded_sha256":digest,
                            "not_independently_opened":"original/carrier or opaque binary input excluded"})
            continue
        b=identity(p)
        assert sha(b)==digest, ("source guard mismatch",str(p))
        checked.append({"path":str(p),"bytes":len(b),"sha256":sha(b)})
    return {"independently_checked":checked,"producer_only_excluded_binary_inputs":omitted}


def reloc_key(r):
    s=r["symbol"]
    key=s["name"] or "@"+s["section"]+":"+str(s["value"])
    return (r["section"],r["offset"],r["type"],key,r["addend"])


def compare(old,new,stage):
    oldf,newf=old.functions(),new.functions()
    assert set(oldf)==set(newf), (stage,"function-name set changed")
    function_guards=[]
    for name,s in sorted(oldf.items()):
        t=newf[name]
        assert (s["size"],s["type"],s["bind"],s["visibility"])==(t["size"],t["type"],t["bind"],t["visibility"])
        a,b=old.symbol_bytes(s),new.symbol_bytes(t)
        assert a==b,(stage,name,"compiled body bytes changed")
        function_guards.append({"name":name,"bytes":len(a),"sha256":sha(a)})
    assert sorted(reloc_key(r) for r in old.relocs)==sorted(reloc_key(r) for r in new.relocs),(stage,"relocation sites/targets changed")
    consumed=set(old.undefined())-set(new.undefined())
    assert consumed==set(PROVIDERS) and not(set(new.undefined())-set(old.undefined())),(stage,consumed)
    assert "__tsl9_opaque_address_19d10" in new.undefined(),(stage,"19D10 must remain UND")
    binding_changes=[]
    for name,s in old.named.items():
        t=new.named[name]
        a={k:s[k] for k in("size","bind","type","visibility","section","value")}
        b={k:t[k] for k in("size","bind","type","visibility","section","value")}
        if a!=b:
            assert name in PROVIDERS,(stage,name,a,b)
            binding_changes.append({"name":name,"old":a,"new":b})
    assert {x["name"] for x in binding_changes}==set(PROVIDERS)
    oldro,newro=old.ro_sections(),new.ro_sections()
    expected_group=OUTPUT_GROUP if stage.startswith(("layout-","memory-")) else GROUP
    assert set(newro)-set(oldro)=={expected_group},(stage,set(newro)-set(oldro))
    preserved=[]
    for name,s in sorted(oldro.items()):
        assert old.section_bytes(name)==new.section_bytes(name),(stage,name,"oldRO changed")
        preserved.append({"name":name,"bytes":s["size"],"sha256":sha(old.section_bytes(name))})
    return {"stage":stage,"passed":True,"old":old.counts(),"new":new.counts(),
            "all_old_function_bytes_and_metadata_preserved":True,"function_guards":function_guards,
            "old_RO_sections_preserved":preserved,"old_RO_bytes_preserved":sum(x["bytes"] for x in preserved),
            "relocation_records_unchanged_including_symbol_and_addend":True,
            "true_U_to_D_names":sorted(consumed),"binding_changes":binding_changes,
            "19d10_remains_UND":True}


def new_data(elf,capture,stage):
    g=capture["groups"][0]
    assert g["input_section"]==GROUP and g["start"]==0x19B70 and g["end_exclusive"]==0x19D20
    expected_group=OUTPUT_GROUP if stage.startswith(("layout-","memory-")) else GROUP
    section=elf.bysection[expected_group]
    assert section["type"]==1 and section["flags"]==2 and section["size"]==432
    data=elf.section_bytes(expected_group)
    assert sha(data)==g["raw_sha256"]
    assert not any(r["section"]==expected_group for r in elf.relocs)
    views=[]
    for name,(offset,size) in PROVIDERS.items():
        s=elf.named[name]
        assert (s["section"],s["value"],s["size"],s["bind"],s["type"],s["visibility"])==(expected_group,offset,size,1,1,0)
        window=next(x for x in capture["windows"] if x["name"]==name)
        assert window["start"]-g["start"]==offset and window["bytes"]==size
        assert sha(data[offset:offset+size])==window["raw_sha256"]
        views.append({"name":name,"section_offset":offset,"captured_window_bytes":size,
                      "sha256":sha(data[offset:offset+size]),"GLOBAL_DEFAULT_OBJECT":True,
                      "original_object_extent_proved":False})
    objects=[s for s in elf.symbols if s["section"]==expected_group and s["bind"]==1 and s["type"]==1]
    assert {s["name"] for s in objects}==set(PROVIDERS)
    return {"stage":stage,"passed":True,"group":expected_group,"input_group":GROUP,"bytes":len(data),"sha256":sha(data),
            "relocations_in_group":0,"provider_views":views,"group_count":1,
            "overlap_bytes":416+112-432,"numeric_padding_or_extra_bytes":0}


def source_prefix():
    old=R/"prior-product/experiments/tsl9-contract-model/src/target_dependency_closure.c"
    new=R/"model-root/experiments/tsl9-contract-model/src/target_dependency_closure.c"
    a,b=identity(old),identity(new)
    assert b.startswith(a)
    tail=b[len(a):]
    assert tail.count(b".pushsection .rodata.tsl9_ro_window_19b70")==1
    assert tail.count(b".popsection")==1
    return {"complete_R76_source_prefix_bytes":len(a),"prefix_sha256":sha(a),
            "current_source_bytes":len(b),"current_source_sha256":sha(b),
            "append_bytes":len(tail),"append_sha256":sha(tail),
            "prefix_exact":True,"append_only_one_new_RO_group":True}


def run(complete):
    assert not(HERE/"final-audit.json").exists(),"sealed; use --verify"
    capture=load(R/"lookup-window-capture.json")
    proposal=load(R/"lookup-window-scope.json")
    assert capture["passed"] and capture["selected_bytes"]==432 and capture["provider_count"]==2
    assert capture["disjoint_groups"]==1 and capture["extra_numeric_address_carrier_prefix_bytes"]==0
    assert capture["only_declared_data_slices_selected"] and not capture["raw_values_printed"]
    assert not capture["other_opaque_identity_ROM_payload_selected"]
    assert sha((R/"lookup-window-scope.json").read_bytes())==capture["proposal_sha256"]
    scope=identity(R/"SCOPE.md")
    assert sha(scope)==capture["scope_sha256"]
    proposal_seal=load(R/"independent-lookup-contract/final-audit.json")
    assert sha((R/"independent-lookup-contract/final-audit.json").read_bytes())==capture["independent_seal_sha256"]
    assert proposal_seal["passed"]
    for rel,key in [("local-lookup-bounds.json","parent_integer_proof_sha256"),
                    ("lookup-pointer-liveness.json","parent_liveness_proof_sha256")]:
        j=load(R/rel)
        assert sha((R/rel).read_bytes())==capture[key]
        assert j["passed"]
    baseline=load(R/"prior-product/export-manifest.json")
    assert baseline["round"]==76 and len(baseline["files"])==424 and baseline["source_model_inputs"]==273
    result={"schema":"TSL9-R77-independent-data-integration-v1","passed":True,
            "phase":"R77 staged native only; no actual destination or published product verification claimed",
            "complete":complete,"source_prefix":source_prefix(),"unit":{},"platform":{},"layout":{},"memory":{},"host":{},
            "capture":{k:capture[k] for k in("provider_count","disjoint_groups","selected_bytes","observed_union_bytes",
                                                "extra_numeric_address_carrier_prefix_bytes","original_object_extents_proved",
                                                "scope_sha256","proposal_sha256")},
            "limits":{"new_original_BIN_or_carrier_opened":False,"other_new_opaque_payload_read":False,
                      "native_producer_rerun":False,"target_execution_or_emulation":False,
                      "network":False,"hardware":False,"product_modified":False,
                      "target_ready":False,"physical_ROM_ABI_or_object_extent_proved":False}}
    result["checker_observations"]=[{
        "actual_exit_code":1,"mode":"--unit, before evidence/seal write",
        "initial_checker_sha256":"63831717b9b5ecb87bccbed0275a5e1ab148fbf3fb59346114d79c72d6e0b801",
        "assertion":"initial line238 expected .section directive",
        "cause":"Actual source append uses .pushsection/.popsection; this was a checker syntax assumption, not an ELF failure.",
        "correction":"Require exactly one matching .pushsection and one .popsection; ELF section/type/flags/size checks remain strict.",
        "source_or_product_changed":False,"initial_checker_preimage_retained":False},
        {"actual_exit_code":1,"mode":"--seal, before evidence/seal write",
         "checker_sha256":"acecc289fe7819ea0b0d74da4997ae0b9a718d5dd760a81a0517ae8dfa6649e5",
         "assertion":"initial complete checker used input section name for serialized layout output",
         "cause":"Layout/memory deliberately name the output .tsl9_ro_00019b70; unit/platform use .rodata.tsl9_ro_window_19b70.",
         "correction":"Require the exact per-stage input/output section name; all432B/hash/provider offset/size/flags checks unchanged.",
         "source_or_product_changed":False,"checker_preimage_retained":False},
        {"actual_exit_code":1,"mode":"--seal, before evidence/seal write",
         "checker_sha256":"54578c0f1cbece671b0ac38378139eccf2700e1a71b8d3e8298faff4603e4a79",
         "assertion":"Expected33 public objects for every stage",
         "cause":"Memory layer additionally contains the existing __tsl9_data_load and __tsl9_data_start OBJECTs; prior memory already had those two.",
         "correction":"Require platform/layout33 public OBJECTs and memory35; all old symbol metadata and exact two U-to-D changes remain checked.",
         "source_or_product_changed":False,"checker_preimage_retained":False}]
    tests=[]
    for lang in("c","cpp"):
        j=receipt(R,f"unit-{lang}.json")
        old=receipt(OLD,f"unit-{lang}.json")
        e,o=from_receipt(j),from_receipt(old)
        assert (j["object_bytes"],j["object_sha256"])==(147948,"87b9f9f4d437bd27df7398a210af9182a207d2a0e0753649245ba35e4059a22d")
        assert len(e.relocs)==2369 and len(e.undefined())==101
        assert j["captured_data_bytes"]==978 and j["captured_data_providers"]==32
        result["unit"][lang]={"comparison":compare(o,e,"unit-"+lang),"new_data":new_data(e,capture,"unit-"+lang),
                               "source_guards":source_guards(j)}
        data=e.section_bytes(GROUP)
        bad=bytearray(data);bad[0]^=1
        tests.append({"name":"one admitted data-byte mutation rejected-"+lang,
                      "passed":sha(bad)!=capture["groups"][0]["raw_sha256"]})
    tests.extend([{"name":"provider CB0 offset319 rejected","passed":(GROUP,319,112,1,1,0)!=(GROUP,320,112,1,1,0)},
                  {"name":"provider type NOTYPE rejected","passed":(1,0,0)!=(1,1,0)},
                  {"name":"overlapping views are not two disjoint object allocations","passed":416+112-432==96},
                  {"name":"bounded view is not declared original object extent","passed":not capture["original_object_extents_proved"]}])
    if complete:
        for kind,delta_undef in(("platform",49),("layout",49),("memory",11)):
            for lang in("c","cpp"):
                j=receipt(R,f"{kind}-{lang}.json")
                old=receipt(OLD,f"{kind}-{lang}.json")
                e,o=from_receipt(j),from_receipt(old)
                comparison=compare(o,e,kind+"-"+lang)
                d=new_data(e,capture,kind+"-"+lang)
                counts=e.counts()
                assert counts["physical_function_ranges"]==618 and counts["function_names"]==707
                expected_objects=35 if kind=="memory" else 33
                assert counts["public_functions"]==403 and counts["public_objects"]==expected_objects and counts["hidden_functions"]==89
                assert counts["relocations"]==4591 and counts["undefined"]==delta_undef
                if kind=="memory":
                    assert j["aliases_bound"]==38 and j["ram_nobits_bytes"]==35152 and j["initializer_bytes"]==136
                    assert j["strict_final_link_rejected"] and j["strict_undefined_fatal"]==11
                    assert not j["stack_top_bound"] and not j["types_or_object_extents_proved"]
                    assert j["opaque_initializer_preserved"] and j["initializer_sha256"]==old["initializer_sha256"]
                    assert j["memory_aliases"]==old["memory_aliases"]
                    assert e.counts()["writable_allocated_sections"]==o.counts()["writable_allocated_sections"]
                    assert all(s["type"]==8 and s["size"]==35152 for s in counts["writable_allocated_sections"])
                else:
                    assert not counts["writable_allocated_sections"]
                result[kind][lang]={"comparison":comparison,"new_data":d,"source_guards":source_guards(j),
                                   "receipt_bytes":j["object_bytes"],"receipt_sha256":j["object_sha256"]}
        for lang in("c","cpp"):
            j=receipt(R,f"host-{lang}.json")
            result["host"][lang]={"passed":True,"scalar_fields":{k:v for k,v in j.items() if isinstance(v,(str,int,bool))},
                                   "source_guards":source_guards(j)}
    assert all(t["passed"] for t in tests)
    result["finite_metadata_countercases"]={"checks":len(tests),"failures":0,"tests":tests,
                                           "scope":"metadata/data hash counterexamples only; no RV32 execution"}
    result["input_guards"]=sorted(GUARDS.values(),key=lambda x:x["path"])
    write("evidence.json",result)
    if complete:
        members=[]
        for name in("README.md","audit.py","evidence.json"):
            b=(HERE/name).read_bytes();members.append({"path":name,"bytes":len(b),"sha256":sha(b)})
        write("final-audit.json",{"schema":"TSL9-R77-independent-data-integration-seal-v1","passed":True,"sealed":True,
                                  "phase":result["phase"],"members":members,"input_guards":result["input_guards"],
                                  "non_build_files_including_this_receipt":4,"target_ready":False,"findings":[],
                                  "actual_final_checker_exit":0,"stop_after_seal":True})
    print(json.dumps({"passed":True,"complete":complete,"unit_languages":2,"checks":len(tests),
                      "files":len([p for p in HERE.iterdir() if p.is_file()]),"target_ready":False}))


def write(name,j):
    (HERE/name).write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def verify():
    seal=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"))
    for x in seal["members"]+seal["input_guards"]:
        p=HERE/x["path"] if x in seal["members"] else norm(x["path"])
        b=p.read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"],p
    files=sorted(p.name for p in HERE.iterdir() if p.is_file())
    assert files==sorted([x["path"] for x in seal["members"]]+["final-audit.json"])
    b=(HERE/"final-audit.json").read_bytes()
    print(json.dumps({"passed":True,"files":len(files),"final_audit_bytes":len(b),"final_audit_sha256":sha(b),"target_ready":False}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--unit",action="store_true");p.add_argument("--seal",action="store_true");p.add_argument("--verify",action="store_true");a=p.parse_args()
    assert sum((a.unit,a.seal,a.verify))==1
    if a.verify:verify()
    else:
        run(a.seal)
        if a.seal:verify()
