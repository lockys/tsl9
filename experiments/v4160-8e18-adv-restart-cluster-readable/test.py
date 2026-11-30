import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP144 = GP + 144; GP145 = GP + 145; GP146 = GP + 146
GP150 = GP + 150; GP154 = GP + 154
PROV = 0x40000
P380 = PROV + 380; P88 = PROV + 88
S380 = 0xC0380; S88 = 0xC0088
FREE = 0xFFFE


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


# --- 0x8E18 ---
def run_8e18(gp150, gp154):
    mem = {}
    wr(mem, P380, S380)
    wr(mem, GP150, gp150, 2); wr(mem, GP154, gp154, 2)
    regs = {"sp": SP, "gp": GP, "ra": DONE}
    stops = {S380, DONE}
    pc = 0x8e18
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=2000)
        guard += 1
        assert guard < 20
        if pc == DONE:
            return events
        if pc == S380:
            events.append(regs["a0"] & M)
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


random.seed(0x8e18)
n = 0
for _ in range(20000):
    gp150 = random.choice([FREE, random.randrange(0x10000)])
    gp154 = random.choice([FREE, random.randrange(0x10000)])
    got = run_8e18(gp150, gp154)
    exp = []
    if gp150 != FREE:
        exp.append(gp150)
    if gp154 != FREE:
        exp.append(gp154)
    assert got == exp, (hex(gp150), hex(gp154), got, exp)
    n += 1

# --- 0x8E6A ---
for _ in range(20000):
    v145 = random.randrange(1 << 32); v146 = random.randrange(1 << 32)
    cfg144 = random.randrange(256)
    mem = {}
    wr(mem, P88, S88)
    mem[GP144 & M] = cfg144
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": v145, "a1": v146}
    pc, regs, _ = run(0x8e6a, regs, mem, stops={S88, DONE}, limit=500)
    assert pc == S88, hex(pc)       # tail call
    assert regs["a0"] & M == cfg144, (cfg144, regs["a0"])
    assert regs["a1"] & M == 1 and regs["a2"] & M == 2
    assert mem.get(GP145 & M, 0) == (v145 & 0xff)
    assert mem.get(GP146 & M, 0) == (v146 & 0xff)
    n += 1

res = {"cases": n,
       "0x8E18": "if gp[150]!=0xFFFE provider+380(gp150); if gp[154]!=0xFFFE provider+380(gp154)",
       "0x8E6A": "gp[145]=v145; gp[146]=v146; tail provider+88(gp[144], 1, 2)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
