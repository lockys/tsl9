import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TBL = 0x2000c038
COPY = 0xe04c; VAL = 0x82d2
COTH, C0, C90 = 0x12d78, 0x12d0e, 0x12d4c
PADDR = {PROV + 76: COPY}
STOPS = set(PADDR.values()) | {VAL, COTH, C0, C90}
TERM = {COTH: "other", C0: "b5_0", C90: "b5_90"}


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
            return evs, "ret"
        if pc in TERM:
            evs.append(TERM[pc]); return evs, TERM[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == COPY:
            evs.append("copy")
            for j in range(a[2]):
                mem[a[0] + j] = mem.get(a[1] + j, 0)
        elif pc == VAL:
            evs.append("validate"); ret = v82
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(103)
n = 0
paths = set()
for _ in range(100000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    for i in range(32):
        for k in range(12):
            mem[TBL + 12 * i + k] = random.randrange(256)
        put(mem, TBL + 12 * i, 0, 2)                 # all free by default
    # occupy exactly one slot
    occ = random.choice([None] + list(range(32)))
    exp = []
    outcome = "ret"
    v82 = random.choice([0, 0, 1])
    rec_free = None
    if occ is not None:
        rec = TBL + 12 * occ
        put(mem, rec, random.randrange(1, 65536), 2)   # handle != 0
        rec_free = rec
        # slot content bytes (after copy -> buf): type at +0..1, +2,+3,+4,+5
        typ = random.choice([1, 1, random.randrange(65536)])
        put(mem, rec, typ, 2)                          # keep handle nonzero? handle==type here (buf[0..1]=handle)
        if typ == 0:
            put(mem, rec, random.randrange(1, 65536), 2); typ = g(mem, rec, 2)
        mem[rec + 2] = random.choice([4, 4, random.randrange(256)])
        mem[rec + 3] = random.choice([181, 181, random.randrange(256)])
        mem[rec + 4] = random.choice([98, 98, random.randrange(256)])
        mem[rec + 5] = random.choice([0, 90, random.randrange(256)])
        exp.append("copy")
        exp.append("validate")
        if v82 == 0:
            if typ != 1:
                paths.add("other"); exp.append("other"); outcome = "other"
            elif mem[rec + 2] == 4 and mem[rec + 3] == 181 and mem[rec + 4] == 98:
                if mem[rec + 5] == 0:
                    paths.add("b5_0"); exp.append("b5_0"); outcome = "b5_0"
                elif mem[rec + 5] == 90:
                    paths.add("b5_90"); exp.append("b5_90"); outcome = "b5_90"
                else:
                    paths.add("pat_skip")
            else:
                paths.add("pat_skip")
        else:
            paths.add("badrec")
    else:
        paths.add("empty")
    evs, oc = drive(0x12c58, {"sp": SP, "gp": GP, "ra": DONE}, mem, v82)
    assert oc == outcome and evs == exp, (occ, oc, outcome, evs, exp)
    if rec_free is not None:
        assert g(mem, rec_free, 2) == 0   # slot freed
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
