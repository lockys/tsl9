import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1083C = 0x1083c; C12A08 = 0x12a08
PRED = 0x105EC   # auipc(0x10a1e) - 1074
FLAG = 0x2000BFB8
FLAG2 = 0x2000BFC4  # auipc(0x10a4c) + 1400
T1 = 0x1A518; T2 = 0x1A528; T3 = 0x1A538
PTR = 0x20007000
STOPS = {C1083C, C12A08, DONE}


def drive(pkt4, pkt6, pkt7, flag, flag2, r1083c, t1, t2, t3):
    mem = {FLAG: flag & 0xff, FLAG2: flag2 & 0xff, PTR + 4: pkt4 & 0xff, PTR + 6: pkt6 & 0xff, PTR + 7: pkt7 & 0xff}
    for i in range(16):
        mem[T1 + i] = t1[i]; mem[T2 + i] = t2[i]; mem[T3 + i] = t3[i]
    ev = []
    pc, regs = 0x10a16, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C1083C:
            ev.append(("1083c", r["a0"], r["a1"])); regs = dict(r, a0=r1083c); pc = r["ra"]
        elif pc == C12A08:
            ev.append(("12a08", r["a0"])); return ev, mem


random.seed(0x10a16 & 0xffff)
n = 0
for _ in range(20000):
    pkt4 = random.randrange(256); pkt6 = random.randrange(256); pkt7 = random.randrange(256)
    flag = random.choice([0, random.randrange(1, 256)])
    flag2 = random.choice([0, random.randrange(1, 256)])
    r1083c = random.choice([0, random.randrange(1, 1 << 32)])
    t1 = [random.randrange(256) for _ in range(16)]
    t2 = [random.randrange(256) for _ in range(16)]
    t3 = [random.randrange(256) for _ in range(16)]
    ev, mem = drive(pkt4, pkt6, pkt7, flag, flag2, r1083c, t1, t2, t3)

    exp = [("1083c", PRED, PTR)]
    if (r1083c & M) != 0 and (flag & 0xff) != 0:
        idx = (pkt4 + 1) % 15
        exp.append(("12a08", PTR))
        assert mem.get(PTR + 5) == 48 and mem.get(PTR + 4) == idx, (pkt4, mem.get(PTR+4))
        if (flag2 & 0xff) != 0:
            assert mem.get(PTR + 3) == t1[idx], ("T1", mem.get(PTR+3), t1[idx])
            assert mem.get(PTR + 6) == 0x2B and mem.get(PTR + 7) == 0x2E
            assert mem.get(PTR + 8) == 0 and mem.get(PTR + 9) == 0 and mem.get(PTR + 10) == 0
        elif (pkt6 | (pkt7 << 8)) == 0:
            assert mem.get(PTR + 3) == t2[idx], ("T2", mem.get(PTR+3), t2[idx])
        else:
            assert mem.get(PTR + 3) == t3[idx], ("T3", mem.get(PTR+3), t3[idx])
            assert mem.get(PTR + 6) == 0x5D and mem.get(PTR + 7) == 0x59
            assert mem.get(PTR + 8) == 0 and mem.get(PTR + 10) == 0
    assert ev == exp, (ev, exp)
    n += 1

res = {"cases": n,
       "0x10A16": "r=0x1083C(0x105EC,pkt); if r&&[0x2000BFB8]: idx=(pkt[4]+1)%15; pkt[5]=48; pkt[4]=idx;",
       "branch": "[0x2000BFC4]!=0: pkt[3]=T1[idx],pkt[6:8]=0x2E2B,clr; else pkt[6:8]==0: pkt[3]=T2[idx]; else pkt[3]=T3[idx],pkt[6:8]=0x595D,clr; send 0x12A08"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
