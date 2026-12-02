"""Final independent static review receipt. Reads files and invokes read-only r2 only.

No original firmware execution, emulation, networking, hardware, or file writes.
--verify also rejects stale saved comparison/census snapshots.
Semantic decisions below record the accompanying audit; counts do not establish them.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROUND=HERE.parent
ROOT=HERE.parents[3]
RUNTIME=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
RUNTIME_SHA="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
CANON_SHA="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
JOBS=[
    ("audit.py",[],"fresh-bounds.json"),
    ("compare.py",[],"comparison.json"),
    ("pointer-census.py",["--all"],"pointer-census.json"),
    ("state-writer-census.py",[],"state-writer-census.json"),
    ("control-state-census.py",[],"control-state-census.json"),
    ("legacy-selectors.py",[],"legacy-selectors.json"),
]
ANCHORS={
    0xE74A:"jal ra, 0x843a",0xE74E:"xori a0, a0, 1",
    0xE754:"andi a0, a0, 255",0xE758:"jal ra, 0x17048",
    0x16536:"lw a5, 0(s3)",0x16548:"jal ra, 0x15378",
    0x1654C:"addi s0, s0, 2",0x16584:"jal ra, 0x1775e",
    0x165AA:"jal ra, 0x1775e",0x17206:"sw zero, 1438(a5)",
    0x1720C:"jr t1",0x1779A:"sb a4, 367(gp)",0x177A8:"sb a5, 368(gp)",
    0xCD76:"sb a3, 453(a2)",0xCD9C:"slli a4, a4, 0x4",
    0xCDA2:"andi a3, a3, 15",0xCDB8:"lbu a5, 0(a4)",
    0xCDC0:"j 0x12864",0xCDD2:"sb a3, 360(a2)",
    0xCDDA:"andi a3, a4, 7",0xCDEC:"sb zero, 332(a3)",
    0xFE2A:"bne s0, a0, 0xfe42",0xFE38:"li a4, 4",
    0xFE3A:"bltu a4, a5, 0xfe4a",0xFE50:"sb a5, 354(gp)",
    0x10164:"sh s0, 80(gp)",0x1016C:"sb zero, 309(gp)",
    0x1017C:"addi a3, gp, 310",0x10240:"sb a5, 82(gp)",
    0x16932:"li a2, 11",0x16938:"li a1, 0",0x16942:"jal ra, 0x8518",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(data):
    return [row for scope in data.get("scopes",[]) for row in scope.get("records",scope.get("instructions",[]))]


def main():
    assert sha(RUNTIME)==RUNTIME_SHA and sha(CANON)==CANON_SHA
    raw=RUNTIME.read_bytes()
    canonical=load(CANON)
    by={x["addr"]:x for x in canonical}
    verify="--verify"in sys.argv
    outputs={}
    job_results=[]
    for script,args,snapshot in JOBS:
        result=subprocess.run([sys.executable,"-X","utf8","-B",str(HERE/script),*args],capture_output=True,text=True,encoding="utf-8",check=True,timeout=180)
        assert not result.stderr.strip(),script
        data=json.loads(result.stdout)
        comparison_contract="full JSON equality"
        if verify:
            saved=load(HERE/snapshot)
            if script=="audit.py":
                keys=("id","start","end_exclusive","size","instructions","sha256")
                assert [{k:x[k]for k in keys}for x in data["ranges"]]==saved["ranges"]
                assert data["source_hashes"]=={"runtime":saved["runtime_sha256"],"canonical":saved["canonical_sha256"]}
                comparison_contract="exact range identities/counts/hashes and source identities match the preserved pre-candidate receipt"
            else:
                assert data==saved,(snapshot,"stale saved evidence")
        outputs[script]=data
        job_results.append({"script":script,"arguments":args,"saved_result":snapshot,"saved_result_matches_contract":verify,"comparison_contract":comparison_contract,"read_only":True})
    compare=outputs["compare.py"]
    pointer=outputs["pointer-census.py"]
    writer=outputs["state-writer-census.py"]
    state=outputs["control-state-census.py"]
    legacy=outputs["legacy-selectors.py"]
    assert compare["status"]=="pass"
    assert not pointer["scan_cap_hits"]and not pointer["unbound_candidates"]
    assert not writer["uncovered_direct_stores"]and not writer["uncovered_bounded_constant_stores"]
    assert not state["uncovered_fixed_writers"]
    assert not legacy["unclassified_targets"]
    excluded={int(x["target"],0)for x in legacy["excluded_targets"]}
    profile={0x8518,0x8590,0x85A2}
    assert len(excluded)==40 and not excluded.intersection(profile)
    assert all(x["source_sites"]and x["selector_witnesses"]and x["reason"]for x in legacy["excluded_targets"])
    for address,opcode in ANCHORS.items():
        assert address not in(0x13EFC,0x13F00)
        assert by[address]["opcode"]==opcode,(hex(address),"semantic anchor")
    graph=load(ROUND/"callgraph.json")
    assert graph["runtime_sha256"]==RUNTIME_SHA and graph["canonical_sha256"]==CANON_SHA
    assert not graph["unbound_new_direct_targets"]and not graph["unbound_new_indirect_sites"]
    frontier={x["target"]for x in graph["legacy_frontier_without_full_body"]}
    assert frontier==excluded|profile
    assert frontier=={int(x,0)for x in compare["prior_frontier_current_union_uncovered_targets"]}
    supplied=set()
    source_files=[]
    for candidate in compare["candidate_artifacts"]:
        path=ROUND/candidate["path"]
        assert sha(path)==candidate["sha256"]
        supplied.update(x["addr"]for x in rows(load(path)))
        source_files.append(path)
    prior_path=ROUND.parent/"twenty-first-round/call-frontier.json"
    intervals=[(x["start"],x["end_exclusive"])for x in load(prior_path)["intervals"]if x["coverage"]in("full_function","full_body_envelope","complete_instruction_interval")]
    def available(va):
        return va in supplied or any(lo<=va<hi for lo,hi in intervals)
    source_count_mismatches=[]
    for source in graph["new_evidence_files"]:
        path=ROUND/source["file"]
        assert sha(path)==source["sha256"]
        actual_rows=len(rows(load(path)))
        if actual_rows!=source["instruction_rows"]:
            source_count_mismatches.append({"file":source["file"],"metadata":source["instruction_rows"],"actual_scope_instruction_records":actual_rows})
    for node in graph["new_CFG_nodes"]:
        assert available(node["entry"])
        for span in node["ranges"]:
            cursor=span["lo"]
            while cursor<span["hi_exclusive"]:
                assert cursor in supplied,(hex(cursor),"CFG instruction not supplied")
                cursor+=by[cursor]["size"]
            assert cursor==span["hi_exclusive"]
    for edge in graph["new_direct_edges"]:
        assert by[edge["site"]].get("jump")==edge["target"],(hex(edge["site"]),"graph edge")
        assert available(edge["target"])or edge["target"]in profile
    for indirect in graph["indirect_sites"]:
        assert indirect["resolutions"]and available(indirect["site"])
        for resolution in indirect["resolutions"]:
            assert(ROUND/resolution["file"]).is_file()
            proof=resolution["proof"]
            assert indirect["site"]in proof.get("sites",[proof.get("site")])
    table_path=ROUND/"closure-pass7/table-proof.json"
    table=load(table_path)
    assert table["runtime_sha256"]==RUNTIME_SHA
    for witness in table["witnesses"]:
        va=witness["va"]
        assert va not in(0x13EFC,0x13F00)
        assert all(by[va][key]==witness[key]for key in("opcode","bytes","size"))
        assert raw[va-0x8000:va-0x8000+witness["size"]].hex()==witness["bytes"]
        assert any(row.get("addr")==va and row.get("bytes")==witness["bytes"]for row in rows(load(ROOT/witness["provider"])))
    assert set(table["decoded_direct_CEBA_callers"])=={0xA148,0xAB90,0xD3D0,0xE074,0xE572}
    assert set(table["identified_active_BF35_values"])=={1,2,3,4,5}
    assert set(table["CF26_LE32_literals"])=={0x01000501,0x01000401,0x01000201}
    t=table["table"]
    assert t["va"]==0x19D10 and t["size"]==96
    table_raw=raw[t["va"]-0x8000:t["va"]-0x8000+t["size"]]
    assert hashlib.sha256(table_raw).hexdigest()==t["sha256"]
    assert b"".join(bytes.fromhex(x["bytes"])for x in t["rows"])==table_raw
    assert not source_count_mismatches,("graph source instruction_rows metadata",source_count_mismatches)
    reviewed=[ROUND/"README.md",ROUND/"CALLGRAPH.md",ROUND/"callgraph.json",table_path,HERE/"expected-facts.json",HERE/"audit.md",HERE/"question-ledger.md",Path(__file__).resolve()]
    reviewed.extend(HERE/name for script,args,snapshot in JOBS for name in(script,snapshot))
    source_files.extend(reviewed)
    requirements=[
        {"id":"G1","decision":"static_semantic_closed","basis":"Fixed BIN identity and prior APK label/A1/A0 index19 binding; no installed-version or physical-class equivalence."},
        {"id":"G2","decision":"static_semantic_closed","basis":"Enable, disable, task, init, report, feedback and reset bodies with exact argument/storage/cancellation distinctions."},
        {"id":"G3","decision":"static_semantic_closed","basis":"All declared producer modes, complete event phases, mutable action/record fanout, local action dependencies and source-bound callback/table contracts."},
        {"id":"G4","decision":"static_semantic_closed","basis":"Pending BF0C/BFB4 and BF34/ID229 consumer chains, delayed callback, native CAN/SPI TX/RX and source-bound external boundaries;8518 only actual len11/fill0."},
        {"id":"G5","decision":"static_semantic_closed","basis":"Pertinent direct/fixed and known-object writers, config/table/default/boot copies, B0 getter suppliers, RF callbacks and reset/cancel/report interactions;40 unrelated input siblings separately witnessed."},
        {"id":"G6","decision":"static_audit_ASM_callgraph_accepted_delivery_pending_root","basis":"Independent frozen expectations, fresh critical decode, byte/graph/table/writer/selector review and readable ASM are accepted. Actual project copy and hash receipt have not been signed off."},
    ]
    print(json.dumps({
        "schema":"R22-independent-final-static-semantic-review-v1","status":"pass",
        "runtime_sha256":RUNTIME_SHA,"canonical_sha256":CANON_SHA,
        "expectations_frozen_before_candidates":True,"seed_addresses_supplied_by_parent":True,
        "semantic_decisions_record_accompanying_audit_not_counts":True,
        "requirements":requirements,"reproduced_jobs":job_results,
        "candidate_instruction_occurrences_including_two_redacted":sum(x["rows"]for x in compare["candidate_artifacts"]),
        "redacted_occurrences_in_candidate_records":sum(x["redacted_rows"]for x in compare["candidate_artifacts"]),
        "independent_fresh_ranges":len(compare["independent_fresh_ranges"]),
        "frozen_core_and_argument_ranges_freshly_redecoded":len(outputs["audit.py"]["ranges"]),
        "pointer_candidates":pointer["candidate_count"],"pointer_unique_targets":pointer["unique_target_count"],
        "uncovered_pointer_candidates":0,"uncovered_named_GP_writers":0,"uncovered_bounded_constant_writers":0,"uncovered_fixed_control_writers":0,
        "required_GP_writer_records":writer["record_count"],"bounded_constant_writer_records":writer["bounded_constant_writer_count"],
        "selected_fixed_reads":state["fixed_read_instruction_count"],"matching_fixed_writers":state["matching_writer_count"],
        "graph_direct_edges_verified":len(graph["new_direct_edges"]),"graph_indirect_sites_with_source_proofs":len(graph["indirect_sites"]),
        "legacy_frontier_decomposition":{"total":len(frontier),"mixed_RX_siblings_with_individual_selector_witness":len(excluded),"actual_parameter_bound_helper_entries":[hex(x)for x in sorted(profile)],"unclassified":0},
        "semantic_anchors":len(ANCHORS),"BF34_witnesses_checked":len(table["witnesses"]),
        "remaining_identified_in_BIN_semantic_gaps":[],
        "external_or_runtime_unknowns":["External API-word pointer values/implementations","Actual scheduling and callback execution","Current RAM/config/tables and arbitrary external RAM/DMA aliases","CAN ACK, radio delivery and vehicle effects","Complete hardware BOM","Installed V4.1.60 byte correspondence","Flash write tail144bytes outside identified112byte initialization"],
        "delivery_status":"pending_root_copy_and_hash_receipt","root_goal_completion_claim":False,
        "source_hashes":{p.relative_to(ROOT).as_posix():sha(p)for p in dict.fromkeys(source_files)},
        "network":False,"original_execution":False,"emulation":False,"hardware":False,"flashing":False,
    },indent=2))


if __name__=="__main__":
    main()
