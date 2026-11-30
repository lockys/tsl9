import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CD272 = 0xd272; CB0FC = 0xb0fc; C820C = 0x820c; C10032 = 0x10032
C12B24 = 0x12b24; C9124 = 0x9124; C13D48 = 0x13d48
G_CTR = 0x2000BFB4   # auipc(0x1076a) - 1974
G_ST = 0x2000BFB5    # auipc(0x10772) - 1981
H1 = 0x9B36          # auipc(0x10788) + 942
PKT = 0x10630        # auipc(0x107aa) - 378
STOPS = {CD272, CB0FC, C820C, C10032, C12B24, C9124, C13D48, DONE}


def drive(arg, ctr0):
    mem = {G_CTR: ctr0 & 0xff}
    ev = []
    pc, regs = 0x1074c, {"sp": SP, "gp": GP, "ra": DONE, "a0": arg}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev, mem.get(G_CTR, 0) & 0xff, mem.get(G_ST, 0) & 0xff
        if pc == C9124:
            ev.append(("9124", r["a0"], r["a1"], r["a2"], r["a3"]))
            if r["a0"] == PKT:   # tail schedule (arg==6)
                return ev, mem.get(G_CTR, 0) & 0xff, mem.get(G_ST, 0) & 0xff
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C820C:
            ev.append(("820c", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        else:
            tag = {CD272: "d272", CB0FC: "b0fc", C10032: "10032", C12B24: "12b24", C13D48: "13d48"}[pc]
            ev.append((tag,)); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x1074c & 0xffff)
n = 0
for _ in range(20000):
    arg = random.choice([0, 6, random.randrange(1, 256), random.randrange(1 << 32)])
    ctr0 = random.randrange(256)
    ev, ctr1, st1 = drive(arg, ctr0)

    exp = [("d272",), ("b0fc",), ("820c", 0), ("10032",), ("12b24",)]
    if arg != 0:
        exp.append(("9124", H1, 1, 500, 0))
    exp.append(("13d48",))
    if arg == 6:
        exp.append(("9124", PKT, 1, 20, 0))
    assert ev == exp, (arg, ev, exp)
    assert ctr1 == 0, ctr1
    assert st1 == (arg & 0xff), (arg, st1)
    n += 1

res = {"cases": n,
       "seq": "0xD272();0xB0FC();0x820C(0);0x10032(); [0x2000BFB4]=0;[0x2000BFB5]=arg; 0x12B24();",
       "cond": "if arg!=0: 0x9124(0x9B36,1,500,0); 0x13D48(); if arg==6: tail 0x9124(0x10630,1,20,0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
