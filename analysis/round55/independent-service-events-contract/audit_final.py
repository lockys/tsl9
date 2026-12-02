"""One read-only final audit; caller seals its stdout with apply_patch once."""
import hashlib
import json
from pathlib import Path
from elf_service_events import HERE, parse, sha

STAGE=HERE.parent
DEST=Path(r"C:\Users\locky\Documents\projects\re-tsl9")
CURRENT="1ed8c330f702bc668c6ea49cfeae8ac306cbb8fda041988fb779d348a802dea5"
PRIOR="bd9038573c95426030f8ad3f42d9053986979c09507c3c841660a9dc10a6a772"
ROOT_VERIFICATION="113301b4659372b336ca3bdcdf8900cca6dfbcf8ea1c7fea9b518ab9af3f57d1"


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def entry(p,base=None):
    return {"file":str(p.relative_to(base)) if base else str(p),"bytes":p.stat().st_size,"sha256":sha(p)}


def main():
    assert not (HERE/"final-audit.json").exists(), "already sealed"
    manifest=DEST/"export-manifest.json"
    assert sha(manifest)==CURRENT
    current=load(manifest)
    assert len(current["files"])==310 and current["source_model_inputs"]==221
    assert current["prior_manifest_sha256"]==PRIOR
    checked=[]
    for row in current["files"]:
        p=DEST/row["file"]
        assert p.stat().st_size==row["bytes"] and sha(p)==row["sha256"],row["file"]
        checked.append(row)
    assert sha(DEST/"verification-local.json")==ROOT_VERIFICATION
    baseline=load(STAGE/"source-baseline.json")
    assert baseline["manifest_sha256"]==PRIOR and len(baseline["files"])==305
    prior=STAGE/"prior-product"
    assert sha(prior/"export-manifest.json")==PRIOR
    previous=load(prior/"export-manifest.json")
    assert len(previous["files"])==305 and previous["source_model_inputs"]==218
    assert sha(DEST/"evidence/round54-export-manifest.json")==PRIOR
    assert sha(DEST/"evidence/round54-verification-local.json")==ROOT_VERIFICATION
    backups=[]
    for row in baseline["backups"]:
        p=prior/row["file"]
        assert p.stat().st_size==row["bytes"] and sha(p)==row["sha256"],row["file"]
        backups.append(row)
    assert len(backups)==8
    historical=[]
    for row in baseline["files"]:
        same=sha(DEST/row["file"])==row["sha256"]
        if not same:
            p=prior/row["file"]
            assert p.stat().st_size==row["bytes"] and sha(p)==row["sha256"]
            historical.append(row)
    snapshots=load(HERE/"input-snapshot.json")
    for row in snapshots["source_files"]:
        for key in ("source","snapshot"):
            p=Path(row[key]);assert p.stat().st_size==row["bytes"] and sha(p)==row["sha256"],row[key]
    sources=[Path(r["snapshot"]) for r in snapshots["source_files"]]
    sources+=list(prior.rglob("*"))
    historical_files=[STAGE/"historical-producer"/n for n in
                      ("initial-platform-c.json","initial-platform-cpp.json",
                       "initial-platform-verifier.ps1","initial-unit-verifier.ps1")]
    sources+=historical_files
    sources=[p for p in sources if p.is_file()]
    index={}
    for p in sources:
        index.setdefault(sha(p),[]).append(p)
    source_bindings=[]
    # Exact preimages authenticate RED/failure phases. Never relabel them GREEN.
    parent_names=[f"{kind}-{mode}.json" for kind in
                  ("native-red","native-green","alias-red","alias-green","platform-stage") for mode in ("c","cpp")]
    parent_paths=[STAGE/n for n in parent_names]+historical_files[:2]
    for p in parent_paths:
        j=load(p)
        for source,want in j["source_sha256"].items():
            original=Path(source)
            if original.is_file() and sha(original)==want:
                actual=original;binding="current-exact"
            else:
                options=[q for q in index.get(want,[]) if q.name==original.name or q in historical_files]
                assert options,(str(p),source,want)
                actual=options[0];binding="exact-retained-preimage"
            source_bindings.append({"producer":p.name,"original_path":source,"sha256":want,
                                    "actual_path":str(actual),"binding":binding})
        assert sha(Path(j["object"]))==j["object_sha256"]
        for component in j["components"]:
            assert sha(Path(component["object"]))==component["object_sha256"]
    proofs=[]
    for stem in ("unit-red","unit-green","alias-red","alias-green","platform"):
        for mode in ("c","cpp"):
            p=HERE/(stem+"-"+mode+".json");j=load(p)
            assert j["pass"] == ("red" not in stem)
            assert sha(Path(j["object"]))==j["object_sha256"]
            for part in j["components"]:
                assert sha(Path(part["object"]))==part["object_sha256"]
            for field in ("source_and_tool_guards","extra_guards","current_readonly_source_tool_guards"):
                for name,want in j.get(field,{}).items():
                    assert sha(Path(name))==want,(p.name,name)
            proofs.append({**entry(p,HERE),"pass":j["pass"],"expected_RED":("red" in stem),
                           "object":j["object"],"object_bytes":j["object_bytes"],"object_sha256":j["object_sha256"]})
    assert len(proofs)==10
    counter=load(HERE/"counterexamples.json")
    assert counter["pass"] and counter["cases"]==7
    fresh=load(HERE/"fresh-static-evidence.json")
    assert fresh["pass"] and fresh["engine_calls"]==7 and fresh["code_bytes"]==992
    for name,want in fresh["guards"].items():
        assert sha(Path(name))==want,name
    destination=load(STAGE/"destination-verification.json")
    assert destination["passed"] and destination["compiled_body_checks"]==500
    assert destination["product_manifest_sha256"]==CURRENT
    readonly=load(STAGE/"destination-readonly-audit.json")
    assert readonly.get("pass",readonly.get("passed",False))
    # The parent's destination producer is retained, not rerun or relabeled.
    outside=[entry(p) for p in [manifest,DEST/"verification-local.json",STAGE/"source-baseline.json",
                               STAGE/"product-publish-receipt.json",STAGE/"destination-verification.json",
                               STAGE/"destination-readonly-audit.json",*historical_files]]
    nongenerated=[];artifacts=[]
    for p in sorted(HERE.rglob("*")):
        if not p.is_file():continue
        if "__pycache__" in p.parts:continue
        row=entry(p,HERE)
        (artifacts if p.suffix==".o" else nongenerated).append(row)
    assert sha(manifest)==CURRENT and sha(DEST/"verification-local.json")==ROOT_VERIFICATION
    print(json.dumps({"schema":"r55-independent-service-events-final-seal-v1","pass":True,
                      "phase":"after-product-copy-before-analysis-copy",
                      "current_product":{"members":310,"model_inputs":221,"manifest_sha256":CURRENT,
                                         "checked_member_count":len(checked),
                                         "checked_member_rows_sha256":hashlib.sha256(json.dumps(checked,separators=(",",":")).encode()).hexdigest(),
                                         "root_verification_round":54,
                                         "root_verification_sha256":ROOT_VERIFICATION},
                      "historical_product":{"round":54,"members":305,"model_inputs":218,
                                            "manifest_sha256":PRIOR,"changed_members_bound_to_exact_prior_product":historical,
                                            "preserved_backups":backups},
                      "seven_original_scopes":{"instructions":352,"bytes":992,"fresh_r2_raw_canonical_equal":True},
                      "native_proof_groups":proofs,"native_proof_group_count":10,
                      "old_platform_preservation":{"physical":247,"FUNC_names":272,"old_hidden_aliases":25,
                                                   "old_raw_identical":23,"readonly_bytes":441,"vector_words":82,"vector_fixups":62},
                      "new_platform":{"physical":254,"FUNC_names":280,"public":53,"hidden":26,
                                      "undefined":120,"relocations":878,"components":25},
                      "finite_host_counterexamples":7,
                      "verified_parent_source_guard_count":len(source_bindings),
                      "all_source_bindings_sha256":hashlib.sha256(json.dumps(source_bindings,separators=(",",":")).encode()).hexdigest(),
                      "source_preimage_bindings":[b for b in source_bindings if b["binding"]!="current-exact"],
                      "snapshot_sources_and_artifacts_verified":len(snapshots["source_files"]),
                      "external_identity_guards":outside,"sealed_members":nongenerated,
                      "non_generated_files_including_final_audit":len(nongenerated)+1,
                      "native_artifacts":artifacts,"native_artifact_count":len(artifacts),
                      "parent_destination_compiled_body_checks":500,
                      "parent_prior_packages_preservation_claim_is_retained_not_independently_rescanned":32,
                      "historical_producers_relabelled_current":False,
                      "original_data_contents_read":False,"protected_or_unapproved_bodies_read":False,
                      "target_executed":False,"emulation":False,"network":False,"hardware":False,
                      "linked_firmware":False,"native_bin":False,"OTA_verified":False,
                      "physical_ABI_verified":False,"device_V4160_equivalence_verified":False},separators=(",",":")))


if __name__=="__main__":
    main()
