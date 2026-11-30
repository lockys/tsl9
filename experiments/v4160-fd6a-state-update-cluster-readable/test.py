import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP288 = GP + 288; GP289 = GP + 289; GP290 = GP + 290; GP291 = GP + 291
C257 = 0x2000C257


def call(entry, a0, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops={DONE}, limit=200)
    assert pc == DONE
    return r["a0"] & M


random.seed(0xfd6a)
n = 0
# --- 0xFD6A ---
for _ in range(20000):
    a0 = random.choice([0, 1, 2, 3, random.randrange(256)])
    g290 = random.choice([0, 1, 2, random.randrange(256)])
    c257 = random.randrange(256)
    mem = {GP290 & M: g290 & 0xff, C257 & M: c257}
    call(0xfd6a, a0, mem)
    if a0 != 3:
        exp = a0 & 0xff
    elif (g290 & 0xff) != 0:
        exp = 2 if (g290 & 0xff) == 1 else 1
    else:
        exp = 2 if (c257 & 3) == 1 else 1
    assert mem.get(GP290 & M) == exp, (a0, g290, c257, mem.get(GP290 & M), exp)
    n += 1

# --- 0xFDA0 ---
for _ in range(5000):
    v = random.randrange(256)
    assert call(0xfda0, 0, {GP289 & M: v}) == v
    n += 1

# --- 0xFDF6 ---
for _ in range(10000):
    a0 = random.choice([0, 1, random.randrange(256)])
    g291 = random.randrange(256)
    mem = {GP291 & M: g291}
    call(0xfdf6, a0, mem)
    assert mem.get(GP288 & M) == (2 if a0 == 0 else 1)
    assert mem.get(GP291 & M) == (0 if a0 == 0 else g291)
    n += 1

res = {"cases": n,
       "0xFD6A": "if a0!=3 gp[290]=a0; elif gp[290] gp[290]=(gp[290]==1?2:1); else gp[290]=([0x2000C257]&3==1?2:1)",
       "0xFDA0": "(uint8)gp[289]",
       "0xFDF6": "gp[288]=(a0==0?2:1); if a0==0 gp[291]=0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
