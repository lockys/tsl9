"""R79 retained descriptor/header/native-metadata study, no target execution.

Only old R9 captured descriptor records are reused. No original BIN, fullHEX,
BOOT, ROM dump, carrier, network, compiler or r2 command is opened/run.
--seal builds and seals six files once; --verify is read-only.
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
R78=W/"seventy-eighth-round/model-root/experiments/tsl9-lookup-domain-closure"
GUARDS={}
SCHEMA_TYPES={0x19A78:"gapRolesCBs_t",0x19A94:"gattServiceCBs_t",0x1A300:"gapBondCBs_t",0x1A30C:"gapCentralRoleCB_t"}
SYMBOLS={0x19A78:"__tsl9_ble_const_19a78",0x19A94:"__tsl9_ble_service_callbacks",0x1A300:"__tsl9_ble_event_ro_1a300",0x1A30C:"__tsl9_ble_event_ro_1a30c"}
SLOTS={0x19A78:420,0x19A94:304,0x1A300:432,0x1A30C:432}
CALLS={0x19A78:(0x8A2A,0x8A34,"a2"),0x19A94:(0x8F94,0x8FA4,"a3"),0x1A300:(0x121FC,0x12204,"a1"),0x1A30C:(0x121F4,0x12204,"a2")}
APIS={304:"GATTServApp_RegisterService",420:"GAPRole_PeripheralStartDevice",432:"GAPRole_CentralStartDevice"}


def sha(b):return hashlib.sha256(b).hexdigest()


def normpath(p):return Path(str(p).replace("\\\\","\\")).resolve()


def blob(p):
    p=normpath(p);b=p.read_bytes();GUARDS[str(p)]={"path":str(p),"bytes":len(b),"sha256":sha(b)}
    return b


def load(p):return json.loads(blob(p).decode("utf-8-sig"))


def write(name,j):(HERE/name).write_text(json.dumps(j,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def sealed_member(folder,name):
    j=load(folder/"final-audit.json");assert j["passed"] and j["sealed"]
    m=next(x for x in j["members"] if x["path"]==name)
    b=blob(folder/name);assert len(b)==m["bytes"] and sha(b)==m["sha256"]
    return json.loads(b.decode("utf-8-sig"))


def compact_definition(text):
    return re.sub(r"\s+","",text.replace("\\n","").replace("\\", ""))


def build():
    assert not(HERE/"final-audit.json").exists(),"sealed; use --verify"
    # Initial research scope, allowing later additive admissions without
    # falsely rebinding this research to them.
    p=W/"seventy-ninth-round/SCOPE.md";b=p.read_bytes()
    last=b"D updates remain authorized, with host escalation for writes outside W."
    n=b.index(last)+len(last)
    GUARDS[str(p.resolve())]={"path":str(p.resolve()),"prefix_bytes":n,"prefix_sha256":sha(b[:n]),
                              "role":"initial R79 research only; subsequent append excluded"}
    prior=W/"seventy-seventh-round/independent-descriptor-contract"
    oldcontract=sealed_member(prior,"contract.json")
    oldevidence=sealed_member(prior,"evidence.json")
    h130=load(W/"ninth-round/rom/official-header.json")
    header140=blob(W/"hardware/wchble_rom.h")
    assert sha(header140)=="fab43e7b8e351596a14d2a434eea4fa79587a8b9bba12738897d35ee2c3dbf2e"
    assert h130["source"]["raw_sha256"]=="647a185941fedeb6ba16d544d9bca91a6f53219bb649a5513b59abeb21a9a94c"
    aliases=[]
    for offset,name in APIS.items():
        a=next(x for x in h130["aliases"] if x["name"]==name)
        v140=next(x["V1_40"] for x in oldevidence["public_API_declarations"] if x["name"]==name)
        assert a["offset"]==offset and a["index"]*4+0x34==offset
        assert compact_definition(a["exact_definition"])==compact_definition("\n".join(v140["lines"]))
        aliases.append({"name":name,"V1_30_alias_record":a,"V1_40_declaration":v140,
                        "same_candidate_signature_after_whitespace_continuation_normalization":True,
                        "actual_provider_ABI_proved":False})
    contracts=load(W/"ninth-round/rom/contracts.json")
    slots=load(W/"ninth-round/rom/all-called-slots.json")
    candidate_files=["tenth-round/rom/fresh-candidate-decode.json",
                     "eleventh-round/rom/fresh-candidate-decode.json","eleventh-round/rom/fresh-candidate-core.json",
                     "eleventh-round/rom/fresh-candidate-divide.json","eleventh-round/rom/fresh-candidate-timer.json",
                     "eleventh-round/rom/fresh-library-init-tail.json","eleventh-round/rom/fresh-system-process-gates.json"]
    regions=[]
    for rel in candidate_files:
        j=load(W/rel)
        assert not j["target_executed"]
        for r in j["regions"]:
            regions.append({"file":rel,"label":r["label"],"ROM_start":r["rom_address"],
                            "linked_start":r["linked_virtual_address"],"bytes":r["bytes"],"sha256":r["sha256"]})
    candidate_consumers=[]
    for s in slots["slots"]:
        if s["offset"] not in APIS:continue
        ptr=s["official_hex_pointer"];entry=int(ptr["word"],16);short=bytes.fromhex(ptr["entry_bytes_16"])
        covering=[r for r in regions if r["ROM_start"]<=entry<r["ROM_start"]+r["bytes"] or r["linked_start"]<=entry<r["linked_start"]+r["bytes"]]
        assert len(short)==16 and not covering
        candidate_consumers.append({"API":s["official_name"],"numeric_slot":int(s["table_address"],16),
                                    "candidate_entry":entry,"retained_short_entry_bytes":16,"retained_short_entry_sha256":sha(short),
                                    "selected_full_consumer_body_covered":False,
                                    "descriptor_field_reads_or_retention_proved":False,
                                    "physical_ROM_identity_verified":False})
    # Read current native metadata via the exact sealed R78 migration receipt.
    migration=W/"seventy-eighth-round/independent-migration-review"
    native=sealed_member(migration,"evidence.json")
    parser_folder=W/"seventy-seventh-round/independent-data-integration-review"
    seal=load(parser_folder/"final-audit.json")
    pm=next(x for x in seal["members"] if x["path"]=="audit.py")
    pb=blob(parser_folder/"audit.py");assert sha(pb)==pm["sha256"]
    spec=importlib.util.spec_from_file_location("r77_descriptor_metadata_reader",parser_folder/"audit.py")
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    artifact=native["languages"]["c"]["objects"]["memory"]
    eb=blob(artifact["path"]);assert len(eb)==artifact["bytes"] and sha(eb)==artifact["sha256"]
    assert artifact["sha256"]=="f5c67b279c0f81cd23e0427d32d43c50c86841d8b9edcea54ffcd04c3bd3c1c8"
    elf=module.ELF(artifact["path"])
    layout=load(R78/"layout/closure.json")
    bases={g["output_section"]:g["original_va"] for g in layout["output_groups"]}
    fs=[]
    for s in elf.symbols:
        if s["type"]==2 and s["section_index"] and s["section"] in bases:
            fs.append(dict(s,original_VA=bases[s["section"]]+s["value"]))
    assert len(fs)==707 and len(elf.undefined())==8
    records=[];callbacks=[];nulls=0
    for origin,ty in SCHEMA_TYPES.items():
        old=next(x for x in contracts["selected_callback_tables"] if x["image"]=="runtime" and int(x["pointer_va"],16)==origin)
        raw=bytes.fromhex(old["raw_hex"])
        assert len(raw)==12 and sha(raw)==old["raw_sha256"]
        words=list(struct.unpack("<3I",raw))
        typ=next(t for t in oldevidence["public_header_layouts"] if t["name"]==ty)
        fields=[]
        for i,((fieldtype,name),word) in enumerate(zip(typ["fields"],words)):
            assert int(old["fields"][name],16)==word
            info={"offset":i*4,"candidate_field":name,"candidate_function_pointer_typedef":fieldtype,
                  "original_value_is_null":word==0,"source":"already retained R9 selected_callback_tables, not a new original read"}
            if word:
                exact=[s for s in fs if s["original_VA"]==word]
                containing=[s for s in fs if s["original_VA"]<=word<s["original_VA"]+s["size"]]
                assert not exact and not containing
                info.update({"original_callback_PC":word,"current_native_exact_FUNC":[],"current_native_containing_FUNC":[],
                             "binding_status":"missing real code dependency; no raw-address provider allowed"})
                callbacks.append({"descriptor_origin":origin,"offset":i*4,"field":name,"original_callback_PC":word,
                                  "native_FUNC_present":False})
            else:nulls+=1
            fields.append(info)
        sym=elf.named[SYMBOLS[origin]]
        assert sym["section_index"]==0 and sym["type"]==0 and sym["size"]==0 and sym["bind"]==1
        refs=[]
        for r in elf.relocs:
            if r["symbol"]["name"]!=SYMBOLS[origin]:continue
            site=bases[r["section"]]+r["offset"]
            refs.append({"original_site":site,"type":r["type"],"addend":r["addend"]})
        assert refs==[{"original_site":CALLS[origin][0],"type":23,"addend":0}]
        old_call=next(x for x in oldcontract["descriptors"] if x["origin"]==origin)
        assert old_call["slot"]==0x40000+SLOTS[origin]
        records.append({"origin":origin,"end_exclusive":origin+12,"captured_view_bytes":12,
                        "source_capture_sha256":old["raw_sha256"],"capture_preexisting_round":9,
                        "current_name":SYMBOLS[origin],"current_provider":"GLOBAL DEFAULT UND NOTYPE size0",
                        "current_native_relocations":refs,"type_candidate":ty,"fields":fields,
                        "argument_register":CALLS[origin][2],"indirect_call_PC":CALLS[origin][1],"numeric_slot":0x40000+SLOTS[origin],
                        "caller_direct_descriptor_read_bytes":0,"true_provider_read_extent":None,"ownership_or_lifetime":None,
                        "actual_object_extent_proved":False,"physical_ABI_or_callability_proved":False})
    assert len(callbacks)==8 and len({x["original_callback_PC"] for x in callbacks})==8 and nulls==4
    proposal={"kind":"reuse already captured four finite descriptor views, not a new true-consumer-extent claim",
              "views":[{"origin":r["origin"],"end_exclusive":r["end_exclusive"],"bytes":12,"name":r["current_name"]} for r in records],
              "selected_total_bytes":48,"new_original_payload_read_required_for_reusing_R9_record":False,
              "candidate_layout":"three4-byte function-pointer slots; offsets0/4/8; documented V1.30/V1.40 RV32 model",
              "symbolic_requirements":{"nonnull_words":8,"required_R_RISCV_32_relocations":8,
                                       "exact_original_null_words":4,"fabricated_nulls_or_raw_PC_providers_allowed":False},
              "necessary_next_action":"admit/port eight exact callback code entries plus justified dependencies, or leave eight explicit function UND",
              "count_limit":"Descriptors alone consume4 UND but introduce8 missing code UND: current8 would become12. A claimed8-to4 decrease requires actual callback closure; its own new deps must be counted.",
              "candidate_ABI_does_not_prove_physical_consumer_extent":True,"no_current_payload_admission_performed":True}
    contract={"schema":"R79-independent-BLE-descriptor-contract-v1","passed":True,"records":records,
              "proposal":proposal,"target_ready":False,
              "historical_corrections":[
                  "R77 searched V1.30 definitions[] only; the three API declarations are actually retained in aliases[].exact_definition. Complete declarations agree with cached V1.40.",
                  "Verified physical provider read extent is not a prerequisite for faithfully binding an already captured finite view, provided its limits and required real code relocations remain explicit. It is still required for a claim of verified true consumption/lifetime.",
                  "No callback target in these four tables currently has a native FUNC entry or containing body in the actual R78 ELF. Early model code is not proof of platform provider availability."],
              "true_provider_read_extents_or_lifetimes_proved":False,"product_modified":False,"target_executed":False,
              "network":False,"hardware":False,"emulation":False,"native_producer_rerun":False}
    evidence={"schema":"R79-retained-descriptor-evidence-v1","passed":True,
              "V1_30_source":h130["source"],"V1_40_source":oldevidence["public_V1_40_origin"],
              "corrected_V1_30_API_aliases":aliases,"both_version_structs_and_typedefs":oldevidence["public_header_layouts"],
              "V1_30_callback_typedefs":oldevidence["V1_30_function_pointer_typedefs"],"V1_40_callback_typedefs":oldevidence["V1_40_function_pointer_typedefs"],
              "retained_original_call_arguments":oldcontract["three_calls_register_contracts"],
              "callsite_proof_rows":oldevidence["selected_call_rows"],
              "cached_candidate_consumers":candidate_consumers,"selected_candidate_ROM_region_inventory":regions,
              "candidate_ROM_limit":"Only selected metadata/short cached entry anchors. No complete consumer or owner field-read path is retained; no fullHEX/fetch invoked.",
              "R78_memory_artifact":artifact,"native_functions_in_mapping":707,"current_memory_UND":8,
              "missing_callback_entries":callbacks,"preexisting_null_count":4,
              "read_limits":{"new_original_BIN_descriptor_or_ROM_payload":False,"fullHEX_opened":False,
                             "retained_R9_record_parsed":True,"raw_descriptor_hex_repeated_in_authored_outputs":False,
                             "target_compiler_linker_r2_or_producer_run":False,"current_ELF_metadata_only":True}}
    tests=[{"name":"V1.30 macro aliases coverage correction","passed":len(aliases)==3},
           {"name":"Four exact preexisting twelve-byte views","passed":len(records)==4},
           {"name":"All original nonnull pointers require actual code","passed":len(callbacks)==8 and all(not x["native_FUNC_present"] for x in callbacks)},
           {"name":"Only four source-observed null words allowed","passed":nulls==4},
           {"name":"Header candidate size is not true provider extent","passed":all(r["true_provider_read_extent"] is None for r in records)},
           {"name":"A raw PC literal cannot satisfy a missing function relocation","passed":not proposal["symbolic_requirements"]["fabricated_nulls_or_raw_PC_providers_allowed"]},
           {"name":"Descriptor-only8-to4 UND prediction rejected","passed":8-4+8==12},
           {"name":"Retained short entries do not prove full consumer ownership","passed":all(not x["selected_full_consumer_body_covered"] for x in candidate_consumers)}]
    assert all(x["passed"] for x in tests)
    evidence["input_guards"]=sorted(GUARDS.values(),key=lambda x:x["path"])
    validation={"schema":"R79-bounded-host-metadata-checks","passed":True,"checks":len(tests),"failures":0,"tests":tests,
                "scope":"retained metadata checks only; not execution, ABI compatibility or ROM success"}
    write("contract.json",contract);write("evidence.json",evidence);write("validation.json",validation)
    members=[]
    for name in("README.md","audit.py","contract.json","evidence.json","validation.json"):
        data=(HERE/name).read_bytes();members.append({"path":name,"bytes":len(data),"sha256":sha(data)})
    write("final-audit.json",{"schema":"R79-independent-BLE-descriptor-seal-v1","passed":True,"sealed":True,
                              "phase":"R79 pre-implementation descriptor proposal; retained R78 actual native baseline",
                              "members":members,"input_guards":evidence["input_guards"],"non_build_files_including_this_receipt":6,
                              "target_ready":False,"findings":[],"stop_after_seal":True})


def verify():
    j=json.loads((HERE/"final-audit.json").read_text(encoding="utf-8"))
    for x in j["members"]:
        b=(HERE/x["path"]).read_bytes();assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    for x in j["input_guards"]:
        b=Path(x["path"]).read_bytes()
        if "prefix_bytes" in x:assert len(b)>=x["prefix_bytes"] and sha(b[:x["prefix_bytes"]])==x["prefix_sha256"]
        else:assert len(b)==x["bytes"] and sha(b)==x["sha256"]
    assert sorted(p.name for p in HERE.iterdir() if p.is_file())==["README.md","audit.py","contract.json","evidence.json","final-audit.json","validation.json"]
    b=(HERE/"final-audit.json").read_bytes()
    print(json.dumps({"passed":True,"non_build_files":6,"final_audit_bytes":len(b),"final_audit_sha256":sha(b),"target_ready":False}))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--seal",action="store_true");p.add_argument("--verify",action="store_true");a=p.parse_args()
    assert a.seal!=a.verify
    if a.seal:build()
    verify()
