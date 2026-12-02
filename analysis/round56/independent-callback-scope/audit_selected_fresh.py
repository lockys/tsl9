"""Fresh r2/raw checks only for four selected complete R56 functions."""
import hashlib
import json
import subprocess
from pathlib import Path
from capture_canonical import HERE,ROOT,CANON,sha

BIN=ROOT/"apk-analysis/tsl9-server-current/TSL9-runtime-api-payload.bin"
R2=Path(r"C:\Users\locky\Tools\radare2\bin\r2.exe")
SCOPES=((0x13156,0x13160),(0x13960,0x139ba),(0x13cac,0x13cc8),(0x13cc8,0x13d4a))


def sx(v,b):return v-(1<<b) if v&(1<<(b-1)) else v


def cj(w):
    return sx(((w>>12&1)<<11)|((w>>11&1)<<4)|((w>>9&3)<<8)|((w>>8&1)<<10)|
              ((w>>7&1)<<6)|((w>>6&1)<<7)|((w>>3&7)<<1)|((w>>2&1)<<5),12)


def main():
    guards=[BIN,CANON,R2,Path(__file__),HERE/"selected-canonical.json"]
    before={str(p):sha(p) for p in guards}
    assert before[str(BIN)]=="32639d7d6df2abac1b966a72de663dc1c215165edf4f4ee0b58acc78e0f60bcc"
    assert before[str(CANON)]=="82b198ca3c329b70c1129175a45b12b418b69dedacdbb823817cc4ca6ee9f2c8"
    canonical=json.loads((HERE/"selected-canonical.json").read_text())
    assert [(int(f["start"],16),int(f["end_exclusive"],16)) for f in canonical["functions"]]==list(SCOPES)
    results=[];commands=[];pairs=[];direct=[];indirect=[]
    for spec,(lo,hi) in zip(canonical["functions"],SCOPES):
        argv=[str(R2),"-N","-q","-a","riscv","-b","32","-m","0x8000","-c",f"pDj {hi-lo} @ {lo}",str(BIN)]
        r=subprocess.run(argv,capture_output=True,text=True,encoding="utf-8",timeout=30,check=True)
        ops=json.loads(r.stdout)
        assert len(ops)==spec["instructions"] and ops[0]["addr"]==lo and ops[-1]["addr"]+ops[-1]["size"]==hi
        assert all(a["addr"]+a["size"]==b["addr"] for a,b in zip(ops,ops[1:]))
        with BIN.open("rb") as f:f.seek(lo-0x8000);raw=f.read(hi-lo)
        assert raw==b"".join(bytes.fromhex(o["bytes"]) for o in ops)
        assert all(all(o[k]==c[k] for k in ("addr","size","bytes","opcode","type")) for o,c in zip(ops,spec["body"]))
        for i,o in enumerate(ops):
            addr=o["addr"];w=int.from_bytes(bytes.fromhex(o["bytes"]),"little")
            if o["size"]==4 and w&127==0x17:
                low=ops[i+1];lw=int.from_bytes(bytes.fromhex(low["bytes"]),"little")
                assert low["size"]==4 and lw>>15&31==w>>7&31
                immediate=sx(lw>>20,12) if lw&127 in (3,19) else sx(((lw>>25)<<5)|(lw>>7&31),12)
                target=(addr+sx(w&0xfffff000,32)+immediate)&0xffffffff
                pairs.append({"function":hex(lo),"hi_site":hex(addr),"lo_site":hex(low["addr"]),
                              "target":hex(target),"lo_type":25 if lw&127==35 else 24,
                              "low_opcode":low["opcode"],"target_contents_read":False})
            if o["size"]==4 and w&127==0x6f:
                delta=sx(((w>>31)<<20)|((w>>21&1023)<<1)|((w>>20&1)<<11)|((w>>12&255)<<12),21)
                target=(addr+delta)&0xffffffff
                assert target==o["jump"]
                direct.append({"function":hex(lo),"site":hex(addr),"target":hex(target),
                               "bytes":4,"rd":w>>7&31,"tail":w>>7&31==0,
                               "target_body_in_selected_cohort":any(a<=target<b for a,b in SCOPES)})
            elif o["size"]==2 and w&0xe003 in (0x2001,0xa001):
                target=(addr+cj(w))&0xffffffff
                assert lo<=target<hi
            if o["type"] in ("ucall","rjmp"):
                indirect.append({"function":hex(lo),"site":hex(addr),"opcode":o["opcode"],
                                 "tail":o["type"]=="rjmp"})
        results.append({**spec,"raw_fresh_canonical_match":True,"raw_code_sha256":hashlib.sha256(raw).hexdigest()})
        commands.append({"argv":argv,"exit":r.returncode,
                         "stdout_sha256":hashlib.sha256(r.stdout.encode()).hexdigest(),
                         "stderr_sha256":hashlib.sha256(r.stderr.encode()).hexdigest()})
    assert len(pairs)==2 and all(p["target"]=="0x2000c790" for p in pairs)
    assert len(direct)==4 and [x["rd"] for x in direct]==[1,0,0,1]
    assert len(indirect)==4 and len(results)==4
    assert before=={str(p):sha(p) for p in guards}
    print(json.dumps({"schema":"r56-independent-selected-fresh-code-v1","pass":True,
                      "guards":before,"guards_unchanged":True,"functions":results,
                      "instructions":105,"code_bytes":258,"commands":commands,
                      "PC_pairs":pairs,"direct_edges":direct,"indirect_edges":indirect,
                      "unselected_six_bodies_not_fresh_read":True,"data_contents_read":False,
                      "target_compiled":False,"target_executed":False,"emulation":False,
                      "network":False,"hardware":False},separators=(",",":")))


if __name__=="__main__":main()
