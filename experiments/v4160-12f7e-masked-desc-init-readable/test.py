import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P72 = PROV + 72; P72FN = 0x50072
C12F48 = 0x12f48
G = 0x2000C594     # auipc(0x12f84) + 1552
PADDR = {P72: P72FN}
STOPS = {P72FN, C12F48, DONE}
# fixed descriptor words (read-modify-write constants over the zeroed block -> deterministic)
WORDS = [0xFF000000, 0x99800300, 0x0000FF04, 0x049AA023, 0x030000FF, 0xFF089B00,
         0xA0230000, 0x00FF089C, 0x9F000300, 0xFF00FF0C, 0x0C9E9803, 0x03FF00FF]


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive():
    mem = dict(PADDR)
    ev = []
    pc, regs = 0x12f7e, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a5": PROV}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == C12F48:
            ev.append(("12f48",)); return ev, mem
        if pc == P72FN:
            dst, val, ln = r["a0"], r["a1"], r["a2"]
            ev.append(("p72", dst, val, ln))
            for i in range(ln):
                mem[(dst + i) & M] = val & 0xff
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == DONE:
            ev.append(("ret",)); return ev, mem


ev, mem = drive()
assert ev == [("p72", G, 0, 256), ("12f48",)], ev
assert mem.get(G + 255, 0) == 90, mem.get(G + 255)
assert mem.get(G + 48, 0) == 0, mem.get(G + 48)
for i, w in enumerate(WORDS):
    assert rw(mem, G + i * 4) == w, (i, hex(rw(mem, G + i * 4)), hex(w))

res = {"seq": "provider+72(0x2000C594, 0, 256); build fixed 48-byte descriptor; [+48]=0; [+255]=90; tail 0x12F48",
       "descriptor": ["0x%08X" % w for w in WORDS]}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
