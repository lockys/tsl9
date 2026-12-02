"""Offline instruction-pattern census, not execution or CPU emulation.

Inputs are accepted R21 complete intervals (including source-bound R20 bodies)
and actual R22 candidate instruction records. Reports to stdout; never writes.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
ROUND=Path(__file__).resolve().parent.parent
REDACT={0x13EFC,0x13F00}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def clobbers(op,reg):
    if " " not in op:
        return False
    destination=op.split(" ",1)[1].split(",")[0]
    return destination==reg and not op.startswith(("sb ","sh ","sw ","beq ","bne ","blt ","bge "))


def role(ops,start,reg,known):
    stored=[]
    for row in ops[start:start+24]:
        if row["addr"] in REDACT or row["addr"] not in known:
            break
        op=row.get("opcode","")
        if op.startswith(("sw "+reg+",","sh "+reg+",","sb "+reg+",")):
            stored.append({"site":hex(row["addr"]),"opcode":op})
        if row.get("type")in("call","jmp") or op.startswith(("jalr ","jr ")):
            target=row.get("jump")
            kind={0x908E:"cancel_callback_address",0x9102:"schedule_callback_address",0x94CC:"paired_callback_address"}.get(target)
            if kind and reg in("a0","a1"):
                return {"role":kind,"use_site":hex(row["addr"]),"callee":hex(target),"register":reg,"stored_uses":stored}
            if target==0xF332 and reg=="a5":
                return {"role":"passed_callback_to_F332","use_site":hex(row["addr"]),"callee":"0xf332","stored_uses":stored}
            if row["addr"]in(0x16DD6,0x17198,0x173E8,0x179FE)and reg=="a0":
                return {"role":"task_callback_registration_ROM40080","use_site":hex(row["addr"]),"stored_uses":stored}
            return {"role":"other_local_code_reference_requires_use_context","first_transfer":hex(row["addr"]),"transfer_opcode":op,"stored_uses":stored}
        if clobbers(op,reg):
            return {"role":"materialized_code_reference_not_invocation_proof","first_register_redefinition":hex(row["addr"]),"stored_uses":stored}
    return {"role":"materialized_code_reference_not_invocation_proof","stored_uses":stored}


def main():
    canon=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
    runtime=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
    assert sha(canon)=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    assert sha(runtime)=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    ops=load(canon)
    prior_path=ROUND.parent/"twenty-first-round/call-frontier.json"
    prior=load(prior_path)
    intervals=[(x["start"],x["end_exclusive"])for x in prior["intervals"]if x["coverage"]in("full_function","full_body_envelope","complete_instruction_interval")]
    files=[ROUND/"events/native-evidence.json",ROUND/"config-report/evidence.json",ROUND/"consumer-deps/evidence.json"]
    files+=sorted((ROUND/"action-closure").glob("evidence-*.json"))
    for folder in sorted(ROUND.glob("closure-pass*")):
        files+=sorted(folder.glob("evidence-*.json"))
    known={o["addr"]for o in ops if any(lo<=o["addr"]<hi for lo,hi in intervals)}
    for p in files:
        for scope in load(p).get("scopes",[]):
            known.update(o["addr"]for o in scope.get("records",scope.get("instructions",[])))
    candidates=[];caps=[]
    for i,a in enumerate(ops[:-1]):
        if a["addr"]not in known or a["addr"]in REDACT:
            continue
        match=re.fullmatch(r"auipc (\w+), (0x[0-9a-f]+)",a.get("opcode",""))
        if not match:
            continue
        reg=match[1]
        for j,b in enumerate(ops[i+1:i+65],i+1):
            if b["addr"]not in known or b["addr"]in REDACT:
                break
            add=re.fullmatch(r"addi "+reg+", "+reg+r", (-?\d+)",b.get("opcode",""))
            if add:
                high=int(match[2],0)
                if high&(1<<19):
                    high-=1<<20
                target=(a["addr"]+(high<<12)+int(add[1]))&0xffffffff
                if 0x8000<=target<0x199FA:
                    candidates.append({"materialization":hex(a["addr"]),"add_instruction":hex(b["addr"]),"register":reg,"target":hex(target),"target_entry_instruction_available":target in known,"linear_distance_instructions":j-i,"use":role(ops,j+1,reg,known)})
                break
            op=b.get("opcode","")
            if clobbers(op,reg)or b.get("type")in("call","ret","jmp")or op.startswith("jalr "):
                break
        else:
            caps.append(hex(a["addr"]))
    unbound=[x for x in candidates if not x["target_entry_instruction_available"]]
    report={
        "schema":"R22-independent-PC-relative-code-pointer-census-v1",
        "source_hashes":{str(p.relative_to(ROOT)).replace("\\","/"):sha(p)for p in [prior_path,*files]},
        "method":"AUIPC signed20 plus same-register ADDI, through intervening linear instructions until register clobber/control transfer/scope boundary. Immediate pair recognition and limited liveness inspection; no CPU execution or emulation.",
        "code_target_bound":["0x8000","0x199fa"],
        "candidate_count":len(candidates),
        "unique_target_count":len({x["target"]for x in candidates}),
        "maximum_pair_distance":max(x["linear_distance_instructions"]for x in candidates),
        "scan_cap_hits":caps,
        "unbound_candidates":unbound,
        "unbound_unique_targets":sorted({x["target"]for x in unbound}),
        "limits":["A materialized address alone does not establish invocation.","Use role is source-bound to the first linear transfer before a register redefinition; other_local_code_reference requires its enclosing body context.","Does not claim exhaustive arbitrary pointer alias analysis or prove external ROM cannot enter other addresses.","Cancellation-only address references do not themselves execute their target.","Known credential construction instructions are never printed or reproduced."],
        "network":False,"original_execution":False,"emulation":False,"hardware":False,
    }
    if "--all"in sys.argv:
        report["candidates"]=candidates
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
