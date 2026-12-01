import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
ED00 = 0xed00; FWD = 0x12a08; SEL = 0x9454
GP198 = GP + 198; REC = 0x2000D000

random.seed(0xb1b6)
n = 0

# ---------------- 0xB1B6 ----------------
for _ in range(40000):
    v = random.randrange(256)
    r3 = random.randrange(256); r9 = random.randrange(256); cs = random.randrange(256)
    mem = {GP198 & M: v, (REC + 3) & M: r3, (REC + 9) & M: r9}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": REC}
    stops = {DONE, ED00, FWD}
    pc, r, _ = run(0xb1b6, regs, mem, stops=stops, limit=3000)
    if not (v & 0x80):
        assert pc == DONE and mem.get(GP198 & M) == v, (v, pc)
        n += 1
        continue
    # pending path -> hits ED00 first
    assert pc == ED00 and (r["a0"] & M) == REC and (r["a1"] & M) == 7, (pc, r["a0"], r["a1"])
    nv = v & 0x7f
    # rec[3] already written before checksum
    if nv <= 1:
        exp_r3 = (r3 & ~0x1C) | ((nv & 7) << 2)
    elif nv == 2:
        exp_r3 = (r3 & ~0x1C) | 0x18
    else:
        exp_r3 = r3
    assert mem.get((REC + 3) & M) == (exp_r3 & 0xff), (v, mem.get((REC + 3) & M), exp_r3)
    assert mem.get((REC + 9) & M) == ((r9 + 16) & 0xff)
    assert mem.get(GP198 & M) == nv
    r["a0"] = cs
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=3000)
    assert pc == FWD and (r["a0"] & M) == REC, (pc, r["a0"])
    assert mem.get((REC + 10) & M) == cs
    n += 1

# ---------------- 0xB220 ----------------
for _ in range(10000):
    v = random.randrange(256)
    mem = {GP198 & M: v}
    pc, r, _ = run(0xb220, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, SEL}, limit=400)
    assert pc == SEL and (r["a0"] & M) == 1, (pc, r["a0"])
    exp = ((((v & 0x7f) + 1) % 3) | 0x80)
    assert mem.get(GP198 & M) == exp, (v, mem.get(GP198 & M), exp)
    n += 1

res = {"cases": n,
       "0xB1B6": "v=[gp+198]; if !(v&0x80) ret; nv=v&0x7f; [gp+198]=nv; "
                 "nv<=1->rec[3]=(rec[3]&~0x1C)|((nv&7)<<2); nv==2->|0x18; rec[9]+=16; "
                 "rec[10]=checksum_ed00(rec,7); tail 0x12A08(rec)",
       "0xB220": "[gp+198]=(((([gp+198]&0x7f)+1)%3)|0x80); tail 0x9454(1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
