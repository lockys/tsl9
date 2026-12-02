"""Seal bounded mapping once. Does not access destination or target firmware."""
import hashlib
import json
from pathlib import Path

OWN=Path("apk-analysis/tsl9-function-hardware/sixty-first-round/independent-callee-mapping")
PRIOR=Path("apk-analysis/tsl9-function-hardware/sixtieth-round")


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
old_seal=PRIOR/"independent-event-mapping/final-audit.json"
assert identity(old_seal)["sha256"]=="9131265e703e108de21ec716c4b38aa981dcd3b5cb33f65d8c9ca7fedbf5bb41"
old=load(old_seal)
helper=PRIOR/"independent-event-mapping/map.py"
expected=next(r for r in old["files_excluding_final"]if r["path"].endswith("/map.py"))
assert identity(helper)==expected
assert e["instructions"]==442 and e["byte_extent"]==1252
assert len(e["pairs"])==28 and len(e["direct_transfers"])==15
assert e["expected_linker_contract_count"]==71
assert {(r["pc"],r["rd"])for r in e["compressed_transfers"]}=={("0x94ec","ra"),("0x9524","x0"),("0x17df6","ra")}
assert len(e["four_byte_rd0_tails"])==4
assert len(e["ram_map"])==12 and len(e["base_origins"])==5
for r in e["ram_map"]:assert int(r["target"],0)-int(r["base"],0)==r["addend"]
j=load(PRIOR/"platform-c.json")
assert not any((int(str(r["original_va"]),0)==0x17a22)for k,v in j.items()if k.endswith("_bodies")and isinstance(v,list)for r in v if isinstance(r,dict)and"original_va"in r)
files=[identity(p)for p in sorted(OWN.iterdir())if p.is_file()and p!=final]
out={"kind":"R61-independent-callee-mapping-final-audit","status":"PASS",
     "phase":"R61 operand/source-metadata investigation bound to immutable retained R60 producers; destination not accessed",
     "parent_supplied_product_baseline":{"round":60,"manifest_sha256":"2c5a3a9ff68fbe174e5d7d6186cc76bb6a303db4ddf6ad8d0d9aaaf5655e1d31","members":337,"inputs":234,"independently_rehashed_destination":False},
     "identity_guard_checks":len(guards),"old_ELF_reader_sealed_identity_verified":True,
     "counts":{"selected_functions":8,"instructions":442,"byte_extent_metadata":1252,"PC_pairs":28,"direct_transfers":15,"compressed":3,"four_byte_rd0":4,"expected_relocation_contracts":71,"RAM_targets":12,"data_bases":5},
     "reuse":{"existing_hidden_aliases":2,"new_private_same_body_aliases_required":4,"unread_unknown_direct_callee":"17A22","opaque_address_only":"95EC"},
     "self_references":{"HI_LO_pairs":2,"compressed_recursive_call_site":"17DF6","termination_proven":False},
     "no_raw_firmware_or_data_content_reads":True,"target_compilation":False,"target_execution_emulation":False,"network":False,"hardware":False,"product_or_stage_writes":False,
     "files_excluding_final":files,"non_generated_files_including_final":len(files)+1,"sealed":True}
final.write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
assert load(final)==out
print(json.dumps({"final_audit":identity(final),"non_generated_files":len(files)+1,"identity_checks":len(guards)}))
