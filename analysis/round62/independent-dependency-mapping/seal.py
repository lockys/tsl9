"""One final reference-only identity guard and seal; no destination access."""
import hashlib
import json
from pathlib import Path

OWN=Path("apk-analysis/tsl9-function-hardware/sixty-second-round/independent-dependency-mapping")
PRIOR=Path("apk-analysis/tsl9-function-hardware/sixty-first-round")


def identity(p):
    b=p.read_bytes()
    return {"path":p.as_posix(),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


final=OWN/"final-audit.json"
assert not final.exists(),"sealed package must not be rewritten"
e=load(OWN/"mapping-evidence.json")
guards=e["inputs"]+[r["identity"]for r in e["source_identities"]]
for r in e["ELF_metadata"]:guards += [r["receipt"],r["elf"]]
for r in guards:assert identity(Path(r["path"]))==r
old_final=PRIOR/"independent-callee-mapping/final-audit.json"
assert identity(old_final)["sha256"]=="0b5b0af95d3eb6e80a5576a5abc1ea14089e28fc4ccc957c70a0c8efdfc6ce83"
old=load(old_final)
old_mapping=next(r for r in old["files_excluding_final"]if r["path"].endswith("/mapping-evidence.json"))
assert identity(Path(old_mapping["path"]))==old_mapping
assert e["instructions"]==53 and e["byte_extent"]==172
assert len(e["PC_pairs"])==2 and len(e["direct_transfers"])==3 and e["self_references"]==[]
assert e["new_aliases_required"]==0 and e["new_data_symbols_required"]==0 and e["unknown_direct_dependencies"]==[]
assert e["expected_relocation_contracts"]==7
assert {(r["pc"],r["target"],r["rd"],r["bytes"])for r in e["direct_transfers"]}=={
    ("0x17a7a","0x12864","ra",4),("0x95f2","0x93ee","ra",2),("0x962e","0x9388","x0",2)}
for r in e["data_reuse"]:assert int(r["target"],0)-int(r["base"],0)==r["addend"]
assert all(not r["R61_native_body_intersections"]for r in e["existing_native_overlap_checks"])
files=[identity(p)for p in sorted(OWN.iterdir())if p.is_file()and p!=final]
assert len(files)==5,"exactly six final non-build files required"
out={"kind":"R62-independent-dependency-mapping-final-audit","status":"PASS",
     "phase":"R62 metadata investigation bound to retained immutable R61 sources/ELFs; destination not accessed",
     "parent_supplied_R61_baseline":{"members":343,"inputs":237,"manifest_sha256":"6c2b06cbd1e515a15926b8d35a593b5f214748eb1eb0757f87646fe014191880","verification_sha256":"bf8499b8b47d0981f514db5f200e10ec60c554eafd12f7889baf594b3e587d05","destination_independently_hashed":False},
     "identity_guard_checks":len(guards),"prior_independent_seal_identity_verified":True,
     "scope":{"functions":2,"instructions":53,"byte_extent_metadata":172,"PC_pairs":2,"direct_transfers":3,"expected_relocation_contracts":7},
     "reuse":{"public_direct_body":1,"existing_hidden_aliases":2,"new_aliases_required":0,"data_symbols_reused":2,"new_data_symbols":0,"unknown_direct_dependencies":0},
     "old_root_names":["tsl9_runtime_unported_17a22","tsl9_event_reference_95ec"],
     "existing_native_overlap":False,"new_raw_firmware_or_initialized_data_reads":False,
     "unadmitted_downstream_body_reads":False,"compilation":False,"target_execution_emulation":False,"network":False,"hardware":False,
     "product_or_stage_writes":False,"files_excluding_final":files,"non_build_files_including_final":6,"sealed":True}
final.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
assert load(final)==out
assert len([p for p in OWN.iterdir()if p.is_file()])==6
print(json.dumps({"final_audit":identity(final),"non_build_files":6,"identity_checks":len(guards)}))
