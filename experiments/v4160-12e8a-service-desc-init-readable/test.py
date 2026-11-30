import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P72 = PROV + 72; P72FN = 0x50072
C12E54 = 0x12e54
G = 0x2000C494     # auipc(0x12e90) + 1540
PADDR = {P72: P72FN}
STOPS = {P72FN, C12E54, DONE}
W = {0: 0xB431402, 4: 0xD450C44, 8: 0x2B0C2C0A, 12: 0x5F1F501E, 16: 0x2A211E20}


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive():
    mem = dict(PADDR)
    ev = []
    pc, regs = 0x12e8a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a5": PROV}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == C12E54:
            ev.append(("12e54",)); return ev, mem
        if pc == P72FN:
            dst, val, ln = r["a0"], r["a1"], r["a2"]
            ev.append(("p72", dst, val, ln))
            for i in range(ln):
                mem[(dst + i) & M] = val & 0xff
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == DONE:
            ev.append(("ret",)); return ev, mem


ev, mem = drive()
assert ev == [("p72", G, 0, 256), ("12e54",)], ev
assert mem.get(G + 255, 0) == 90, mem.get(G + 255)
for off, val in W.items():
    assert rw(mem, G + off) == val, (off, hex(rw(mem, G + off)), hex(val))

res = {"seq": "provider+72(0x2000C494, 0, 256); write descriptor words + marker 90 at +255; tail 0x12E54",
       "descriptor": [hex(W[o]) for o in (0, 4, 8, 12, 16)]}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
