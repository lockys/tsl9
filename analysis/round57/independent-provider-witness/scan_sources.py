"""Bounded linear source witnesses in current26 native units; no original reads."""
import hashlib
import argparse
import json
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
DEST=Path(r"C:\Users\locky\Documents\projects\re-tsl9")
MODEL=DEST/"experiments/tsl9-contract-model"
MANIFEST=DEST/"export-manifest.json"
EXPECTED="4c3e7a2e04fe9a9e25f02423b840b9a81787b391ffa8fc104f3aa5e68b1baf08"
TEMPS={"ra","t0","t1","t2","t3","t4","t5","t6",*[f"a{i}" for i in range(8)]}


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def number(x):
    try:return int(x,0)
    except ValueError:return None


def main():
    ap=argparse.ArgumentParser();ap.add_argument("--section",choices=("summary","rom","gp","callbacks"),default="summary");ap.add_argument("--page",type=int,default=0);opts=ap.parse_args();selection=opts.section
    assert sha(MANIFEST)==EXPECTED
    platform=MODEL/"verify-image-platform-native.ps1";script=platform.read_text(encoding="utf-8-sig")
    selected=re.search(r"foreach\(\$nativeUnit in @\((.*?)\)\)",script,re.S)
    units=re.findall(r"'([^']+)'",selected.group(1));assert len(units)==26
    paths=[MODEL/"src"/(n+".c") for n in units]
    guards={str(p):sha(p) for p in [MANIFEST,platform,Path(__file__),*paths]}
    loads=[];transfers=[];gprefs=[];stores=[];unknown_stores=[];source_gp_writes=[];blocks=0
    for path in paths:
        text=path.read_text(encoding="utf-8-sig")
        aliases={m.group(1):m.group(2) for m in re.finditer(r'\bvoid\s+(\w+)\s*\([^;{}]*?\)\s*__asm__\("([^"\n]+)"\)',text)}
        for block in re.finditer(r"__asm__\s+volatile\s*\((.*?)\);",text,re.S):
            blocks+=1
            prefix=text[:block.start()]
            definitions=list(re.finditer(r"\bvoid\s+([A-Za-z_]\w*)\s*\([^;{}]*?\)\s*\{",prefix))
            c_function=definitions[-1].group(1) if definitions else "unknown-source-function"
            function=aliases.get(c_function,c_function)
            env={"zero":{"kind":"constant","value":0,"line":0,"calls":0,"branches":0},
                 "gp":{"kind":"gp-relative","value":0,"line":0,"calls":0,"branches":0}}
            callno=branchno=0
            for literal in re.finditer(r'"(?:\\.|[^"\\])*"',block.group(1)):
                try:decoded=json.loads(literal.group(0))
                except json.JSONDecodeError:continue
                line=text.count("\n",0,block.start(1)+literal.start())+1
                for instruction in decoded.splitlines():
                    ins=instruction.split("#",1)[0].strip()
                    if not ins:continue
                    label=re.match(r"^[.\w]+:\s*",ins)
                    if label:branchno+=1;ins=ins[label.end():].strip()
                    if not ins:continue
                    meta={"file":str(path.relative_to(DEST)),"line":line,"function":function,"instruction":ins}
                    words=ins.replace(","," ").split();op=words[0];args=words[1:]
                    if "gp" in args or "(gp)" in ins:gprefs.append(meta)
                    if args and args[0]=="gp" and op not in ("sw","sh","sb","beq","bne","bltu","bgeu","blt","bge"):
                        source_gp_writes.append(meta)
                    if op.startswith("."):
                        if op==".insn" and ",1," in ins.replace(" ",""):
                            callno+=1
                            for r in TEMPS:env.pop(r,None)
                        continue
                    if op in ("li","lui") and len(args)==2:
                        value=number(args[1]);env.pop(args[0],None)
                        if value is not None:env[args[0]]={"kind":"constant","value":(value<<(12 if op=="lui" else 0))&0xffffffff,"line":line,"calls":callno,"branches":branchno}
                        continue
                    if op=="mv" and len(args)==2:
                        if args[1] in env:env[args[0]]=dict(env[args[1]])
                        else:env.pop(args[0],None)
                        continue
                    if op=="addi" and len(args)==3:
                        base=env.get(args[1]);value=number(args[2]);env.pop(args[0],None)
                        if base and value is not None and base["kind"] in ("constant","gp-relative"):
                            env[args[0]]={**base,"value":(base["value"]+value)&0xffffffff}
                        continue
                    if op in ("lw","lh","lhu","lb","lbu","sw","sh","sb") and len(args)==2:
                        match=re.fullmatch(r"(-?(?:0x[0-9a-fA-F]+|\d+))\((\w+)\)",args[1])
                        base=env.get(match.group(2)) if match else None
                        address=None
                        if base and base["kind"] in ("constant","gp-relative"):
                            address={**base,"value":(base["value"]+int(match.group(1),0))&0xffffffff}
                        writing=op in ("sw","sh","sb")
                        row={**meta,"width":4 if op in ("lw","sw") else 2 if op in ("lh","lhu","sh") else 1,
                             "address_kind":address["kind"] if address else "unresolved-base",
                             "address_or_GP_offset":hex(address["value"]) if address else None,
                             "base_definition_line":address["line"] if address else None,
                             "opaque_calls_since_base_definition":callno-address["calls"] if address else None,
                             "branch_barriers_since_base_definition":branchno-address["branches"] if address else None,
                             "proof_level":"source-linear-candidate"}
                        if writing:
                            row["value_origin"]=env.get(args[0],{"kind":"unknown-raw-register"})
                            (stores if address else unknown_stores).append(row)
                        else:
                            env.pop(args[0],None)
                            if address and (address["kind"]=="gp-relative" or 0x40000<=address["value"]<0x50000 or 0x20000000<=address["value"]<0x2000000c):
                                kind="ROM-slot" if address["kind"]=="constant" and address["value"]<0x50000 else "gp-slot" if address["kind"]=="gp-relative" else "low-RAM-slot"
                                index=len(loads);loads.append({**row,"provider_kind":kind,"destination_register":args[0],"slot_contents":"unread-unknown"})
                                env[args[0]]={"kind":"loaded-provider-or-data","index":index,"line":line,"calls":callno,"branches":branchno}
                        continue
                    if op in ("jalr","jr"):
                        reg=args[0] if len(args)==1 else re.search(r"\((\w+)\)",args[-1]).group(1) if "(" in args[-1] else args[-1]
                        value=env.get(reg)
                        relation=value and value["kind"]=="loaded-provider-or-data"
                        transfers.append({**meta,"target_register":reg,"tail":op=="jr" or args[0] in ("zero","x0"),
                                          "provider_load_index":value["index"] if relation else None,
                                          "unbroken_local_load_to_transfer":bool(relation and value["calls"]==callno and value["branches"]==branchno),
                                          "calls_between_load_and_transfer":callno-value["calls"] if relation else None,
                                          "raw_a0_a7_source_values":{r:env.get(r,{"kind":"unknown-raw-register"}) for r in (f"a{i}" for i in range(8))},
                                          "physical_callability":"unproved","callee_raw_return_and_reg_retention":"unproved"})
                        callno+=1
                        for r in TEMPS:env.pop(r,None)
                        continue
                    if op in ("jal","call") or (op=="j" and args and not args[0].startswith((".L","1","2","3","4","5"))):
                        callno+=1
                        for r in TEMPS:env.pop(r,None)
                        continue
                    if op.startswith("b") or op in ("j","ret","mret"):branchno+=1
                    if args and args[0] in {"gp","sp","ra","tp",*TEMPS,*[f"s{i}" for i in range(12)]} and op not in ("ret","mret") and not op.startswith("b") and op not in ("csrw","csrs","csrc"):
                        env.pop(args[0],None)
    romslots=sorted({r["address_or_GP_offset"] for r in loads if r["provider_kind"]=="ROM-slot"},key=lambda s:int(s,16))
    critical_stores=[s for s in stores if (s["address_kind"]=="gp-relative" and int(s["address_or_GP_offset"],16)==384) or (s["address_kind"]=="constant" and 0x20000000<=int(s["address_or_GP_offset"],16)<0x2000000c)]
    for t in transfers:
        if t["provider_load_index"] is not None:
            r=loads[t["provider_load_index"]]
            t["provider_location"]={"kind":r["provider_kind"],"address_kind":r["address_kind"],"address_or_GP_offset":r["address_or_GP_offset"]}
    assert all(sha(Path(p))==v for p,v in guards.items())
    compact=lambda r:{k:v for k,v in r.items() if k in ("file","line","function","instruction","width","address_kind","address_or_GP_offset","base_definition_line","opaque_calls_since_base_definition","branch_barriers_since_base_definition","provider_kind","destination_register","target_register","tail","provider_load_index","unbroken_local_load_to_transfer","calls_between_load_and_transfer","provider_location")}
    content={"summary":{"source_GP_destination_mentions":source_gp_writes},
             "rom":{"loads":[{"index":i,**compact(r)} for i,r in enumerate(loads) if r["provider_kind"]=="ROM-slot"],
                    "transfers":[compact(t) for t in transfers if t.get("provider_location",{}).get("kind")=="ROM-slot"]},
             "gp":{"memory_loads":[{"index":i,**compact(r)} for i,r in enumerate(loads) if r["provider_kind"]=="gp-slot"],
                   "resolved_GP_stores":[compact(r) for r in stores if r["address_kind"]=="gp-relative"],
                   "source_GP_references":gprefs},
             "callbacks":{"loads":[{"index":i,**compact(r)} for i,r in enumerate(loads) if r["provider_kind"]=="low-RAM-slot" or (r["provider_kind"]=="gp-slot" and r["address_or_GP_offset"]=="0x180")],
                          "transfers":[t for t in transfers if t.get("provider_location",{}).get("kind")=="low-RAM-slot" or (t.get("provider_location",{}).get("kind")=="gp-slot" and t["provider_location"]["address_or_GP_offset"]=="0x180")]}}
    if selection=="rom":
        full=content["rom"]["loads"];page=full[opts.page*40:(opts.page+1)*40];ids={r["index"] for r in page}
        content["rom"]={"page":opts.page,"page_size":40,"total_loads":len(full),"loads":page,
                        "transfers":[r for r in content["rom"]["transfers"] if r["provider_load_index"] in ids]}
    print(json.dumps({"schema":"r57-independent-native-source-provider-candidates-v1","pass":True,"section":selection,"guards":guards,
                      "source_units":26,"asm_blocks":blocks,"numeric_ROM_slots":romslots,
                      "counts":{"provider_loads":len(loads),"indirect_transfers":len(transfers),"GP_refs":len(gprefs),"resolved_stores":len(stores),"unresolved_stores":len(unknown_stores)},
                      "full_intermediate_rows_sha256":hashlib.sha256(json.dumps([loads,transfers,gprefs,stores,unknown_stores],separators=(",",":")).encode()).hexdigest(),
                      "critical_callback_writer_candidates":critical_stores,**content[selection],
                      "writer_negative_scope":"Only these26 native source units and this restricted linear register-expression parser; unresolved stores/ROM/unported code may alias provider locations.",
                      "parser_is_CFG_or_ABI_proof":False,"local_chains_not_provider_callability_proof":True,
                      "initialized_data_ROM_pointer_values_read":False,"original_body_or_data_read":False,
                      "target_compiled":False,"target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))


if __name__=="__main__":main()
