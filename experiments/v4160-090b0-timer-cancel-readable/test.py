import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P104, P92 = PROV + 104, PROV + 92
P104FN, P92FN = 0x50104, 0x50092
TABLE = 0x2000BE08   # auipc(0x90b2) - 682
GP166 = GP + 166
PADDR = {P104: P104FN, P92: P92FN}
STOPS = {P104FN, P92FN, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(cb, entries, gp166):
    mem = dict(PADDR)
    mem[GP166] = gp166 & 0xff
    for i, (ecb, ectx) in enumerate(entries):
        wr(mem, TABLE + i * 12 + 4, ecb)
        wr(mem, TABLE + i * 12 + 8, ectx)
    ev = []
    pc, regs = 0x90b0, {"sp": SP, "gp": GP, "ra": DONE, "a0": cb}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ("ret", r["a0"] & M), ev, mem
        if pc == P104FN:
            ev.append(("p104", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P92FN:
            ev.append(("p92", r["a0"], r["a1"])); return ("tailp92",), ev, mem


random.seed(0x90b0 & 0xffff)
n = 0
for _ in range(20000):
    entries = [(random.randrange(1 << 32), random.choice([0, random.randrange(1, 1 << 32)])) for _ in range(15)]
    gp166 = random.randrange(256)
    # choose cb: sometimes match an existing entry
    if random.random() < 0.7:
        idx = random.randrange(15)
        cb = entries[idx][0]
    else:
        cb = random.randrange(1 << 32)
    end, ev, mem = drive(cb, entries, gp166)

    # find first matching entry
    found = next((i for i, (ecb, _) in enumerate(entries) if ecb == cb), None)
    if found is None:
        assert end == ("ret", 1) and ev == [], (cb, end, ev)
    else:
        ctx = entries[found][1]
        exp = []
        if ctx != 0:
            exp.append(("p104", ctx))
        exp.append(("p92", gp166, (1 << found) & 0xFFFF))
        assert end == ("tailp92",) and ev == exp, (found, ctx, ev, exp)
        assert rw(mem, TABLE + found * 12 + 4) == 0 and rw(mem, TABLE + found * 12 + 8) == 0
    n += 1

res = {"cases": n,
       "cancel": "search 15-entry timer table (0x2000BE08, stride 12) for [+4]==cb; if found: free [+8] via provider+104, clear [+4]/[+8], tail provider+92(gp[166], 1<<i); else return 1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
