"""Direct GP-operand writer census for named DND/shared-state contracts.

This is a bounded static query, not arbitrary pointer alias analysis. State values
and physical effects are not observed. Emits stdout only and never writes files.
"""
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
ROUND=Path(__file__).resolve().parent.parent
GROUPS={
    "raw_speed_and_speed_gate":[80,81,82],
    "scheduler_admission_feedback":[174,175,176],
    "mode1_observation_priority_producer":[178,*range(180,189)],
    "channel_admission_observer":[193,194,195,200],
    "event_phase_latches":[262,269,270],
    "template_counter_class_and_pending_action":[328,354,356,357,358],
    "report_throttle":[340],
    "dnd_enable_and_task":[364,365],
    "rf_sequence_record_overrides_and_pattern":[366,367,368,369,370,371,372],
    "record_readiness_task":[376,377,378],
    "FE0C_observation_counter":[302],
    "speed_event_and_threshold_record":[*range(308,316)],
}
WHY={
    "gp176":"9ACE/9B14 and A3 cfg3bit4 feedback/GPIO paths read this flag.",
    "gp181":"9F26 decrements and gates9EE2 priority refresh;9F3E initializes25.",
    "gp354":"9E94/A128-adjacent shared phase logic depends on it;FE0C direct writer must be included.",
    "gp367/gp368":"1775E writes record override flags;177D0 reads/clears same flags before enqueueing related records.",
    "gp370":"174CC reads the pattern table before writing modulo7; reset initialization and actual local writers are required before claiming a0..6 invariant.",
}


def load(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    canonical=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
    assert sha(canonical)=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    ops=load(canonical)
    prior_path=ROUND.parent/"twenty-first-round/call-frontier.json"
    prior=load(prior_path)
    intervals=[(x["start"],x["end_exclusive"])for x in prior["intervals"]if x["coverage"]in("full_function","full_body_envelope","complete_instruction_interval")]
    known={x["addr"]for x in ops if any(lo<=x["addr"]<hi for lo,hi in intervals)}
    paths=[ROUND/"events/native-evidence.json",ROUND/"config-report/evidence.json",ROUND/"consumer-deps/evidence.json"]
    paths+=sorted((ROUND/"action-closure").glob("evidence-*.json"))
    for folder in sorted(ROUND.glob("closure-pass*")):
        paths+=sorted(folder.glob("evidence-*.json"))
    for path in paths:
        for scope in load(path).get("scopes",[]):
            known.update(x["addr"]for x in scope.get("records",scope.get("instructions",[])))
    required={v for values in GROUPS.values()for v in values}
    records=[]
    for row in ops:
        assert row["addr"]not in (0x13EFC,0x13F00)or not row.get("opcode","").startswith(("sb ","sh ","sw "))
        match=re.fullmatch(r"(sb|sh|sw) \w+, (-?\d+)\(gp\)",row.get("opcode",""))
        if not match:
            continue
        start=int(match[2]);width={"sb":1,"sh":2,"sw":4}[match[1]]
        affected=sorted(required.intersection(range(start,start+width)))
        if affected:
            records.append({"site":hex(row["addr"]),"opcode":row["opcode"],"gp_offset":start,"width":width,"required_bytes_touched":affected,"accepted_body_or_CFG_instruction_available":row["addr"]in known})
    locator_path=ROUND.parent/"twenty-first-round/state-audit/evidence.json"
    locator=load(locator_path)["bounded_static_stores"]["records"]
    regions=[(0x2000BF0C,0x2000BF0D),(0x2000BF34,0x2000BF38),(0x2000BFB4,0x2000BFC1),(0x2000BEC0,0x2000BED0),(0x2000C790,0x2000C791),(0x2000C7A0,0x2000C7A6)]
    absolute=[]
    for row in locator:
        if any(lo<row["address"]+row["size"]and row["address"]<hi for lo,hi in regions):
            absolute.append({"site":hex(row["site"]),"address":hex(row["address"]),"width":row["size"],"opcode":row["opcode"],"accepted_body_or_CFG_instruction_available":row["site"]in known})
    print(json.dumps({
        "schema":"R22-independent-required-direct-GP-writer-census-v1",
        "source_hashes":{str(p.relative_to(ROOT)).replace("\\","/"):sha(p)for p in [prior_path,locator_path,*paths]},
        "required_state_groups":GROUPS,
        "why_writer_bodies_matter":WHY,
        "record_count":len(records),
        "uncovered_direct_stores":[x for x in records if not x["accepted_body_or_CFG_instruction_available"]],
        "records":records,
        "bounded_constant_writer_count":len(absolute),
        "bounded_constant_regions":[[hex(lo),hex(hi)]for lo,hi in regions],
        "uncovered_bounded_constant_stores":[x for x in absolute if not x["accepted_body_or_CFG_instruction_available"]],
        "bounded_constant_records":absolute,
        "reset_path_bulk_initialization":"183FE..1844C copies136bytes to20004000..20004087, then zeros20004088..2000C94F. Conditional reset-path evidence; not a current RAM observation.",
        "other_writer_evidence":"R21 bounded absolute-store locator plus R22 A3/AB/B9 live-pointer copy, startup pointer words, defaults/boot load, and152DA cfg4bit3 store are separate from this direct-GP query.",
        "known_alias_writer_contracts":[{"owner":"1013A","callee":"823E","object":"gp310..315","role":"speed-related event threshold record passed viaa3; actual callee stores use the pointer, so this is not reported as direct gp operand coverage"}],
        "limits":["Direct gp operand census is not arbitrary pointer alias closure.","Does not erase known bulk writes, ROM/DMA writers or external callbacks.","B0-only unrelated telemetry field producers are not silently made DND semantic requirements."],
        "original_execution":False,"emulation":False,"hardware":False,"network":False,
    },indent=2))


if __name__=="__main__":
    main()
