import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1083C = 0x1083c; C12A08 = 0x12a08
PRED_A = 0x1056E   # auipc(0x108e0) - 882
PRED_B = 0x1059C   # auipc(0x10938) - 924
FLAG = 0x2000BFB8  # auipc(0x108f0) + 1736
T2 = 0x1A4E4       # auipc(0x10904) - 1056
PTR = 0x20006A00
STOPS = {C1083C, C12A08, DONE}


def drive_108d8(pkt9, flag, r1083c, table):
    mem = {PTR + 9: pkt9 & 0xff, FLAG: flag & 0xff}
    for i, b in enumerate(table):
        mem[T2 + i] = b & 0xff
    ev = []
    pc, regs = 0x108d8, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C1083C:
            ev.append(("1083c", r["a0"], r["a1"])); regs = dict(r, a0=r1083c); pc = r["ra"]
        elif pc == C12A08:
            ev.append(("12a08", r["a0"])); return ev, mem


def drive_10936():
    pc, r, _ = run(0x10936, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}, {}, stops=STOPS, limit=60)
    return pc, r["a0"], r.get("a1", 0)


random.seed(0x108d8 & 0xffff)
n = 0
for _ in range(20000):
    pkt9 = random.randrange(256)
    flag = random.choice([0, random.randrange(1, 256)])
    r1083c = random.choice([0, random.randrange(1, 1 << 32)])
    table = [random.randrange(256) for _ in range(16)]
    ev, mem = drive_108d8(pkt9, flag, r1083c, table)

    exp = [("1083c", PRED_A, PTR)]
    if (r1083c & M) != 0 and (flag & 0xff) != 0:
        seq = (pkt9 + 16) & 0xff
        exp.append(("12a08", PTR))
        assert mem.get(PTR + 3, None) == 10, mem.get(PTR + 3)
        assert mem.get(PTR + 9, None) == seq, (pkt9, mem.get(PTR + 9))
        assert mem.get(PTR + 10, None) == table[seq >> 4], (seq, mem.get(PTR + 10), table[seq >> 4])
    assert ev == exp, (pkt9, flag, r1083c, ev, exp)
    n += 1

# 0x10936: tail 0x1083C(0x1059C, pkt)
pc, a0, a1 = drive_10936()
assert pc == C1083C and a0 == PRED_B and a1 == PTR, (hex(pc), hex(a0), hex(a1))

res = {"cases": n,
       "0x108D8": "r=0x1083C(0x1056E,pkt); if r&&[0x2000BFB8]: pkt[3]=10; pkt[9]+=16; pkt[10]=T2[pkt[9]>>4]; send 0x12A08",
       "0x10936": "tailcall 0x1083C(0x1059C, pkt)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
