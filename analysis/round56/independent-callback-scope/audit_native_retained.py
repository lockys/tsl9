"""R56 read-only ELF/source proof and finite in-memory host checker mutants."""
import copy
import hashlib
import json
import struct
import sys
from pathlib import Path
from capture_canonical import HERE,sha

OLD=HERE.parent.parent/"fifty-fifth-round/independent-service-events-contract"
sys.path.insert(0,str(OLD))
from elf_service_events import body,own_relocs,parse,resolve

NAMES={0x13156:"tsl9_runtime_unported_13156",0x13960:"tsl9_ble_queue_copy_13960",
       0x13cac:"tsl9_ble_queue_route_13cac",0x13cc8:"tsl9_runtime_unported_13cc8"}
ALIAS="tsl9_internal_ble_frame_8cfa";TARGET="tsl9_ble_frame_8cfa"
CALLS={0x13994:(ALIAS,1),0x13cc0:(ALIAS,0),0x13cc4:(NAMES[0x13960],0),0x13d20:(NAMES[0x13cac],1)}
PAIRS={0x13156:(0x1315a,25),0x13ce0:(0x13ce4,24)}


def own_check(e,red=False):
    original=json.loads((HERE/"selected-canonical.json").read_text())["functions"]
    proofs=[];edgeproof=[];pairproof=[]
    for f in original:
        start,end=int(f["start"],16),int(f["end_exclusive"],16)
        name=NAMES[start];q=e["symbols"][name];a=body(e,name)
        raw=b"".join(bytes.fromhex(o["bytes"]) for o in f["body"])
        records=own_relocs(e,name);rs={r["relative_offset"]:r for r in records}
        assert q["type"]==2 and len(rs)==len(records)
        masks=[];wanted={}
        if red:
            assert a==bytes.fromhex("8280") and not records
        else:
            assert len(a)==end-start
            for site,(low,kind) in PAIRS.items():
                if not start<=site<end:continue
                off,lo=site-start,low-start;hi,l=rs[off],rs[lo]
                assert hi["type"]==23 and l["type"]==kind
                assert not resolve(e,hi,"__tsl9_config_records")
                assert l["symbol"]["section"]==q["section"] and l["symbol"]["value"]+l["addend"]==q["value"]+off
                x,y=[struct.unpack_from("<I",z,off)[0] for z in (a,raw)]
                m=0x1fff07f if kind==25 else 0xfffff
                u,v=[struct.unpack_from("<I",z,lo)[0] for z in (a,raw)]
                assert x&0xfff==y&0xfff and u&m==v&m
                assert x&0xfffff000==0 and u&(0xffffffff^m)==0
                wanted[off],wanted[lo]=23,kind;masks.extend([(off,off+4),(lo,lo+4)])
                pairproof.append({"site":hex(site),"low_site":hex(low),"lo_type":kind,"symbol":"__tsl9_config_records",
                                  "numeric_origin":"0x2000c790","own_anchor_and_all_register_bits":True})
            for site,(target,rd) in CALLS.items():
                if not start<=site<end:continue
                off=site-start;r=rs[off]
                assert r["type"]==17
                defined=resolve(e,r,target)
                x,y=[struct.unpack_from("<I",z,off)[0] for z in (a,raw)]
                assert x&0xfff==y&0xfff and (x>>7&31)==rd and x&0xfffff000==0
                wanted[off]=17;masks.append((off,off+4))
                edgeproof.append({"site":hex(site),"target":target,"rd":rd,"width":4,"type":17,"defined":defined})
            assert {o:r["type"] for o,r in rs.items()}==wanted
        left,right=bytearray(a),bytearray(raw)
        for lo,hi in masks:left[lo:hi]=bytes(hi-lo);right[lo:hi]=bytes(hi-lo)
        match=left==right;assert match!=red
        proofs.append({"symbol":name,"original_start":hex(start),"original_end_exclusive":hex(end),
                       "bytes":len(a),"expected_bytes":end-start,"unrelocated_bytes_equal":match,
                       "emitted_sha256":hashlib.sha256(a).hexdigest(),"normalization_ranges":masks,
                       "ROM_reads_store_order_all_branches_and_raw_a0_assignments_unmasked":True})
    return {"bodies":proofs,"direct_edge_proofs":edgeproof,"PC_pair_proofs":pairproof,
            "body_mismatches":4 if red else 0}


def physical(e):
    fs={n:q for n,q in e["symbols"].items() if q["section"] and q["type"]==2 and q["bytes"]}
    return fs,{(q["section"],q["value"],q["bytes"]) for q in fs.values()}


def check_alias(e):
    x,y=e["symbols"][ALIAS],e["symbols"][TARGET]
    assert x["bind"]==1 and x["type"]==2 and x["visibility"]==2
    assert (x["section"],x["value"],x["bytes"])==(y["section"],y["value"],280)


def ro(e):
    return {e["names"][i]:(s[5],hashlib.sha256(e["data"][s[4]:s[4]+s[5]]).hexdigest(),
                           [(r["offset"],r["type"],r["symbol"]["name"],r["addend"]) for r in e["relocs"] if r["section"]==i])
            for i,s in enumerate(e["sections"]) if s[1]==1 and s[2]&2 and not s[2]&4 and s[5]}


def main():
    stage=HERE.parent
    receipts=[stage/f"{kind}-{mode}.json" for kind in ("unit-red","unit-green","alias-red","alias-green","platform") for mode in ("c","cpp")]
    inputs=[Path(__file__),HERE/"selected-canonical.json",HERE/"retained-selected-proof.json",stage/"native-specs.json",
            OLD/"elf_service_events.py"]+receipts
    parsed={};records=[];guards={str(p):sha(p) for p in inputs};historical_bindings=[];guard_count=0
    possible=list((stage/"native-red-input").rglob("*"))+list((stage/"native-alias-red-input").rglob("*"))
    possible=[p for p in possible if p.is_file()]
    specs=json.loads((stage/"native-specs.json").read_text())
    assert [(f["start"],f["bytes"],f["name"]) for f in specs]==[(0x13156,10,NAMES[0x13156]),(0x13960,90,NAMES[0x13960]),(0x13cac,28,NAMES[0x13cac]),(0x13cc8,130,NAMES[0x13cc8])]
    for path in receipts:
        j=json.loads(path.read_text());obj=Path(j["object"]);assert sha(obj)==j["object_sha256"]
        guards[str(obj)]=sha(obj);e=parse(obj);parsed[path.stem]=e
        for component in j["components"]:
            p=Path(component["object"]);assert sha(p)==component["object_sha256"];guards[str(p)]=sha(p)
        for source,want in j["source_sha256"].items():
            p=Path(source);guard_count+=1
            if not p.is_file() or sha(p)!=want:
                matches=[q for q in possible if q.name==p.name and sha(q)==want];assert matches,(path.name,source)
                p=matches[0];historical_bindings.append({"producer":path.name,"compiled_source":source,"exact_preimage":str(p),"sha256":want})
            assert sha(p)==want;guards[str(p)]=want
        for field in ("compiler","linker"):
            p=Path(j[field]);assert sha(p)==j[field+"_sha256"];guards[str(p)]=sha(p)
        red="-red-" in path.name;proof={}
        if path.name.startswith("unit-"):
            proof=own_check(e,red)
            fs,ph=physical(e)
            assert len(fs)==4 and len(ph)==4 and len(e["exports"])==2 and not ro(e) and not e["writable"]
            assert len(e["relocs"])==(0 if red else 8)
            assert set(e["undefined"])==(set() if red else {"__tsl9_config_records",ALIAS})
        elif path.name.startswith("alias-"):
            assert (ALIAS in e["symbols"])!=red
            if not red:check_alias(e)
            oldj=json.loads((OLD/("platform-"+("cpp" if "cpp" in path.name else "c")+".json")).read_text())
            old=parse(Path(oldj["object"]));names=[n for n in old["symbols"] if n in ("tsl9_ble_frame_8cfa","tsl9_runtime_unported_82c8")]
            assert len(names)==2
            assert all(body(e,n)==body(old,n) for n in names)
            proof={"old_two_bodies_exact_bytes":True,"old_names":names,"missing_aliases":[ALIAS] if red else [],"new_body_allocated":False}
        else:
            proof=own_check(e)
            check_alias(e);mode="cpp" if "cpp" in path.name else "c"
            old_receipt=OLD/("platform-"+mode+".json");oldj=json.loads(old_receipt.read_text());oldpath=Path(oldj["object"])
            assert sha(oldpath)==oldj["object_sha256"];guards[str(old_receipt)]=sha(old_receipt);guards[str(oldpath)]=sha(oldpath)
            old=parse(oldpath);of,op=physical(old);nf,np=physical(e)
            assert (len(of),len(op),len(nf),len(np))==(280,254,285,258)
            assert all(body(e,n)==body(old,n) and all(e["symbols"][n][k]==q[k] for k in ("type","bind","visibility","bytes")) for n,q in of.items())
            assert ro(e)==ro(old) and sum(v[0] for v in ro(e).values())==441
            public=sum(e["symbols"][n]["visibility"]==0 for n in e["exports"])
            hidden=sum(e["symbols"][n]["visibility"]==2 for n in e["exports"])
            assert (public,hidden,len(e["undefined"]),len(e["relocs"]))==(55,27,118,886)
            oldparts={Path(c["object"]).stem.rsplit("-",1)[0]:c for c in json.loads((stage.parent/"fifty-fifth-round"/("platform-stage-"+mode+".json")).read_text())["components"]}
            newparts={Path(c["object"]).stem.rsplit("-",1)[0]:c for c in j["components"]}
            assert len(oldparts)==25 and len(newparts)==26
            assert all((c["object_sha256"]==newparts[n]["object_sha256"])==(n!="target_bridge_frame") for n,c in oldparts.items())
            callbacks=[r for r in e["relocs"] if r["type"]==23 and r["symbol"]["name"] in (NAMES[0x13156],NAMES[0x13cc8])]
            assert len(callbacks)==2 and all(resolve(e,r,r["symbol"]["name"]) for r in callbacks)
            aliasrefs=[p for p in proof["direct_edge_proofs"] if p["target"]==ALIAS]
            assert len(aliasrefs)==2 and all(p["defined"] for p in aliasrefs)
            proof.update({"old_254_physical_280_names_preserved":True,"old26_aliases_preserved":True,
                          "new_physical":258,"new_FUNC_names":285,"public":55,"hidden":27,"undefined":118,"relocations":886,
                          "old_raw_SHA_unchanged":24,"changed_container_only":"target_bridge_frame",
                          "readonly441_and_vector_IRQ_reset_bindings_preserved":True,
                          "old_R55_callback_address_refs_now_defined":2,"new8CFA_alias_refs_defined":2})
        assert j["passed"]!=red
        records.append({"producer":str(path),"receipt_sha256":sha(path),"expected_RED":red,
                        "parent_passed":j["passed"],"object":str(obj),"object_bytes":j["object_bytes"],
                        "object_sha256":sha(obj),"independent_readonly_proof_passed":True,**proof})
    base=parsed["unit-green-c"];cases=[]
    def mutation(label,name,offset,bit):
        e=copy.deepcopy(base);q=e["symbols"][name];s=e["sections"][q["section"]]
        data=bytearray(e["data"]);data[s[4]+q["value"]+offset]^=bit;e["data"]=bytes(data)
        try:own_check(e)
        except (AssertionError,KeyError):cases.append({"case":label,"rejected":True})
        else:raise AssertionError(label)
    mutation("13156 zero-store register changed",NAMES[0x13156],6,16)
    mutation("13CC8 second live handle load altered",NAMES[0x13cc8],0x13d12-0x13cc8,4)
    mutation("13CAC rd0 tail turned into rd1 call",NAMES[0x13cac],0x13cc0-0x13cac,128)
    altered=copy.deepcopy(parsed["platform-c"]);altered["symbols"][ALIAS]["visibility"]=0
    try:check_alias(altered)
    except AssertionError:cases.append({"case":"8CFA alias loses HIDDEN visibility","rejected":True})
    assert len(cases)==4 and all(sha(Path(p))==v for p,v in guards.items())
    print(json.dumps({"schema":"r56-independent-readonly-native-proof-v1","pass":True,"guards":guards,
                      "producer_groups":records,"producer_group_count":10,"parent_source_guard_count":guard_count,
                      "exact_historical_source_preimages":historical_bindings,"host_counterexamples":cases,
                      "counterexamples":4,"independent_target_compile":False,"fresh_engine_rerun":False,
                      "parent_ELF_used_as_retained_artifact_not_own_producer":True,
                      "target_executed":False,"emulation":False,"network":False,"hardware":False,
                      "new_original_data_contents_read":False,"linked_firmware":False,"native_bin":False},separators=(",",":")))


if __name__=="__main__":main()
