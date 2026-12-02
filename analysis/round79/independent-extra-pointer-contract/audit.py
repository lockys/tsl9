"""R79 bounded code-operand study; no firmware execution/emulation or data read.

Only exact selected canonical rows and retained R78 native metadata are used.
The small arithmetic checks are integer implications, not an instruction
interpreter. No original BIN/ROM/payload/target/producer is opened or run.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
W=HERE.parents[1]
WORKSPACE=W.parents[1]
GUARDS={}
POINTERS={0x8E12:[0x9CB4,0x9D48,0x13E38,0x1479E,0x14828],0x9DFA:[0x9CC8],
          0x13D4A:[0x134B8,0x13528,0x135A8],0x13D9C:[0x13C0E,0x13F5A,0x13F8A,0x1407E,0x149F2]}
SINKS={0x9CB4:(0x9CBC,0x9102),0x9CC8:(0x9CD0,0x9102),0x9D48:(0x9D54,0x9102),
       0x13E38:(0x13E40,0x9102),0x1479E:(0x147A6,0x9102),0x14828:(0x14086,0x9102),
       0x134B8:(0x134C0,0x9102),0x13528:(0x13530,0x9102),0x135A8:(0x135B0,0x9102),
       0x13C0E:(0x13C18,0x9102),0x13F5A:(0x13F62,0x908E),0x13F8A:(0x13F92,0x908E),
       0x1407E:(0x14086,0x9102),0x149F2:(0x149FA,0x908E)}


def sha(b):return hashlib.sha256(b).hexdigest()


def normpath(p):return Path(str(p).replace("\\\\","\\")).resolve()


def blob(p):
    p=normpath(p);b=p.read_bytes();GUARDS[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b)}
    return b


def load(p):return json.loads(blob(p).decode("utf-8-sig"))


def write(name,j):(HERE/name).write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def pair(hi,lo):
    a=re.fullmatch(r"auipc (\w+), 0x([0-9a-f]+)",hi["opcode"])
    b=re.fullmatch(r"addi (\w+), (\w+), (-?\d+)",lo["opcode"])
    assert a and b and a.group(1)==b.group(1)==b.group(2)
    return (hi["addr"]+int(a.group(2),16)*4096+int(b.group(3)))&0xFFFFFFFF,a.group(1)


def build():
    assert not(HERE/"final-audit.json").exists(),"sealed"
    p=WORKSPACE/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
    raw=blob(p);assert sha(raw)=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    allrows=json.loads(raw.decode("utf-8-sig"))
    # Existing consumer/copy implementations only. No target callback body or
    # protected13EFC/13F00/13E6A/identity chain is selected.
    ranges=[(0x8FF8,0x9058),(0x908E,0x922E),(0x19944,0x199FA),(0x1532C,0x15378)]
    sites={s for xs in POINTERS.values() for s in xs}
    selected=set()
    byall={r["addr"]:r for r in allrows}
    for lo,hi in ranges:selected.update(r["addr"] for r in allrows if lo<=r["addr"]<hi)
    for site in sites:
        selected.update([site,site+4])
        sink,_=SINKS[site]
        if site==0x14828:selected.update([0x14822,0x14826,0x14830,0x14086])
        elif site==0x13C0E:selected.update([0x13C08,0x13C0C,0x13C16,0x13C18])
        else:
            selected.update(r["addr"] for r in allrows if site+8<=r["addr"]<=sink)
    assert not({0x13E6A,0x13EFC,0x13F00}&selected)
    rows={a:{k:byall[a][k] for k in("addr","size","opcode","bytes","type")} for a in selected}
    exact={0x9144:"sw a0, 4(a5)",0x914A:"sw a3, 8(a5)",0x91FA:"sw a0, 4(a5)",
           0x9200:"sw s4, 8(a5)",0x901E:"lw a3, 4(a5)",0x9026:"lw a0, 8(a5)",0x9036:"jalr a3",
           0x902E:"sw zero, 4(a5)",0x9032:"sw zero, 8(a5)",0x90A4:"lw a3, 4(a5)",
           0x90A6:"bne a3, a0, 0x90ee",0x90DC:"sw zero, 4(s1)",0x90E0:"sw zero, 8(s1)",
           0x15356:"li a2, 12",0x15360:"addi a0, sp, 4",0x15362:"jal ra, 0x19944",0x15368:"jal ra, 0x12864",
           0x1998C:"addi a2, a3, -32",0x19990:"bleu a2, a5, 0x199f0",0x199E6:"lw a2, 0(a1)"}
    for a,op in exact.items():assert rows[a]["opcode"]==op,(hex(a),rows[a]["opcode"])
    r78=W/"seventy-eighth-round"
    ev=load(r78/"independent-migration-review/evidence.json")
    seal=load(r78/"independent-migration-review/final-audit.json")
    member=next(m for m in seal["members"] if m["path"]=="evidence.json")
    assert sha(blob(r78/"independent-migration-review/evidence.json"))==member["sha256"]
    parserdir=W/"seventy-seventh-round/independent-data-integration-review"
    ps=load(parserdir/"final-audit.json");pm=next(x for x in ps["members"] if x["path"]=="audit.py")
    assert sha(blob(parserdir/"audit.py"))==pm["sha256"]
    sp=importlib.util.spec_from_file_location("r77_extra_pointer_metadata",parserdir/"audit.py")
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
    obj=ev["languages"]["c"]["objects"]["memory"]
    b=blob(obj["path"]);assert len(b)==obj["bytes"] and sha(b)==obj["sha256"]
    e=m.ELF(obj["path"])
    layout=load(r78/"model-root/experiments/tsl9-lookup-domain-closure/layout/closure.json")
    bases={g["output_section"]:g["original_va"] for g in layout["output_groups"]}
    functions=[dict(s,original_VA=bases[s["section"]]+s["value"]) for s in e.symbols if s["type"]==2 and s["section"] in bases]
    assert len(functions)==707
    pointers=[]
    for target,locs in POINTERS.items():
        uses=[]
        for site in locs:
            value,reg=pair(rows[site],rows[site+4]);assert value==target and reg=="a0"
            sink,callee=SINKS[site]
            assert rows[sink]["opcode"] in("jal ra, "+hex(callee),"j "+hex(callee))
            if site==0x14828:assert rows[0x14830]["opcode"]=="j 0x14086"
            uses.append({"HI":site,"LO":site+4,"register":"a0","sink_PC":sink,"sink_callee":callee,
                         "role":"stored scheduled-callback pointer" if callee==0x9102 else "scheduled-callback identity cancellation key",
                         "transfer_kind":rows[sink]["type"],"invocation_or_success_observed":False})
        existing=[{"name":s["name"],"start":s["original_VA"],"bytes":s["size"]} for s in functions if s["original_VA"]<=target<s["original_VA"]+s["size"]]
        assert not existing
        pointers.append({"target_PC":target,"uses":uses,"current_R78_containing_native_FUNC":[],
                         "code_role_proved_by_consumer":True,"C_function_prototype_or_argument_ownership_proved":False,
                         "proposal":"finite code-only CFG rooted here plus justified dependencies; never bind raw PC as provider"})
    source,reg=pair(rows[0x15358],rows[0x1535C]);assert source==0x19A6C and reg=="a1"
    proof={"source":source,"end_exclusive":source+12,"bytes":12,"HI":0x15358,"LO":0x1535C,
           "copy_call_PC":0x15362,"copy_callee":0x19944,"raw_args":{"a0":"current sp+4","a1":source,"a2":12},
           "frame":"15336 sp-=32; destinationbytes4..15, savedra28..31; bothcounterbranchesjoin15356",
           "next_consumer":{"PC":0x15368,"callee":0x12864,"a0":"sp+4"},
           "condition":"valid stack frame; destination has no32-bit end wrap and, on aligned fastpath, dst>=20; source/destination spans valid",
           "not_unconditional_for_arbitrary_raw_SP":True,"original_object_extent_proved":False,
           "ROM_ABI_needed_for_the_copy_bound":False,"payload_read_or_selected":False,
           "unknowns":["data contents/type/semantics not read","physical stack validity unproved","later12864 payload meaning not classified"]}
    samples=[]
    for dst in(20,24,0x20004004,0x2000FFE4,0xFFFFFFF0):
        end=(dst+12)&0xFFFFFFFF;limit=((end&~3)-32)&0xFFFFFFFF
        assert dst%4==0 and end>=dst and limit<=dst
        samples.append({"dst":dst,"end":end,"raw32_end_aligned_minus32":limit,"36B_path_skipped":True})
    bad=[]
    for dst in(0,4,8,12,16):
        end=dst+12;limit=((end&~3)-32)&0xFFFFFFFF
        assert limit>dst
        bad.append({"dst":dst,"raw32_end_aligned_minus32":limit,"12B_read_bound_not_proved":True})
    contract={"schema":"R79-extra-pointer-and-read-view-contract-v1","passed":True,
              "code_pointers":pointers,"conditional_readonly_view_proposal":proof,
              "scheduler_witness":{"slot_origin":0x2000BE08,"slots":15,"stride":12,
                  "slot_flag":{"offset":0,"width":1},"callback":{"offset":4,"width":4,"stores":[0x9144,0x91FA],"load":0x901E},
                  "argument":{"offset":8,"width":4,"stores":[0x914A,0x91AA,0x9200],"load_to_a0":0x9026},
                  "indirect_call":0x9036,"oneshot_clear_before_call":[0x902E,0x9032],
                  "cancel_compare":0x90A6,"cancel_clear":[0x90DC,0x90E0],
                  "argument_may_be_passed_to_ROM_deallocator_on_update_cancel":[0x9192,0x90BC],
                  "residency_aliasing_lifetime_and_real_event_delivery_not_proved":True},
              "target_ready":False,"new_original_code_or_payload_read":False,"code_CFG_redone":False,
              "target_executed":False,"emulation":False,"network":False,"hardware":False,"product_modified":False}
    evidence={"schema":"R79-extra-pointer-retained-evidence-v1","passed":True,
              "selected_canonical_rows":[rows[a] for a in sorted(rows)],"selected_ranges_existing_consumers":ranges,
              "read_exclusions":"No callback target bodies, protected13E6A/13EFC/13F00, identity bodies, new original payload, ROM or BOOT read",
              "current_native_artifact":obj,"mapping_scope":"707FUNC R78 actual native, not early standalone host models",
              "proposal_drift_note":"Parent35-entry context was observed evolving to36/9532B/3201ops; no parentgraphcount or mutableproposal is used as an oracle here.",
              "code_role_reason":"a0 address is stored in slot+4 by9102, later loaded as a3 and directly JALR'd by8FF8 with a0=slot+8;908E matching is an identity-use only",
              "integer_implication_samples":samples,"raw_low_destination_countercases":bad,
              "integer_check_scope":"static32-bit arithmetic implications only; no instruction emulator or target memory accesses",
              "input_guards":sorted(GUARDS.values(),key=lambda x:x["path"])}
    tests=[{"name":"Fourpointertargets eachformrawa0","passed":len(pointers)==4},
           {"name":"Elevenregistrationusesandthreecanceluses","passed":sum(u["sink_callee"]==0x9102 for p in pointers for u in p["uses"])==11 and sum(u["sink_callee"]==0x908E for p in pointers for u in p["uses"])==3},
           {"name":"14828sharedtailfollowedto14086notlexicalfallthrough","passed":rows[0x14830]["opcode"]=="j 0x14086"},
           {"name":"StoredcallbackwordhasactualnativeJALRconsumer","passed":rows[0x9036]["opcode"]=="jalr a3"},
           {"name":"Copyviewhasexact12operand","passed":rows[0x15356]["opcode"]=="li a2, 12"},
           {"name":"ArbitraryrawSP12Bboundrejected","passed":len(bad)==5},
           {"name":"Noexistingnativebodyinventedforfourtargets","passed":all(not p["current_R78_containing_native_FUNC"] for p in pointers)}]
    assert all(x["passed"] for x in tests)
    write("contract.json",contract);write("evidence.json",evidence)
    write("validation.json",{"schema":"R79-extra-pointer-metadata-validation","passed":True,"checks":len(tests),"failures":0,"tests":tests})
    members=[]
    for name in("README.md","audit.py","contract.json","evidence.json","validation.json"):
        data=(HERE/name).read_bytes();members.append({"path":name,"bytes":len(data),"sha256":sha(data)})
    write("final-audit.json",{"schema":"R79-extra-pointer-contract-seal-v1","passed":True,"sealed":True,"findings":[],
                              "phase":"pre-implementation code/data proposal; retained R78 native baseline",
                              "members":members,"input_guards":evidence["input_guards"],"non_build_files_including_this_receipt":6,
                              "target_ready":False,"stop_after_seal":True})


def verify():
    j=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"))
    for x in j["members"]:
        b=(HERE/x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    for x in j["input_guards"]:
        b=Path(x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    assert sorted(p.name for p in HERE.iterdir() if p.is_file())==["README.md","audit.py","contract.json","evidence.json","final-audit.json","validation.json"]
    b=(HERE/"final-audit.json").read_bytes()
    print(json.dumps({"passed":True,"non_build_files":6,"final_audit_bytes":len(b),"final_audit_sha256":sha(b),"target_ready":False}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seal",action="store_true");p.add_argument("--verify",action="store_true");a=p.parse_args()
    assert a.seal!=a.verify
    if a.seal:build()
    verify()
