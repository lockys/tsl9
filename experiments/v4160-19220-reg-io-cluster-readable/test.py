import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
PRE = 0x1919c; TAIL = 0x191ae
R2804 = 0x40002804; R2818 = 0x40002818; R281C = 0x4000281C


def rh(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(2)) & 0xFFFF


# ---- 0x19220: pair write (hi unmasked) ----
def drive_19220(val):
    mem = {}
    ev = []
    pc, regs = 0x19220, {"sp": SP, "gp": GP, "ra": DONE, "a0": val}
    STOPS = {PRE, TAIL, DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == TAIL:
            ev.append(("tail",)); return ev, rh(mem, R2818), rh(mem, R281C)
        if pc == DONE:
            ev.append(("done",)); return ev, rh(mem, R2818), rh(mem, R281C)
        if pc == PRE:
            ev.append(("pre",)); regs = dict(r, a0=0); pc = r["ra"]


# ---- 0x19272: spin-wait until bit5 (0x20) of 0x40002804 ----
def drive_19272(status):
    mem = {R2804 + 0: status & 0xff, R2804 + 1: (status >> 8) & 0xff}
    pc, r, _ = run(0x19272, {"sp": SP, "gp": GP, "ra": DONE}, mem, stops={DONE}, limit=50)
    return pc == DONE


# ---- 0x19282(mask): clear bits mask in 0x40002804 ; 0x19296 is an alias ----
def drive_clear(entry, status, mask):
    mem = {R2804 + 0: status & 0xff, R2804 + 1: (status >> 8) & 0xff}
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": mask}, mem, stops={DONE}, limit=50)
    return pc == DONE, rh(mem, R2804)


random.seed(0x19220 & 0xffff)
n = 0
for _ in range(20000):
    val = random.randrange(1 << 32)
    ev, hi, lo = drive_19220(val)
    assert ev == [("pre",), ("tail",)], ev
    assert hi == ((val >> 16) & 0xFFFF), (hex(val), hi)
    assert lo == (val & 0xFFFF), (hex(val), lo)

    # poll: set bit5, random other bits -> must return
    s = random.randrange(1 << 16) | 0x20
    assert drive_19272(s), hex(s)

    # clear via 0x19282 and alias 0x19296 must match: new = status & ~mask (16-bit)
    status = random.randrange(1 << 16)
    mask = random.randrange(1 << 16)
    ok1, new1 = drive_clear(0x19282, status, mask)
    ok2, new2 = drive_clear(0x19296, status, mask)
    exp = status & (~mask & 0xFFFF)
    assert ok1 and ok2 and new1 == exp and new2 == exp, (hex(status), hex(mask), new1, new2, exp)
    n += 1

res = {"cases": n,
       "0x19220": "pre 0x1919C; [0x40002818]=(val>>16)&0xFFFF; [0x4000281C]=val&0xFFFF; tail 0x191AE",
       "0x19272": "spin until [0x40002804] & 0x20",
       "0x19282": "[0x40002804] &= ~mask (0x19296 alias)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
