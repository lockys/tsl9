"""Independent25-object compile and bounded preservation metadata audit."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from elf_service_events import HERE, body, check, own_relocs, parse, resolve, sha
from verify_native import build, flags, TOOLS


def physical(e):
    fns = {n:q for n,q in e["symbols"].items() if q["section"] and q["type"] == 2 and q["bytes"]}
    return fns, {(q["section"],q["value"],q["bytes"]) for q in fns.values()}


def readonly(e):
    result = {}
    for i,s in enumerate(e["sections"]):
        if s[1] == 1 and s[2]&2 and not s[2]&4 and s[5]:
            value = e["data"][s[4]:s[4]+s[5]]
            rel = [(r["offset"],r["type"],r["symbol"]["name"],r["addend"])
                   for r in e["relocs"] if r["section"] == i]
            result[e["names"][i]] = {"bytes": s[5], "sha256": hashlib.sha256(value).hexdigest(),
                                      "relocations": rel}
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpp", action="store_true")
    ap.add_argument("--reuse-existing", action="store_true")
    a = ap.parse_args()
    mode = "cpp" if a.cpp else "c"
    parent = HERE/"parent-receipts"/("platform-stage-"+mode+".json")
    prior = HERE.parent.parent/"fifty-fourth-round"/("platform-stage-"+mode+".json")
    pj, oldj = [json.loads(p.read_text()) for p in (parent,prior)]
    oldpath = Path(oldj["object"])
    assert sha(oldpath) == oldj["object_sha256"]
    platform = HERE/"green-input/verify-image-platform-native.ps1"
    parts = re.search(r"foreach\(\$nativeUnit in @\((.*?)\)\)",platform.read_text(encoding="utf-8-sig"),re.S)
    units = re.findall(r"'([^']+)'",parts.group(1))
    assert len(units) == 25
    files = [HERE/"green-input/src"/(n+".c") for n in units]
    extra = {str(p): sha(p) for p in [Path(__file__),platform,parent,prior,oldpath]}
    if a.reuse_existing:
        directory=HERE/"build"/("platform-"+mode)
        links=list(directory.glob("linked-*.o"));assert len(links)==1
        obj=links[0];components=[]
        for unit in files:
            matches=list(directory.glob(unit.stem+"-*.o"));assert len(matches)==1
            part=matches[0]
            components.append({"source":str(unit),"source_sha256":sha(unit),"object":str(part),
                               "object_sha256":sha(part),"object_bytes":part.stat().st_size})
        current=files+list(files[0].parent.glob("*.h"))+[TOOLS/n for n in ("clang.exe","ld.lld.exe","llvm-readelf.exe")]
        audit={"object":str(obj),"object_sha256":sha(obj),"object_bytes":obj.stat().st_size,
               "components":components,"compiler_flags":flags(a.cpp),
               "read_only_artifact_reuse_no_recompile":True,
               "compiled_by_initial_checker_preimage":str(HERE/"verify_platform-initial.py.txt"),
               "initial_checker_sha256":sha(HERE/"verify_platform-initial.py.txt"),
               "current_readonly_source_tool_guards":{str(p):sha(p) for p in current}}
    else:
        obj,audit = build(files[0],a.cpp,"platform-"+mode,files)
    assert sha(obj) == pj["object_sha256"]
    e,old = parse(obj),parse(oldpath)
    proof = check(e)
    oldf,oldphys = physical(old)
    newf,newphys = physical(e)
    assert len(oldf) == 272 and len(oldphys) == 247
    assert len(newf) == 280 and len(newphys) == 254
    preserved = []
    for name,q in oldf.items():
        nq = newf[name]
        assert (q["type"],q["bind"],q["visibility"],q["bytes"]) == (nq["type"],nq["bind"],nq["visibility"],nq["bytes"])
        assert body(e,name) == body(old,name)
        preserved.append({"symbol":name,"bytes":q["bytes"],"old_emitted_bytes_preserved":True,
                          "sha256":hashlib.sha256(body(e,name)).hexdigest()})
    oldhidden = {n:q for n,q in oldf.items() if q["bind"] == 1 and q["visibility"] == 2}
    newhidden = {n:q for n,q in newf.items() if q["bind"] == 1 and q["visibility"] == 2}
    assert len(oldhidden) == 25 and len(newhidden) == 26 and set(oldhidden) < set(newhidden)
    newalias = newhidden["tsl9_internal_rtc_select_1950c"]
    target = newf["tsl9_rtc_startup_1950c"]
    assert (newalias["section"],newalias["value"],newalias["bytes"]) == (target["section"],target["value"],6)
    public = [n for n in e["exports"] if e["symbols"][n]["visibility"] == 0]
    assert len(public) == 53 and len(e["undefined"]) == 120 and len(e["relocs"]) == 878 and not e["writable"]
    ro,oldro = readonly(e),readonly(old)
    assert ro == oldro and sum(x["bytes"] for x in ro.values()) == 441
    vector = e["symbols"]["tsl9_vector_table"] if "tsl9_vector_table" in e["symbols"] else None
    vector_names = [n for n,q in e["symbols"].items() if q["section"] and q["type"]==1 and q["bytes"]==328]
    assert len(vector_names)==1
    vr = own_relocs(e,vector_names[0]); vb=body(e,vector_names[0])
    assert len(vb)==328 and len(vr)==62 and all(r["type"]==1 for r in vr)
    assert sum(int.from_bytes(vb[i:i+4],"little")==0 for i in range(0,328,4))==82
    # Relocatable table placeholders are zero;62 exact slot-to-symbol mappings
    # are preserved by the readonly-section comparison, not numeric old targets.
    oldparts = {Path(c["object"]).stem.rsplit("-",1)[0]:c for c in oldj["components"]}
    nowparts = {Path(c["object"]).stem.rsplit("-",1)[0]:c for c in audit["components"]}
    assert len(oldparts)==24 and len(nowparts)==25
    rawproof=[]
    for name,c in oldparts.items():
        n=nowparts[name]
        same=c["object_sha256"]==n["object_sha256"]
        assert same == (name!="target_ble_services")
        rawproof.append({"component":name,"prior_sha256":c["object_sha256"],
                         "current_sha256":n["object_sha256"],"unchanged":same})
    resolved=[]
    for r in e["relocs"]:
        name=r["symbol"]["name"]
        if name in ("tsl9_runtime_unported_112be","tsl9_runtime_unported_196b0"):
            assert resolve(e,r,name) and e["symbols"][name]["type"]==2
            resolved.append({"symbol":name,"type":r["type"],"defined_exact_section_value":True})
    assert len(resolved)==2 and all(r["type"]==23 for r in resolved)
    shared=[r for r in proof["direct_edge_proofs"] if r["target"] in
            ("tsl9_internal_scheduler_register_9102","tsl9_internal_rtc_select_1950c")]
    assert len(shared)==3 and all(r["type"]==17 and r["defined_target"] for r in shared)
    assert extra == {p:sha(Path(p)) for p in extra}
    print(json.dumps({"schema":"r55-independent25-component-platform-v1","pass":True,"mode":mode,
                      **audit,**proof,"extra_guards":extra,"parent_object_SHA_exact_match":True,
                      "old_physical_bodies":247,"old_FUNC_names":272,"new_physical_bodies":254,"new_FUNC_names":280,
                      "old_body_proofs":preserved,"old_hidden_aliases_preserved":25,"current_hidden_aliases":26,
                      "raw_component_proofs":rawproof,"unchanged_prior_raw_components":23,
                      "public_symbols":len(public),"undefined_count":120,"relocations":878,
                      "readonly_sections":ro,"readonly_total_bytes":441,"vector_words":82,"vector_symbol_fixups":62,
                      "old_IRQ_reset_and_MEPC_functions_among_preserved_bodies":True,
                      "newly_defined_existing_callback_address_references":resolved,
                      "defined_shared_helper_direct_edges":shared,"defined_contexts_checked":5,
                      "new_data_allocation":False,
                      "original_data_contents_read":False,"target_executed":False,"emulation":False,
                      "network":False,"hardware":False,"native_bin":False,"linked_image":False},separators=(",",":")))


if __name__=="__main__":
    main()
