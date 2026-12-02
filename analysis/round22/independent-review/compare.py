"""Static candidate comparison; all results go to stdout, no target execution."""
from __future__ import annotations

import hashlib
import json
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
ROUND = HERE.parent
RUNTIME = ROOT / "apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
CANON = ROOT / "apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
R2 = Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
REDACT = {0x13EFC, 0x13F00}
FILES = ["events/native-evidence.json", "config-report/evidence.json", "consumer-deps/evidence.json"]
FILES += [str(p.relative_to(ROUND)).replace("\\", "/") for p in sorted((ROUND/"action-closure").glob("evidence-*.json"))]
for folder in sorted(ROUND.glob("closure-pass*")):
    FILES += [str(p.relative_to(ROUND)).replace("\\", "/") for p in sorted(folder.glob("evidence-*.json"))]
FRESH = [
    ("five-phase-dispatch",0xE0AA,0xEA36),
    ("mutable-event-fanout",0x1651A,0x165CC),
    ("record-admission",0x1775E,0x177D0),
    ("record-queue",0x17650,0x176CC),
    ("rf-task",0x174CC,0x17650),
    ("rf-init-and-readiness",0x17966,0x17A22),
    ("shared-config-reset",0xDF44,0xE030),
    ("config-command-dispatch",0x13E6A,0x14A54),
    ("startup-copy-and-zero",0x183FE,0x1844C),
    ("six-case-complete",0x17E26,0x17EBC),
    ("passed-callback-helper",0xF332,0xF384),
    ("passed-callback-wrappers",0xF53C,0xF604),
    ("rom-scheduler-witness",0x8E64,0x8E82),
    ("rom-clear-witness",0xB060,0xB072),
    ("rom-copy-first-witness",0x17FB4,0x17FE6),
    ("rom-copy-second-witness",0x180CC,0x180D6),
    ("mode-dependent-delayed-consumer",0xB480,0xB4EE),
    ("config-cancel-target",0x9AB0,0x9AC2),
    ("default-record-cancel-target",0x176CC,0x1771C),
    ("zero11-parameter-profile",0x8518,0x8590),
]
ANCHORS = {
    0xE0AC:"bltu a5, a2, 0xea34", 0xE0D4:"sb a0, 262(gp)",
    0xE0E0:"sb a5, 269(gp)", 0xE11C:"sb a5, 270(gp)",
    0xE57E:"jal ra, 0xb532", 0xE584:"lbu a5, 270(gp)",
    0xE58C:"beq s1, a5, 0xe692", 0xE74A:"jal ra, 0x843a",
    0xE74E:"xori a0, a0, 1", 0xE752:"li a1, 1", 0xE754:"andi a0, a0, 255",
    0xE758:"jal ra, 0x17048", 0xE9D2:"j 0x15378", 0xE9DA:"jal ra, 0x15378",
    0x1539A:"bltu a4, a5, 0x1553a", 0x153AC:"sb zero, 357(gp)",
    0x153B0:"li a2, 1",0x153B2:"li a1, 3",0x153B4:"li a0, 0",0x153B8:"j 0x17dfa",
    0x16532:"li s2, 254", 0x16536:"lw a5, 0(s3)",
    0x16548:"jal ra, 0x15378", 0x1654C:"addi s0, s0, 2",0x1655E:"li s2, 36",
    0x16584:"jal ra, 0x1775e",0x165AA:"jal ra, 0x1775e",
    0x17762:"bltu a5, a1, 0x177ce",0x1779A:"sb a4, 367(gp)",
    0x177A8:"sb a5, 368(gp)",0x177B8:"sb a1, 376(gp)",
    0x14148:"jalr a5",0x1415A:"jalr a5",0x1415C:"jal ra, 0x12f58",
    0x14180:"andi a5, a5, 8",0x14186:"jal ra, 0xe096",
    0x1483C:"bne s3, a5, 0x13eae",0x1484C:"addi a4, gp, 96",
    0x14932:"li a5, 258",0x14950:"addi a4, gp, 104",0x1497C:"addi a4, gp, 100",
    0x149C2:"lbu a1, 2(s0)",0x149CA:"bltu a5, a1, 0x13eae",0x149D2:"jal ra, 0x1775e",
    0x17372:"sw a5, 1074(a4)",0x171F4:"lw t1, 4(a5)",0x17206:"sw zero, 1438(a5)",
    0x1720C:"jr t1",0x17488:"addi a5, a5, -74",0x17504:"addi a5, a5, -198",
    0x179FE:"jalr a5",0x17A00:"sb a0, 108(gp)",
    0x1841A:"addi a2, gp, 136",0x18442:"sw zero, 0(a0)",0x18448:"bltu a0, a1, 0x18442",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    raw = RUNTIME.read_bytes()
    canonical_bytes = CANON.read_bytes()
    assert sha(raw)=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert sha(canonical_bytes)=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    by = {o["addr"]:o for o in json.loads(canonical_bytes)}
    summary=[]
    for relative in FILES:
        path=ROUND/relative
        data=load(path)
        count=hidden=0
        for scope in data["scopes"]:
            for row in scope.get("records",scope.get("instructions",[])):
                count+=1
                va=row["addr"]; old=by.get(va)
                if old is None:
                    assert va==0x8518 and row["size"]==2 and row["bytes"]=="3d43" and row["opcode"]=="li t1, 15"
                    assert raw[va-0x8000:va-0x8000+2].hex()==row["bytes"]
                    continue
                assert row["size"]==old["size"],(relative,hex(va),"size")
                if va in REDACT:
                    assert row.get("redacted") and "bytes" not in row and "opcode" not in row
                    assert row["original_instruction_sha256"]==sha(bytes.fromhex(old["bytes"]))
                    hidden+=1
                else:
                    assert row["bytes"]==old["bytes"] and row["opcode"]==old["opcode"],(relative,hex(va),"instruction mismatch")
                    assert row["bytes"]==raw[va-0x8000:va-0x8000+row["size"]].hex(),(relative,hex(va),"raw mismatch")
        summary.append({"path":relative,"sha256":sha(path.read_bytes()),"scopes":len(data["scopes"]),"rows":count,"redacted_rows":hidden,"candidate_rows_bound_to_raw":True})
    fresh=[]
    for name,lo,hi in FRESH:
        proc=subprocess.run([str(R2),"-N","-q","-n","-a","riscv","-b","32","-m","0x8000","-c",f"pDj {hi-lo} @ {lo};q",str(RUNTIME)],capture_output=True,text=True,encoding="utf-8",timeout=40,check=True)
        decoded=json.loads(proc.stdout)
        cursor=lo;hidden=0
        for row in decoded:
            va=row["addr"];old=by.get(va)
            assert va==cursor
            cursor+=row["size"]
            assert row["bytes"]==raw[va-0x8000:cursor-0x8000].hex()
            if old is None:
                assert va==0x8518 and row["size"]==2 and row["bytes"]=="3d43" and row["opcode"]=="li t1, 15"
            else:
                assert row["size"]==old["size"] and row["bytes"]==old["bytes"] and row.get("opcode")==old.get("opcode")
            hidden+=va in REDACT
        assert cursor==hi and not proc.stderr.strip()
        fresh.append({"id":name,"lo":hex(lo),"hi_exclusive":hex(hi),"rows":len(decoded),"redaction_guarded_in_memory":hidden,"raw_exact":True,"canonical_exception":("0x8518 is an entry overlapping the canonical illegal row at0x8516; raw/fresh decode proves li t1,15" if lo==0x8518 else None),"all_other_rows_canonical_exact":True})
    for va,opcode in ANCHORS.items():
        assert va not in REDACT and by[va].get("opcode")==opcode,(hex(va),"semantic anchor mismatch")
    phase=[hex(0x19DD4+struct.unpack_from("<i",raw,0x19DD4-0x8000+4*i)[0])for i in range(5)]
    assert phase==["0xe0d0","0xe9c4","0xe508","0xe7d6","0xe9d6"]
    event82_87=[hex(0x19E60+struct.unpack_from("<i",raw,0x19E60-0x8000+4*(event-5))[0])for event in range(82,88)]
    assert event82_87==["0xe5b8"]*5+["0xe74a"]
    assert 0x17484-74==0x1743A and 0x17500-198==0x1743A
    assert (0x183FE+(0x1FFEC<<12)-1022)&0xffffffff==0x20004000
    assert (0x18436+(0x1FFF4<<12)+1306)&0xffffffff==0x2000C950
    assert 0x1840E+(2<<12)+978==0x1A7E0
    # Source-bound indirect transfers: confirm actual register loads and guards.
    for va,opcode in {
        0x8E6C:"lui a4, 0x40",0x8E70:"lw t1, 88(a4)",0x8E80:"jr t1",
        0xB060:"lui a5, 0x40",0xB064:"lw t1, 72(a5)",0xB070:"jr t1",
        0x17FBA:"lui a5, 0x40",0x17FC6:"lw a4, 76(a5)",
        0x17FE4:"jalr a4",0x180D4:"jalr a4",0xF34C:"jalr a5",
        0x17E32:"li a2, 5",0x17E3E:"bltu a2, a4, 0x17e6a",0x17E5A:"jr a4",
    }.items():
        assert by[va]["opcode"]==opcode,(hex(va),"indirect transfer source proof")
    assert [o["addr"]for o in by.values()if o.get("jump")==0xF332]==[0xF560,0xF592,0xF5C4,0xF5F6]
    for pc,offset,target in [(0xF540,-444,0xF384),(0xF572,-494,0xF384),(0xF5A4,-376,0xF42C),(0xF5D6,-426,0xF42C)]:
        assert by[pc]["opcode"]=="auipc a5, 0x0"
        assert by[pc+4]["opcode"]==f"addi a5, a5, {offset}"
        assert pc+offset==target
        tail=next(o for o in by.values()if o.get("jump")==0xF332 and o["addr"]>pc)
        assert not any(o.get("type")=="call"or(o.get("opcode","").startswith("jalr "))for o in by.values()if pc<o["addr"]<tail["addr"])
    six=[hex(0x1A788+struct.unpack_from("<i",raw,0x1A788-0x8000+4*i)[0])for i in range(6)]
    assert six==["0x17e5c","0x17e92","0x17ea0","0x17eae","0x17ea0","0x17eae"]
    for va,opcode in {0x16932:"li a2, 11",0x16938:"li a1, 0",0x1693A:"addi a0, sp, 18",0x16942:"jal ra, 0x8518",0x851C:"bleu a2, t1, 0x8542",0x8542:"sub a3, t1, a2",0x8546:"slli a3, a3, 0x2",0x8548:"auipc t0, 0x0",0x854C:"add a3, a3, t0",0x854E:"jr 10(a3)"}.items():
        assert by[va]["opcode"]==opcode
    assert 0x8548+4*(15-11)+10==0x8562
    prior=load(ROUND.parent/"twenty-first-round/call-frontier.json")
    intervals=[(x["start"],x["end_exclusive"])for x in prior["intervals"]if x["coverage"]in("full_function","full_body_envelope","complete_instruction_interval")]
    supplied=set()
    for relative in FILES:
        for scope in load(ROUND/relative)["scopes"]:
            supplied.update(row["addr"]for row in scope.get("records",scope.get("instructions",[])))
    def covered(va):
        return va in supplied or any(lo<=va<hi for lo,hi in intervals)
    missing=[hex(x["target"])for x in prior["uncovered_targets"]if not covered(x["target"])]
    action=load(ROUND/"action-closure/coverage-index.json")
    assert not [x for x in action["direct_edges"]if not covered(x["target"])]
    print(json.dumps({"status":"pass","phase":"post-candidate comparison","candidate_artifacts":summary,"independent_fresh_ranges":fresh,"semantic_anchors":len(ANCHORS),"phase_targets":phase,"event82_87_phase2_table_targets":event82_87,"callback1743a_two_direct_callers":True,"six_new_unique_indirect_sites_source_bound":True,"six_case_table_targets":six,"all_action_closure_direct_edges_have_body_bytes":True,"prior_frontier_current_union_uncovered_targets":missing,"reset_path_zero_region":["0x20004088","0x2000c950"],"comparison_is_static_not_runtime":True,"raw_comparison_is_not_a_goal_status":True,"root_goal_completion_claim":False,"network":False,"original_execution":False,"emulation":False,"hardware":False},indent=2))


if __name__=="__main__":
    main()
