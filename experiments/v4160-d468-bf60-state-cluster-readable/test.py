import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SLOT72 = 0x40000 + 72; STUB = 0xBEE0; NOTIFY = 0x13c4e
HW60 = 0x2000BF60; HW62 = 0x2000BF62; B64 = 0x2000BF64; HW66 = 0x2000BF66
BUF = 0x2000BF5C; REC = 0x2000D000


def wr(mem, a, v, n):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rd(mem, a, n):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(n))


random.seed(0xd468)
n = 0

# ---- 0xD468 / 0xD472 (u16 getters) ----
for entry, addr in ((0xd468, HW60), (0xd472, HW62)):
    for _ in range(4000):
        v = random.randrange(1 << 16)
        mem = {}; wr(mem, addr, v, 2)
        pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
        assert pc == DONE and (r["a0"] & M) == v
        n += 1

# ---- 0xD47C change detector ----
for _ in range(25000):
    rec = {o: random.randrange(256) for o in (3, 4, 5, 6, 8, 9)}
    b64 = random.randrange(256); hw66 = random.randrange(1 << 16)
    mem = {B64 & M: b64}
    wr(mem, HW66, hw66, 2)
    for o, v in rec.items():
        mem[(REC + o) & M] = v
    # occasionally force a match
    code = (((rec[6] & 7) << 4) | (rec[5] >> 4)) if rec[8] == 255 else (rec[9] & 127)
    val = ((rec[4] & 3) << 8) | rec[3]
    if random.random() < 0.4:
        mem[B64 & M] = code; wr(mem, HW66, val, 2); b64 = code; hw66 = val
    pc, r, _ = run(0xd47c, {"sp": SP, "gp": GP, "ra": DONE, "a0": REC}, mem, stops={DONE, NOTIFY}, limit=600)
    if b64 == code and hw66 == val:
        assert pc == DONE, pc
        assert mem.get(B64 & M) == b64 and rd(mem, HW66, 2) == hw66
    else:
        assert pc == NOTIFY, pc
        assert mem.get(B64 & M) == code and rd(mem, HW66, 2) == val, (code, val, mem.get(B64 & M), rd(mem, HW66, 2))
    n += 1

# ---- 0xD4E0 (byte) / 0xD4EA (u16) getters ----
for _ in range(4000):
    v = random.randrange(256)
    pc, r, _ = run(0xd4e0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {B64 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1
for _ in range(4000):
    v = random.randrange(1 << 16)
    mem = {}; wr(mem, HW66, v, 2)
    pc, r, _ = run(0xd4ea, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1

# ---- 0xD4F4 provider read ----
for _ in range(3000):
    mem = {}; wr(mem, SLOT72, STUB, 4)
    pc, r, _ = run(0xd4f4, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, STUB}, limit=400)
    assert pc == STUB and (r["a0"] & M) == BUF and (r["a1"] & M) == 0 and (r["a2"] & M) == 12
    n += 1

res = {"cases": n,
       "0xD468": "return u16[0x2000BF60]", "0xD472": "return u16[0x2000BF62]",
       "0xD47C": "code=(rec[8]==255)?((rec[6]&7)<<4|rec[5]>>4):(rec[9]&127); "
                 "val=((rec[4]&3)<<8)|rec[3]; if [BF64]==code && [BF66]==val return; "
                 "[BF64]=code;[BF66]=val; tail 0x13C4E",
       "0xD4E0": "return u8[0x2000BF64]", "0xD4EA": "return u16[0x2000BF66]",
       "0xD4F4": "tail provider[+72](0x2000BF5C, 0, 12)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
