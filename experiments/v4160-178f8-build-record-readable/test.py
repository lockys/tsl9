import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P72 = PROV + 72; P72FN = 0x50072
C1787C = 0x1787c
PADDR = {P72: P72FN}
STOPS = {P72FN, C1787C, DONE}


def drive():
    mem = dict(PADDR)
    ev = []
    rec = None
    pc, regs = 0x178f8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, rec
        if pc == P72FN:
            dst, val, ln = r["a0"], r["a1"], r["a2"]
            ev.append(("p72", dst, val, ln))
            for i in range(ln):
                mem[(dst + i) & M] = val & 0xff
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == C1787C:
            base = r["a0"]
            rec = [mem.get(base + i, 0) & 0xff for i in range(7)]
            ev.append(("1787c", base)); regs = dict(r, a0=0); pc = r["ra"]


ev, rec = drive()
# deterministic (no inputs): single exhaustive run
tags = [e[0] for e in ev]
assert tags == ["p72", "1787c"], tags
assert ev[0][1:] == (SP - 32 + 8, 0, 7), ev[0]           # zero 7 bytes at sp+8
assert rec == [0x00, 0x0C, 0x00, 0xFF, 0x00, 0x1F, 0x80], rec  # fixed record

res = {"record_bytes": [hex(b) for b in rec],
       "seq": "prov72(buf,0,7); buf.word[0]=0xFF000C00; buf.half[4]=0x1F00; buf.byte[6]=0x80; 0x1787C(buf)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
