import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
C10DCC = 0x10dcc; P88 = PROV + 88; P88FN = 0x50088
G1 = 0x2000BFE0    # auipc(0x12668) - 1672
G2 = 0x2000BFC8    # auipc(0x12674) - 1708  (id base)
PADDR = {P88: P88FN}
STOPS = {C10DCC, P88FN, DONE}


def drive(idb):
    mem = dict(PADDR)
    mem[G2] = idb & 0xff
    ev = []
    pc, regs = 0x12660, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C10DCC:
            ev.append(("10dcc",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P88FN:
            ev.append(("p88", r["a0"], r["a1"], r["a2"])); return ev, mem


random.seed(0x12660 & 0xffff)
n = 0
for _ in range(20000):
    idb = random.randrange(256)
    ev, mem = drive(idb)
    assert ev == [("10dcc",), ("p88", idb, 4, 32000)], (idb, ev)
    assert mem.get(G1, 0) == 1, mem.get(G1)
    assert mem.get(G2 + 1, 0) == 1, mem.get(G2 + 1)
    assert mem.get(G2 + 11, 0) == 0, mem.get(G2 + 11)
    n += 1

res = {"cases": n,
       "0x12660": "[0x2000BFE0]=1; 0x10DCC(); [0x2000BFC9]=1; [0x2000BFD3]=0; tail provider+88([0x2000BFC8], 4, 32000)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
