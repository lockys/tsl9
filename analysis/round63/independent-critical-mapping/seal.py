"""One read-only metadata guard and six-file seal; no destination access."""
import hashlib
import json
import runpy
from pathlib import Path

OWN=Path("apk-analysis/tsl9-function-hardware/sixty-third-round/independent-critical-mapping")


def identity(p):
    b=p.read_bytes();return {"path":p.as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))


final=OWN/"final-audit.json";assert not final.exists(),"sealed package must not be rewritten"
d=load(OWN/"dependency-evidence.json");s=load(OWN/"scope-evidence.json")
guards=d["inputs"]+list(d["source_identities"].values())+s["inputs"]+s["source_identities"]
for r in d["component_metadata"]:guards.append(r["object"])
for r in d["aggregate_ELFs"]:guards += [r["receipt"],r["ELF"]]
for expected in guards:assert identity(Path(expected["path"]))==expected
assert d["UND_total"]==136 and sum(d["classification_counts"].values())==136
assert d["classification_counts"]=={"data-or-layout-address":60,"resident-ROM-handoff":1,"opaque-address-only":4,"direct-code-callee":66,"declared-code-address-only":5}
assert d["orphan_UND_without_component_relocation"]==[]and d["native_relocations_without_original_site_mapping"]==[]
assert len(d["component_metadata"])==31
assert d["direct_body_reference_totals"]["occurrences"]==67 and d["direct_body_reference_totals"]["unique_symbols"]==66
assert d["direct_body_reference_totals"]["sole_immediate_dispatch_owner_symbols"]==62
assert s["scope"]["instructions"]==1419 and s["scope"]["bytes"]==3494
assert len(s["external_direct_transfers"])==207 and len(s["internal_compressed_jumps"])==2
delta=s["closure_delta"];assert delta["external_direct_unique"]==94 and delta["existing_body_starts"]==9
assert delta["new_aliases_required"]==4 and delta["unknown_direct_targets"]==85 and delta["overlap_with_prior_und_numeric_references"]==[]
reader=runpy.run_path(str(OWN/"analyze.py"),run_name="r63_seal_metadata_reader")["elf_metadata"]
cpp=d["aggregate_ELFs"][1]["ELF"];cm=reader(Path(cpp["path"]));cs={x["name"]:x for x in cm["symbols"]}
for r in s["direct_target_mapping"]:
    if "private_or_public_symbol"not in r:continue
    old=r["private_or_public_symbol"];new=cs[old["name"]]
    assert(new["binding"],new["type"],new["visibility"],new["size"])==(old["binding"],old["type"],old["visibility"],old["size"])and new["section"]!=0
    for alias in r["same_body_global_aliases"]:
        a=cs[alias["name"]];assert a["binding"]==1 and a["type"]==2
        assert(a["section"],a["value"],a["size"])==(new["section"],new["value"],new["size"])
for target in delta["new_unknown_direct_target_set"]:
    suffix="_"+target[2:]
    assert not any(x["section"]!=0 and x["name"].endswith(suffix)and not x["name"].startswith(".")for x in cm["symbols"])
current=(OWN/"analyze.py").read_bytes()
fixed=b'integer(r["target"])==0x40000';initial=b'r["target"]==0x40000'
assert current.count(fixed)==1
preimage=current.replace(fixed,initial,1)
initial_sha=hashlib.sha256(preimage).hexdigest();assert initial_sha=="b6ef705b43b8f330b46eceda21d08b2618593d2cb335cbd5641b508164508880"
files=[identity(p)for p in sorted(OWN.iterdir())if p.is_file()and p!=final];assert len(files)==5
out={"kind":"R63-independent-critical-mapping-final-audit","status":"PASS",
     "phase":"R63 retained-R62 metadata and admitted15378 operand analysis; no product/destination access",
     "parent_supplied_baseline":{"round":62,"members":349,"inputs":240,"manifest_sha256":"3b5a452d877348e2283b75823a5cd3233500435b5e7630680dcb4b4e26f6f13a","verification_sha256":"23feb9506a6f3c33f92ce9ae35a104b70228c0d088c3019f19f1a0437af4b9af","delivery_sha256":"71828018f33e54be21b45f77d4f4791ce447dbd5388602b9fb4c4f0df03e0aac","destination_independently_hashed":False},
     "identity_checks":len(guards),"UND_classification":d["classification_counts"],"UND_total":136,
     "component_owners":31,"native_UND_relocations":sum(len(x["actual_native_relocations"])for x in d["symbols"]),"orphan_UND":0,"unmapped_original_sites":0,
     "body_direct":{"occurrences":67,"unique_symbols":66,"sole_immediate_dispatch_owner_symbols":62},
     "bounded_source_indirect_sites":len(d["source_labelled_indirect_transfers"]),"complete_call_graph_proved":False,
     "selected_scope":{"instructions":1419,"bytes":3494,"external_direct":207,"unique_targets":94,"existing_bodies":9,"new_aliases":4,"new_unknown_direct":85,"new_opaque_addresses":2,"prior_UND_numeric_overlap":0,"table_ordinals":253,"table_unique_targets":171},
     "CPP_known9_bindings_and_unknown85_absence_verified":True,
     "initial_host_assert_correction":{"initial_script_sha256":initial_sha,"initial_exception":"AssertionError due hex-string versus integer metadata comparison","reversible_old_expression":initial.decode(),"reversible_corrected_expression":fixed.decode(),"exact_initial_preimage_hash_verified":True},
     "no_new_raw_firmware_or_referenced_data_contents":True,"table_raw_hex_or_ordinal_words_consumed":False,"unadmitted_downstream_body_reads":False,
     "compilation":False,"target_execution_emulation":False,"network":False,"hardware":False,"product_stage_oldseal_changes":False,
     "files_excluding_final":files,"non_build_files_including_final":6,"sealed":True}
final.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
assert load(final)==out and len([p for p in OWN.iterdir()if p.is_file()])==6
print(json.dumps({"final_audit":identity(final),"non_build_files":6,"identity_checks":len(guards),"UND":136,"scope_direct_unknown":85}))
