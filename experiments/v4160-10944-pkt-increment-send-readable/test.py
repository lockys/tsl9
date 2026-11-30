import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1083C = 0x1083c; C12A08 = 0x12a08
PRED = 0x105C4   # auipc(0x1094c) - 904
FLAG = 0x2000BFB8
PTR = 0x20006C00
STOPS = {C1083C, C12A08, DONE}


def drive(p, flag, r1083c):
    mem = {FLAG: flag & 0xff}
    for i in range(4, 9):
        mem[PTR + i] = p[i] & 0xff
    ev = []
    pc, regs = 0x10944, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C1083C:
            ev.append(("1083c", r["a0"], r["a1"])); regs = dict(r, a0=r1083c); pc = r["ra"]
        elif pc == C12A08:
            ev.append(("12a08", r["a0"])); return ev, mem


random.seed(0x10944 & 0xffff)
n = 0
for _ in range(20000):
    p = {i: random.randrange(256) for i in range(4, 9)}
    flag = random.choice([0, random.randrange(1, 256)])
    r1083c = random.choice([0, random.randrange(1, 1 << 32)])
    ev, mem = drive(p, flag, r1083c)

    exp = [("1083c", PRED, PTR)]
    if (r1083c & M) != 0 and (flag & 0xff) != 0:
        f1 = ((p[4] << 8 | p[5]) + 200) & 0xFFFF
        f2 = ((p[6] << 8 | p[7]) + 200) & 0xFFFF
        exp.append(("12a08", PTR))
        assert mem.get(PTR + 4) == (f1 >> 8) and mem.get(PTR + 5) == (f1 & 0xff), (p, f1, mem.get(PTR+4), mem.get(PTR+5))
        assert mem.get(PTR + 6) == (f2 >> 8) and mem.get(PTR + 7) == (f2 & 0xff), (p, f2)
        assert mem.get(PTR + 8) == ((p[8] + 25) & 0xff), (p[8], mem.get(PTR+8))
    assert ev == exp, (p, flag, r1083c, ev, exp)
    n += 1

res = {"cases": n,
       "0x10944": "r=0x1083C(0x105C4,pkt); if r&&[0x2000BFB8]: BE16(pkt[4:6])+=200; BE16(pkt[6:8])+=200; pkt[8]+=25; send 0x12A08"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
