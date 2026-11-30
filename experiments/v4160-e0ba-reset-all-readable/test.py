import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead
UNCOND = [(0xbd00, 1), (0xfa3c, 0), (0xfd6a, 1), (0xfa4a, 0), (0xfafe, 0), (0xf838, 0), (0xb5c6, 0), (0xb242, 0)]
PAIRS = [(0x8440, 0x17344, (0, 0)), (0xa968, 0xa6aa, ()), (0xd314, 0xd2ee, (0,)), (0x181c4, 0x1811a, (0, 3, 1)),
         (0xc35a, 0xbd6e, (0,)), (0xcd44, 0xcc8c, (0, 0)), (0xf7d2, 0xf796, (0, 0)), (0xf6b0, 0xf688, (0, 0)),
         (0xf714, 0xf6ec, (0, 0)), (0xf78c, 0xf750, (0, 0)), (0xf6e2, 0xf6ba, (0, 0)), (0xf746, 0xf71e, (0, 0)),
         (0xcc82, 0xcc78, (0,)), (0xf67e, 0xf672, (0,))]
NARGS = {a: n for a, n in UNCOND} | {s: len(args) for _, s, args in PAIRS} | {g_: 0 for g_, _, _ in PAIRS}
NARGS |= {0x13d48: 1, 0xd052: 0, 0x8202: 0, 0x9508: 1, 0x81b0: 0, 0xd05c: 3, 0x9fc8: 0, 0x9124: 4}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, ans):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *NARGS}, limit=3000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        evs.append((pc, *a[:NARGS[pc]]))
        regs = dict(r, a0=ans.get(pc, 0))
        pc = r["ra"]


random.seed(56)
n = 0
kinds = set()
for _ in range(40000):
    mem = {GP + 357: random.randrange(0, 8)}
    put(mem, GP + 272, random.choice([0, 1000, 100000]), 4)
    kind = random.choice(["reset", "reset", "lim", "lim", "later"])
    kinds.add(kind)
    ans = {gt: random.choice([0, 1]) for gt, _, _ in PAIRS}
    ans[0xd052] = random.choice([4, 4, 1])
    ans[0x8202] = random.choice([1, 1, 0])
    last = g(mem, GP + 272, 4)
    ans[0x81b0] = (last + random.choice([0, 1999, 2000, 50000])) & 0xffffffff
    m0 = dict(mem)
    entry = {"reset": 0xe0ba, "lim": 0xe1a6, "later": 0xe20c}[kind]
    evs, r = drive(entry, {"sp": 0x30000000, "gp": GP, "ra": DONE}, mem, ans)
    exp = []
    if kind == "reset":
        exp += [(a, 0) if nn else (a,) for a, nn in UNCOND]
        for gt, st, args in PAIRS:
            exp.append((gt,))
            if ans[gt]:
                exp.append((st, *args))
        exp.append((0x13d48, 0))
    elif kind == "lim":
        kv = g(m0, GP + 357)
        if ((kv - 1) & 255) <= 3:
            exp.append((0xd052,))
            ok = ans[0xd052] == 4
            if ok:
                exp.append((0x8202,))
                ok = bool(ans[0x8202])
            if not ok:
                exp.append((0x9508, 0))
            else:
                exp.append((0x81b0,))
                if ((ans[0x81b0] - last) & 0xffffffff) > 1999:
                    exp += [(0xd05c, 3, 15, 1), (0x9fc8,)]
                last = ans[0x81b0]
    else:
        exp = [(0x9124, 0xe0ba, 0, 1000, 0)]
    assert evs == exp, (kind, [hex(e[0]) for e in evs], [hex(e[0]) for e in exp])
    assert g(mem, GP + 272, 4) == last
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
