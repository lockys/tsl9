import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
C11356 = 0x11356; P88 = PROV + 88; P88FN = 0x50088
G_HW = 0x2000BFD0    # auipc(0x114f8) - 1320   (halfword a1)
G_B = 0x2000BFD2     # auipc(0x11504) - 1330   (byte a2)
G_ID = 0x2000BFC8    # auipc(0x1151a) - 1362   (id byte for provider+88)
PADDR = {P88: P88FN}
STOPS = {C11356, P88FN, DONE}


def drive_114f6(a1, a2, idb):
    mem = dict(PADDR)
    mem[G_ID] = idb & 0xff
    ev = []
    pc, regs = 0x114f6, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a1": a1, "a2": a2}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C11356:
            ev.append(("11356",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P88FN:
            ev.append(("p88", r["a0"], r["a1"], r["a2"])); return ev, mem


def drive_1152c(idb):
    mem = dict(PADDR)
    mem[G_ID] = idb & 0xff
    pc, regs = 0x1152c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=100)
    assert pc == P88FN, hex(pc)
    return r["a0"], r["a1"], r["a2"]


random.seed(0x114f6 & 0xffff)
n = 0
for _ in range(20000):
    a1 = random.randrange(1 << 32); a2 = random.randrange(256); idb = random.randrange(256)
    ev, mem = drive_114f6(a1, a2, idb)
    assert ev == [("11356",), ("p88", idb, 2, 480)], (a1, a2, idb, ev)
    assert (mem.get(G_HW, 0) | (mem.get(G_HW + 1, 0) << 8)) == (a1 & 0xFFFF), (a1, mem.get(G_HW))
    assert mem.get(G_B, 0) == (a2 & 0xff), (a2, mem.get(G_B))

    a0, a1b, a2b = drive_1152c(idb)
    assert a0 == idb and a1b == 2 and a2b == 480, (idb, a0, a1b, a2b)
    n += 1

res = {"cases": n,
       "0x114F6": "[0x2000BFD0].hw=a1; [0x2000BFD2].b=a2; 0x11356(); tail provider+88([0x2000BFC8],2,480)",
       "0x1152C": "tail provider+88([0x2000BFC8],2,480)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
