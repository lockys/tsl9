import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P76, P88 = PROV + 76, PROV + 88
P76FN, P88FN = 0x50076, 0x50088
C1787C = 0x1787c
GP100 = GP + 100; GP367 = GP + 367; GP368 = GP + 368; GP376 = GP + 376; GP379 = GP + 379
PADDR = {P76: P76FN, P88: P88FN}
STOPS = {P76FN, P88FN, C1787C, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(mode, idx, rec_w0, rec_w1, gp100, gp379):
    mem = dict(PADDR)
    wr(mem, GP100, gp100)
    mem[GP379] = gp379 & 0xff
    ev = []
    pc, regs = 0x1798a, {"sp": SP, "gp": GP, "ra": DONE, "a0": mode, "a1": idx}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=300)
        if pc == DONE:
            return ev, {k: mem.get(v, None) for k, v in
                        (("367", GP367), ("368", GP368), ("376", GP376))}
        if pc == P76FN:
            dst = r["a0"]
            ev.append(("p76", dst, r["a1"], r["a2"]))
            wr(mem, dst, rec_w0); wr(mem, dst + 4, rec_w1)   # emulate the 7-byte copy
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == P88FN:
            ev.append(("p88", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C1787C:
            ev.append(("1787c", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x1798a & 0xffff)
n = 0
for _ in range(20000):
    mode = random.choice([0, random.randrange(1, 1 << 32)])
    idx = random.choice([random.randrange(0, 36), random.randrange(36, 256)])
    rec_w0 = random.randrange(1 << 32)
    rec_w1 = random.randrange(1 << 32)
    gp100 = random.randrange(1 << 32)
    gp379 = random.randrange(256)
    ev, g = drive(mode, idx, rec_w0, rec_w1, gp100, gp379)

    if idx > 35:
        assert ev == [] and all(v is None for v in g.values()), (idx, ev, g)
        n += 1; continue
    if mode != 0:
        assert ev == [("p88", gp379, 2, 2)], ev
        assert g["376"] == (idx & 0xff), (idx, g)
        assert g["367"] is None and g["368"] is None
    else:
        dst = SP - 32 + 8
        src = (idx * 7 + gp100) & M
        exp = [("p76", dst, src, 7)]
        field = (rec_w0 >> 10) & 63
        bit = (rec_w1 >> 23) & 1
        exp367 = bit if (field & 1) else None
        exp368 = bit if (field & 2) else None
        exp.append(("1787c", dst))
        assert ev == exp, (hex(rec_w0), ev, exp)
        assert g["367"] == exp367 and g["368"] == exp368, (field, bit, g, exp367, exp368)
    n += 1

res = {"cases": n,
       "guard": "idx>35 -> return",
       "mode!=0": "gp[376]=idx; prov88(gp[379],2,2)",
       "mode==0": "prov76(buf, gp[100]+idx*7, 7); field=(w0>>10)&63; if f&1 gp[367]=(w1>>23)&1; if f&2 gp[368]=same; 0x1787C(buf)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
