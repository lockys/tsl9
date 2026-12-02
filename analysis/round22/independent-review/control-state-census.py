"""Static fixed-address read-to-writer query; stdout only, no target execution."""
import hashlib
import json
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
ROUND=Path(__file__).resolve().parent.parent
RANGES=[
    ("entry-getters",0x81AA,0x829E),("enable-getter",0x843A,0x8440),
    ("priority-observation-and-producer",0x9E8E,0xA2A0),
    ("observer-mode-gate",0xB4EE,0xB504),("mutator-mode-gate",0xB532,0xB546),
    ("observer",0xB5BA,0xBB72),("mutator",0xBC1A,0xC1F6),
    ("shared-admission",0xC684,0xC6CE),("shared-CBAE-getter",0xCBAE,0xCBB8),
    ("gear-getter",0xCEB0,0xCEBA),("speed-getters",0x10280,0x1028C),
    ("predicate-and-other-mode-producers-consumers",0x103EC,0x109DC),
    ("core-task-init",0x16F4A,0x171C2),("RF-and-record-state",0x171C2,0x17A22),
    ("event-dispatch",0xE0AA,0xEA36),("BB-admission",0x15378,0x15400),
    ("A3-selected-config-update",0x140A2,0x1418A),
]
WIDTH={"lbu":1,"lb":1,"lh":2,"lhu":2,"lw":4,"sb":1,"sh":2,"sw":4}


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
    known={o["addr"]for o in ops if any(lo<=o["addr"]<hi for lo,hi in intervals)}
    files=[ROUND/"events/native-evidence.json",ROUND/"config-report/evidence.json",ROUND/"consumer-deps/evidence.json"]
    files+=sorted((ROUND/"action-closure").glob("evidence-*.json"))
    for folder in sorted(ROUND.glob("closure-pass*")):
        files+=sorted(folder.glob("evidence-*.json"))
    for path in files:
        for scope in load(path).get("scopes",[]):
            known.update(o["addr"]for o in scope.get("records",scope.get("instructions",[])))
    registers={"gp":0x20004000}
    reads=[];writes=[]
    for row in ops:
        opcode=row.get("opcode","");parts=opcode.replace(",","").split();previous=dict(registers)
        match=re.fullmatch(r"(lbu|lb|lh|lhu|lw|sb|sh|sw) (\w+), (-?\d+)\((\w+)\)",opcode)
        if match and match[4]in registers:
            address=(registers[match[4]]+int(match[3]))&0xffffffff
            width=WIDTH[match[1]]
            if 0x20004000<=address<0x2000C950:
                item={"site":row["addr"],"address":address,"width":width,"opcode":opcode}
                if match[1]in("sb","sh","sw"):
                    writes.append(item)
                elif any(lo<=row["addr"]<hi for _,lo,hi in RANGES):
                    reads.append(item)
        if parts:
            name=parts[0]
            # Loads redefine their destination after the address has been read.
            # Never propagate a known pointer-slot address as its loaded value.
            if len(parts)>=2 and name not in("sb","sh","sw","beq","bne","bnez","beqz","bltu","bleu","bge","blt","bgez","bltz","j","jr","ret"):
                registers.pop(parts[1],None)
            try:
                if name=="auipc":
                    high=int(parts[2],0)
                    if high&(1<<19):high-=1<<20
                    registers[parts[1]]=(row["addr"]+(high<<12))&0xffffffff
                elif name=="lui":registers[parts[1]]=(int(parts[2],0)<<12)&0xffffffff
                elif name=="li":registers[parts[1]]=int(parts[2],0)&0xffffffff
                elif name=="mv"and parts[2]in previous:registers[parts[1]]=previous[parts[2]]
                elif name=="addi"and parts[2]in previous:registers[parts[1]]=(previous[parts[2]]+int(parts[3],0))&0xffffffff
                elif name=="add"and all(v in previous for v in parts[2:]):registers[parts[1]]=(previous[parts[2]]+previous[parts[3]])&0xffffffff
            except(ValueError,IndexError):
                pass
        if row.get("type")in("call","jmp","cjmp","ret","invalid","ill")or opcode.startswith(("jalr ","jr ")):
            registers={"gp":0x20004000}
    required={x["address"]+i for x in reads for i in range(x["width"])}
    matched=[]
    for write in writes:
        if required.intersection(range(write["address"],write["address"]+write["width"])):
            matched.append(dict(write,accepted_body_or_CFG_instruction_available=write["site"]in known,read_sites=[hex(x["site"])for x in reads if write["address"]<x["address"]+x["width"]and x["address"]<write["address"]+write["width"]]))
    def display(row):
        return {k:(hex(v)if k in("site","address")else v)for k,v in row.items()}
    print(json.dumps({
        "schema":"R22-independent-fixed-control-state-read-writer-map-v1",
        "source_hashes":{str(p.relative_to(ROOT)).replace("\\","/"):sha(p)for p in [prior_path,*files]},
        "selected_reader_ranges":[{"name":n,"lo":hex(lo),"hi_exclusive":hex(hi)}for n,lo,hi in RANGES],
        "fixed_read_instruction_count":len(reads),"fixed_read_byte_count":len(required),
        "fixed_reads":[display(x)for x in reads],
        "matching_writer_count":len(matched),"matching_writers":[display(x)for x in matched],
        "uncovered_fixed_writers":[display(x)for x in matched if not x["accepted_body_or_CFG_instruction_available"]],
        "separate_alias_contracts":["cfg object via live gp84 pointer: A3/default/boot/152DA writes", "mutable tables via gp96/100/104: AB/B9/default/boot writers", "CAN cache via829E copy12:14FA0 mux/update source and typed slot arguments", "RF queue records and scheduler objects: exact local copy/post/callback arguments; ROM implementation unknown", "823E passed gp310 state-record alias from1013A; dynamic object writes are not silently counted as directgp operands"],
        "limits":["This is straight-block constant-address recognition, not arbitrary alias analysis.","Resets at branches/calls; memory-load destinations become unknown. Unresolved record/heap/config pointers retain separate source-bound contracts.","ROM/DMA/external writers and current live RAM contents remain unknown; no runtime invariant is asserted merely from a zero initializer.","All printed addresses/opcodes are selected fixed-state accesses; known credential immediate instructions are never printed."],
        "original_execution":False,"emulation":False,"hardware":False,"network":False,
    },indent=2))


if __name__=="__main__":
    main()
