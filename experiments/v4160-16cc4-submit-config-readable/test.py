import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
FILL, COPY = PROV + 72, PROV + 76
FILLFN, COPYFN = 0xe048, 0xe04c
SP169 = 0x169dc; IO2 = 0x16a30; WRITE = 0x168de; FIN = 0x16858
SRCP = 0x20050000
PADDR = {FILL: FILLFN, COPY: COPYFN}
STOPS = {FILLFN, COPYFN, SP169, IO2, WRITE, FIN, DONE}
SEL = [0x00, 0x04, 0x08, 0x10, 0x14, 0x18]


def drive(which, src, length, arg4):
    mem = dict(PADDR)
    for i, b in enumerate(src):
        mem[SRCP + i] = b
    # zero the stack scratch region so gap bytes are deterministic
    for i in range(80):
        mem[SP - 64 + i] = 0
    for i in range(4):
        mem[SP + 60 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    buf12 = {}
    pc, regs = 0x16cc4, {"sp": SP, "gp": GP, "ra": DONE, "a0": which, "a1": SRCP, "a2": length, "a3": arg4}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000)
        if pc == DONE:
            return ev + [("ret",)]
        if pc == FILLFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = r["a1"] & 0xff
            ev.append(("fill", r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == COPYFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            ev.append(("copy", r["a1"] - SRCP, r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == SP169:
            ev.append(("sp", r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == IO2:
            ev.append(("io2", r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == WRITE:
            rec = tuple(mem.get(r["a2"] + j, 0) for j in range(r["a3"]))
            ev.append(("wr", r["a1"], rec)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == FIN:
            ev.append(("fin", r["a0"], r["a1"])); return ev


random.seed(0x16cc4 & 0xffff)
n = 0
for _ in range(10000):
    which = random.choice([1, 2, random.randrange(256)])
    length = random.randrange(0, 16)
    src = [random.randrange(256) for _ in range(16)]
    arg4 = random.randrange(1 << 32)
    ev = drive(which, src, length, arg4)

    if (which - 1) & 0xff > 1:
        assert ev == [("ret",)], (which, ev)
        n += 1
        continue
    clen = (length & 0xff) if length <= 12 else 12
    buf = [0] * 12
    for j in range(clen):
        buf[j] = src[j]
    exp = [("fill", 12), ("copy", 0, clen), ("sp", 128), ("io2", 96, 32), ("io2", 112, 32)]
    for i in range(6):
        v = (buf[i * 2] | (buf[i * 2 + 1] << 8)) & 0x7ff
        rec = ((v >> 3) & 0xff, (v << 5) & 0xff, 0, 0)
        exp.append(("wr", SEL[i], rec))
    exp.append(("sp", 0))
    exp.append(("fin", which, arg4))
    assert ev == exp, (which, length, ev[:3], exp[:3], ev[5:8], exp[5:8])
    n += 1
res = {"cases": n, "records": 6, "selectors": SEL}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
