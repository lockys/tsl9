import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P76 = PROV + 76; P76FN = 0x50076
TABLE = 0x2000C1B8   # auipc(0x82b6) - 254
BUF = 0x20008400
PADDR = {P76: P76FN}
STOPS = {P76FN, DONE}


def drive(dir_, idx, buf):
    mem = dict(PADDR)
    ev = []
    pc, regs = 0x82a8, {"sp": SP, "gp": GP, "ra": DONE, "a0": dir_, "a1": idx, "a2": buf}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=100)
        if pc == DONE:
            return ev
        if pc == P76FN:
            ev.append(("p76", r["a0"], r["a1"], r["a2"])); return ev


random.seed(0x82a8 & 0xffff)
n = 0
for _ in range(20000):
    dir_ = random.choice([0, random.randrange(1, 1 << 32)])
    idx = random.randrange(0, 64)
    ev = drive(dir_, idx, BUF)
    slot = (TABLE + idx * 12) & M
    if dir_ != 0:
        exp = [("p76", BUF, slot, 12)]       # read: slot -> buf
    else:
        exp = [("p76", slot, BUF, 12)]       # write: buf -> slot
    assert ev == exp, (dir_, idx, ev, exp)
    n += 1

res = {"cases": n,
       "0x82A8": "slot = 0x2000C1B8 + idx*12; if dir!=0: provider+76(buf, slot, 12) [read]; else provider+76(slot, buf, 12) [write]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
