"""R56 canonical-only bounded code capture; never decodes adjacent records."""
import hashlib
import json
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
CANON=ROOT/"apk-analysis/tsl9-reconstruction-analysis/runtime-linear-disassembly.json"
RANGES=((0x13156,0x133fa),(0x13cc8,0x13e6a))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def bounded():
    output={};depth=0;buf=[];quoted=False;escaped=False
    with CANON.open(encoding="utf-8-sig") as f:
        for chunk in iter(lambda:f.read(4096),""):
            for ch in chunk:
                if not depth:
                    if ch=="{":depth=1;buf=[ch];quoted=False;escaped=False
                    continue
                buf.append(ch)
                if quoted:
                    if escaped:escaped=False
                    elif ch=="\\":escaped=True
                    elif ch=='"':quoted=False
                elif ch=='"':quoted=True
                elif ch=="{":depth+=1
                elif ch=="}":
                    depth-=1
                    if not depth:
                        raw="".join(buf);m=re.search(r'"addr"\s*:\s*(\d+)',raw);assert m
                        addr=int(m.group(1))
                        if addr>=RANGES[-1][1]:return output
                        if any(lo<=addr<hi for lo,hi in RANGES):
                            value=json.loads(raw)
                            assert any(lo<=addr<addr+value["size"]<=hi for lo,hi in RANGES)
                            output[addr]={k:value[k] for k in ("addr","size","bytes","opcode","type")}
    return output


def main():
    before={str(p):sha(p) for p in (CANON,Path(__file__))}
    assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    allops=bounded();scopes=[]
    for lo,hi in RANGES:
        ops=[allops[a] for a in sorted(allops) if lo<=a<hi]
        assert ops[0]["addr"]==lo and ops[-1]["addr"]+ops[-1]["size"]==hi
        assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(ops,ops[1:]))
        encoded=b"".join(bytes.fromhex(o["bytes"]) for o in ops)
        assert len(encoded)==hi-lo
        scopes.append({"start":hex(lo),"end_exclusive":hex(hi),"bytes":hi-lo,
                       "instructions":len(ops),"canonical_encoded_code_sha256":hashlib.sha256(encoded).hexdigest(),
                       "body":ops})
    assert before=={str(p):sha(p) for p in (CANON,Path(__file__))}
    print(json.dumps({"schema":"r56-independent-bounded-canonical-capture-v1","pass":True,
                      "guards":before,"ranges":scopes,"boundaries_not_yet_single_function_claim":True,
                      "data_contents_read":False,"protected_body_decoded":False,
                      "BIN_read":False,"fresh_r2":False,"target_compiled":False,
                      "target_executed":False,"emulation":False,"network":False,"hardware":False},separators=(",",":")))


if __name__=="__main__":main()
