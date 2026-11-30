import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
G_828C = 0x2000BFB4   # auipc(0x828c) - 728
G_829E = 0x2000BFB5   # auipc(0x829e) - 745
PTR = 0x20008000
STOPS = {DONE}


def call(entry, a0, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops={DONE}, limit=40)
    assert pc == DONE, hex(pc)
    return r["a0"] & M, mem


random.seed(0x8440 & 0xffff)
n = 0
for _ in range(20000):
    gp364 = random.randrange(256); gp167 = random.randrange(256)
    r, _ = call(0x8440, 0, {GP + 364: gp364})
    assert r == gp364
    r, _ = call(0x81aa, 0, {GP + 167: gp167})
    assert r == gp167

    # 0x820C(idx): if idx<=2: gp[193+idx]=0
    idx = random.choice([0, 1, 2, random.randrange(3, 256)])
    mem = {GP + 193 + (idx if idx <= 2 else 0): 0x5A}
    _, mem = call(0x820c, idx, mem)
    if idx <= 2:
        assert mem.get(GP + 193 + idx, 0xff) == 0, (idx, mem.get(GP + 193 + idx))

    # 0x821E(idx): if gp84[4]&8: 0; elif idx>2: 0; else: gp[193+idx]<3
    s4 = random.randrange(256); idx2 = random.choice([0, 1, 2, 5]); slotv = random.randrange(256)
    mem = {}
    for i in range(4):
        mem[(GP84 + i) & M] = (PTR >> (8 * i)) & 0xff
    mem[PTR + 4] = s4
    mem[GP + 193 + (idx2 if idx2 <= 2 else 0)] = slotv
    r, _ = call(0x821e, idx2, mem)
    if s4 & 8:
        exp = 0
    elif idx2 > 2:
        exp = 0
    else:
        exp = 1 if (slotv < 3) else 0
    assert r == exp, ("821e", s4, idx2, slotv, r, exp)

    # 0x828C(): [0x2000BFB4] >= 4
    v = random.randrange(256)
    r, _ = call(0x828c, 0, {G_828C: v})
    assert r == (1 if v >= 4 else 0), (v, r)

    # 0x829E(): [0x2000BFB5]
    v2 = random.randrange(256)
    r, _ = call(0x829e, 0, {G_829E: v2})
    assert r == v2, (v2, r)
    n += 1

res = {"cases": n,
       "0x8440": "return gp[364]",
       "0x81AA": "return gp[167]",
       "0x820C": "if idx<=2: gp[193+idx]=0",
       "0x821E": "if (*(gp+84))[4]&8 or idx>2: 0; else gp[193+idx]<3",
       "0x828C": "[0x2000BFB4] >= 4",
       "0x829E": "[0x2000BFB5]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
