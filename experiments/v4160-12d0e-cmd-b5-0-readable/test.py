import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TBL = 0x2000c038
COPY = 0xe04c; VAL = 0x82d2
ACK, APPLY, SCHED, OSEL = 0x820c, 0x9454, 0x9b36, 0x12abe
PADDR = {PROV + 76: COPY}
STOPS = set(PADDR.values()) | {VAL, ACK, APPLY, SCHED, OSEL}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, v82):
    evs = []
    csr = {}
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=4000, csr=csr)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2")]
        if pc == COPY:
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        elif pc == VAL: pass
        elif pc == ACK: evs.append("ack")
        elif pc == APPLY: evs.append(("apply", a[0]))
        elif pc == SCHED: evs.append(("sched", a[0]))
        elif pc == OSEL: evs.append(("osel", a[0], g(mem, a[1], 2), a[2]))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(105)
n = 0
for _ in range(80000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    for i in range(32):
        for k in range(12):
            mem[TBL + 12 * i + k] = random.randrange(256)
        put(mem, TBL + 12 * i, 0, 2)
    occ = random.randrange(32)
    rec = TBL + 12 * occ
    put(mem, rec, 1, 2)          # type 1
    mem[rec + 2] = 4; mem[rec + 3] = 181; mem[rec + 4] = 98; mem[rec + 5] = 0
    mem[rec + 6] = random.randrange(256)
    mem[rec + 11] = random.choice([0, 1, 2, 3, random.randrange(256)])
    b6 = mem[rec + 6]; b11 = mem[rec + 11]
    exp = ["ack", ("apply", b6), ("sched", 0),
           ("osel", b11, 0, 2),
           ("osel", 1 if b11 == 2 else 2, 1, 2)]
    evs = drive(0x12c58, {"sp": SP, "gp": GP, "ra": DONE}, mem, 0)
    assert evs == exp, (b11, evs, exp)
    n += 1
res = {"cases": n, "path": "cmd_byte5_0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
