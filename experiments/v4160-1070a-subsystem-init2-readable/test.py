import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
C10032 = 0x10032; C1061C = 0x1061c; C9AF0 = 0x9af0; C90B0 = 0x90b0
P72 = PROV + 72; P72FN = 0x50072
G1 = 0x2000BFB8    # auipc(0x10722) - 1898
H1 = 0x9B36        # auipc(0x10730) + 1030
H2 = 0x107C0       # auipc(0x1073e) + 130
PADDR = {P72: P72FN}
STOPS = {C10032, C1061C, C9AF0, C90B0, P72FN, DONE}


def drive():
    mem = dict(PADDR)
    ev = []
    pc, regs = 0x1070a, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev, mem
        if pc == P72FN:
            dst, val, ln = r["a0"], r["a1"], r["a2"]
            ev.append(("p72", dst, val, ln))
            for i in range(ln):
                mem[(dst + i) & M] = val & 0xff
            regs = dict(r, a0=dst); pc = r["ra"]
        else:
            tag = {C10032: "10032", C1061C: "1061c", C9AF0: "9af0", C90B0: "90b0"}[pc]
            if pc == C90B0:
                ev.append(("90b0", r["a0"]))
            else:
                ev.append((tag,))
            regs = dict(r, a0=0); pc = r["ra"]


ev, mem = drive()
exp = [("10032",), ("1061c",), ("p72", G1, 0, 12), ("9af0",), ("90b0", H1), ("90b0", H2)]
assert ev == exp, (ev, exp)
# the 12-byte zero fill landed at G1
for i in range(12):
    assert mem.get(G1 + i, 0) == 0, i

res = {"seq": "0x10032(); 0x1061C(); provider+72(&0x2000BFB8,0,12); 0x9AF0(); 0x90B0(0x9B36); tailcall 0x90B0(0x107C0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
