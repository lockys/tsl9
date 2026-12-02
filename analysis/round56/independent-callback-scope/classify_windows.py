"""Classify only the initially retained canonical windows; metadata only."""
import json
import re
from pathlib import Path
from capture_canonical import HERE,sha

BOUNDS=((0x13156,0x13160),(0x13160,0x133fa),(0x13cc8,0x13d4a),
        (0x13d4a,0x13d7a),(0x13d7a,0x13d92),(0x13d92,0x13d9c),
        (0x13d9c,0x13e20),(0x13e20,0x13e6a))


def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v


def main():
    p=HERE/"canonical-candidates.json";old=json.loads(p.read_text())
    allops={o["addr"]:o for r in old["ranges"] for o in r["body"]}
    output=[]
    for lo,hi in BOUNDS:
        ops=[allops[a] for a in sorted(allops) if lo<=a<hi]
        calls=[];indirect=[];pairs=[];gp=[];external_branches=[]
        for i,o in enumerate(ops):
            a=o["addr"];w=int.from_bytes(bytes.fromhex(o["bytes"]),"little")
            if o["opcode"].startswith("jal ra,"):
                calls.append({"site":hex(a),"target":o["opcode"].split(", ")[1],"tail":False})
            elif o["opcode"].startswith("j "):
                target=int(o["opcode"].split()[1],16)
                if not lo<=target<hi: calls.append({"site":hex(a),"target":hex(target),"tail":True})
            if o["type"] in ("ucall","rjmp"):
                indirect.append({"site":hex(a),"opcode":o["opcode"],"tail":o["type"]=="rjmp"})
            if o["size"]==4 and w&127==0x17:
                q=ops[i+1];v=int.from_bytes(bytes.fromhex(q["bytes"]),"little")
                imm=sx(v>>20,12) if v&127 in (3,19) else sx((v>>25<<5)|(v>>7&31),12)
                target=(a+sx(w&0xfffff000,32)+imm)&0xffffffff
                pairs.append({"site":hex(a),"low_site":hex(q["addr"]),"numeric_target":hex(target),
                              "low_opcode":q["opcode"],"target_contents_read":False})
            if "(gp)" in o["opcode"] or re.search(r"\bgp,",o["opcode"]):
                gp.append({"site":hex(a),"opcode":o["opcode"]})
        assert sum(o["size"] for o in ops)==hi-lo
        output.append({"start":hex(lo),"end_exclusive":hex(hi),"bytes":hi-lo,"instructions":len(ops),
                       "direct_edges":calls,"indirect_edges":indirect,"PC_numeric_references":pairs,
                       "GP_accesses":gp,"fresh_engine_run_for_this_broad_classification":False})
    print(json.dumps({"schema":"r56-independent-initial-window-classification-v1","pass":True,
                      "source_sha256":{str(p):sha(p),str(Path(__file__)):sha(Path(__file__))},
                      "complete_functions":output,"bytes":1094,"instructions":371,
                      "all_nonselected_bodies_canonical_only":True,"new_data_contents_read":False,
                      "compiled_or_executed":False,"network":False,"hardware":False},indent=2))


if __name__=="__main__":main()
