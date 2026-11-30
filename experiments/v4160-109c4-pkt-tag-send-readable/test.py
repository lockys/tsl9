import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1083C = 0x1083c; C12A08 = 0x12a08
PRED = 0x105D0   # auipc(0x109cc) - 1020
FLAG = 0x2000BFB8
PTR = 0x20006E00
STOPS = {C1083C, C12A08, DONE}


def drive_109c4(flag, r1083c, p3):
    mem = {FLAG: flag & 0xff, PTR + 3: p3 & 0xff}
    ev = []
    pc, regs = 0x109c4, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C1083C:
            ev.append(("1083c", r["a0"], r["a1"])); regs = dict(r, a0=r1083c); pc = r["ra"]
        elif pc == C12A08:
            ev.append(("12a08", r["a0"])); return ev, mem


def drive_10a00(flag, p6):
    mem = {FLAG: flag & 0xff, PTR + 6: p6 & 0xff}
    ev = []
    pc, regs = 0x10a00, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=100)
        if pc == DONE:
            return ev, mem
        if pc == C12A08:
            ev.append(("12a08", r["a0"])); return ev, mem


random.seed(0x109c4 & 0xffff)
n = 0
for _ in range(20000):
    flag = random.choice([0, random.randrange(1, 256)])
    r1083c = random.choice([0, random.randrange(1, 1 << 32)])
    p3 = random.randrange(256)
    ev, mem = drive_109c4(flag, r1083c, p3)
    exp = [("1083c", PRED, PTR)]
    if (r1083c & M) != 0 and (flag & 0xff) != 0:
        exp.append(("12a08", PTR))
        assert mem.get(PTR + 3) == 2, mem.get(PTR + 3)
    else:
        assert mem.get(PTR + 3) == (p3 & 0xff), (p3, mem.get(PTR + 3))
    assert ev == exp, (flag, r1083c, ev, exp)

    p6 = random.randrange(256)
    ev2, mem2 = drive_10a00(flag, p6)
    if (flag & 0xff) != 0:
        assert ev2 == [("12a08", PTR)] and mem2.get(PTR + 6) == 8, (flag, ev2, mem2.get(PTR + 6))
    else:
        assert ev2 == [] and mem2.get(PTR + 6) == (p6 & 0xff), (flag, ev2)
    n += 1

res = {"cases": n,
       "0x109C4": "r=0x1083C(0x105D0,pkt); if r&&[0x2000BFB8]: pkt[3]=2; send 0x12A08",
       "0x10A00": "if [0x2000BFB8]: pkt[6]=8; send 0x12A08; else return"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
