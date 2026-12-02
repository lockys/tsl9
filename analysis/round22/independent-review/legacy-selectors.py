"""Static mixed-RX selector witnesses for legacy frontier exclusions.

Traverses CFG edges only, never executes or emulates instructions. A selector
witness is exact equality at its listed source, not an observed CAN message.
"""
import hashlib
import json
import re
import struct
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
ROUND=Path(__file__).resolve().parent.parent
LO=0x14AF8;HI=0x1524E


def load(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    canonical=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
    runtime=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
    assert sha(canonical)=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    assert sha(runtime)=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    ops=load(canonical);by={o["addr"]:o for o in ops}
    prior_path=ROUND.parent/"twenty-first-round/call-frontier.json"
    prior=load(prior_path)
    intervals=[(x["start"],x["end_exclusive"])for x in prior["intervals"]if x["coverage"]in("full_function","full_body_envelope","complete_instruction_interval")]
    known={o["addr"]for o in ops if any(lo<=o["addr"]<hi for lo,hi in intervals)}
    files=[ROUND/"events/native-evidence.json",ROUND/"config-report/evidence.json",ROUND/"consumer-deps/evidence.json"]
    files+=sorted((ROUND/"action-closure").glob("evidence-*.json"))
    for folder in sorted(ROUND.glob("closure-pass*")):files+=sorted(folder.glob("evidence-*.json"))
    for path in files:
        for scope in load(path).get("scopes",[]):known.update(o["addr"]for o in scope.get("records",scope.get("instructions",[])))
    def walk(entry):
        todo=[entry];seen=set();edges=[]
        while todo:
            va=todo.pop()
            if va in seen:continue
            assert len(seen)<1500
            if not LO<=va<HI:continue
            seen.add(va);o=by[va];nxt=va+o["size"];kind=o.get("type");opcode=o.get("opcode","")
            if kind=="ret"or opcode in("ret","mret"):continue
            if kind=="call":
                if "jump"in o:edges.append((va,o["jump"]))
                todo.append(nxt)
            elif kind=="cjmp":todo.extend([o["jump"],o.get("fail",nxt)])
            elif kind=="jmp":
                target=o.get("jump")
                if target is None:continue
                if not LO<=target<HI:edges.append((va,target))
                else:todo.append(target)
            elif opcode.startswith("jalr "):todo.append(nxt)
            elif opcode.startswith("jr "):continue
            else:todo.append(nxt)
        return edges
    selectors=[]
    for a,b in zip(ops,ops[1:]):
        if not 0x14B28<=a["addr"]<=0x14DF8 or a["addr"]+a["size"]!=b["addr"]:continue
        immediate=re.fullmatch(r"li a4, (\d+)",a.get("opcode",""))
        branch=re.fullmatch(r"(beq|bne) a5, a4, (0x[0-9a-f]+)",b.get("opcode",""))
        if not immediate or not branch or int(immediate[1])<0x80:continue
        value=int(immediate[1]);entry=int(branch[2],0)if branch[1]=="beq"else b["addr"]+b["size"]
        selectors.append({"mode":1,"id_u16":value,"id_hex":hex(value),"header_load":"0x14b28","immediate_site":hex(a["addr"]),"branch_site":hex(b["addr"]),"equality_case_entry":hex(entry),"edges":walk(entry)})
    mode0=0x1A33C+struct.unpack_from("<i",runtime.read_bytes(),0x1A33C-0x8000)[0]
    assert mode0==0x14B1C
    excluded=[];unclassified=[];included=[]
    for target in prior["uncovered_targets"]:
        va=target["target"]
        if va in(0x8518,0x8590,0x85A2):
            continue
        witnesses=[]
        for site in target["sites"]:
            for selector in selectors:
                if (site,va)in selector["edges"]:
                    witnesses.append({k:v for k,v in selector.items()if k!="edges"}|{"edge_site":hex(site)})
            if site==0x14B24 and va==0x109DC:
                witnesses.append({"mode":0,"selector":"mode table1A33C index0 ->14B1C","edge_site":hex(site)})
        row={"target":hex(va),"source_sites":[hex(x)for x in target["sites"]],"selector_witnesses":witnesses}
        if va in known:
            if witnesses:included.append(row)
            continue
        if not witnesses:unclassified.append(row)
        else:
            row["classification"]="mixed_RX_input_sibling_outside_declared_DND_contract_after_state_writer_reconciliation"
            row["reason"]="Not a local descendant of the declared DND control/request/report roots. Its listed mixed-RX input edge is retained. Required fixed-state writers and getter suppliers were separately queried; any matching supplier was promoted into captured scope instead of excluded. Other telemetry/feature decoding and arbitrary pointer aliases are not claimed complete."
            excluded.append(row)
    print(json.dumps({
        "schema":"R22-independent-legacy-RX-selector-witnesses-v1",
        "source_hashes":{str(p.relative_to(ROOT)).replace("\\","/"):sha(p)for p in [prior_path,*files]},
        "method":"Recognize native U16 ID equality leaves from adjacent LI/BEQ or LI/BNE in mode1 header tree; follow finite local CFG to call/tail sites. No register emulation or target execution.",
        "excluded_targets":excluded,"unclassified_targets":unclassified,
        "included_legacy_RX_target_witnesses":included,
        "special_parameter_profile":{"targets":["0x8518","0x8590","0x85a2"],"actual_call":"16942 length11/fill0; target-aligned8518 then8542computedtail8562; long/unaligned alternatives unreachable for that caller"},
        "limits":["A witness is a native selector/control-flow observation, not a live packet or a complete dynamic reachability claim.","An input sibling cannot be excluded merely by being in another range: pertinent fixed-state writers were promoted into the required closure.","This selector ledger does not claim absence of arbitrary aliases, external ROM writes or unrelated feature semantics."],
        "original_execution":False,"emulation":False,"hardware":False,"network":False,
    },indent=2))


if __name__=="__main__":main()
