"""Finite host-only destination/unknown-encoding cases; no target execution."""
import copy
import json
from pathlib import Path
from audit_gp_elf import HERE,BASE,audit,decode16,decode32,parse,sha


def main():
    p=BASE/"fifty-sixth-round/platform-c.json";j=json.loads(p.read_text());obj=Path(j["object"])
    assert sha(obj)==j["object_sha256"];e=parse(obj)
    inputs=[Path(__file__),HERE/"audit_gp_elf.py",p,obj];before={str(x):sha(x) for x in inputs}
    cases=[]
    rd,name,known=decode16(0x81aa)
    assert (rd,known)==(3,True);cases.append({"case":"C.MV gp,a0 destination detected","encoding":"aa81","pass":True})
    rd,name,known=decode16(0x4182)
    assert (rd,known)==(3,True);cases.append({"case":"C.LWSP gp destination detected","encoding":"8241","pass":True})
    rd,name,known=decode16(0x9182)
    assert (rd,known)==(1,True);cases.append({"case":"C.JALR via gp writes ra, not gp","encoding":"8291","pass":True})
    rd,name,known=decode32(0x000501e7)
    assert (rd,known)==(3,True);cases.append({"case":"32-bit JALR rd=gp destination detected","encoding":"e7010500","pass":True})
    q=e["symbols"]["tsl9_ble_bb_irq"];s=e["sections"][q["section"]]
    altered=copy.deepcopy(e);raw=bytearray(altered["data"])
    # Replace only the original two-byte BB load with a known GP-writing C.MV.
    raw[s[4]+q["value"]+4:s[4]+q["value"]+6]=bytes.fromhex("aa81");altered["data"]=bytes(raw)
    got=audit(altered)
    names={owner["symbol"] for w in got["gp_destination_instructions"] for owner in w["owners"]}
    assert "tsl9_ble_bb_irq" in names and names!={"tsl9_reset_entry"}
    cases.append({"case":"New GP write in BB invalidates reset-only bounded claim","pass":True})
    altered=copy.deepcopy(e);raw=bytearray(altered["data"])
    raw[s[4]+q["value"]:s[4]+q["value"]+4]=bytes.fromhex("ffffffff");altered["data"]=bytes(raw)
    got=audit(altered);assert got["unknown_decodings"]
    cases.append({"case":"Unsupported long encoding remains unknown and blocks complete coverage claim","pass":True})
    assert before=={str(x):sha(x) for x in inputs}
    print(json.dumps({"schema":"r57-finite-ELF-decoder-countercases-v1","pass":True,"guards":before,"cases":cases,"count":6,
                      "original_ELF_unchanged":True,"mutants_in_host_memory_only":True,"target_compiled":False,
                      "target_executed":False,"emulation":False,"network":False,"hardware":False},indent=2))


if __name__=="__main__":main()
