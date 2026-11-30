import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; ST = 0x20800000
CALL = {0x81b0: "now", 0x9124: "timer"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, nows):
    evs = []
    nows = list(nows)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=1000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        ret = 0
        if nm == "now":
            evs.append(nm)
            ret = nows.pop(0)
        else:
            evs.append((nm, r["a0"], r["a1"], r["a2"], r["a3"]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(51)
n = 0
kinds = set()
for _ in range(100000):
    mem = {GP + 357: random.randrange(0, 12), ST: random.choice([0, 1, 2, 3])}
    put(mem, ST + 4, random.choice([0, 1000, 5000, random.getrandbits(32)]), 4)
    kind = random.choice(["deb", "deb", "deb", "arm", "cls"])
    kinds.add(kind)
    x = random.choice([0, 1, 2, 3, 4, 5, 255, random.getrandbits(32)])
    y = random.choice([0, 1, 5])
    cb = random.getrandbits(16)
    t0 = g(mem, ST + 4, 4)
    nows = [(t0 + random.choice([0, 999, 1000, 1999, 2000, 4999, 5000, 255000, 1 << 31])) & 0xffffffff]
    entry = {"deb": 0xd868, "arm": 0xd8e2, "cls": 0xd90e}[kind]
    regs = {"a0": cb if kind == "arm" else x, "a1": y, "a2": ST, "a3": ST + 4, "sp": 0x30000000, "gp": GP, "ra": DONE}
    m0 = dict(mem)
    evs, r = drive(entry, regs, mem, nows)
    exp = []
    kv = g(m0, GP + 357)
    stv = g(m0, ST)
    t = t0
    ret = 0
    if kind == "deb":
        if x:
            if stv == 0:
                if y:
                    exp.append("now")
                    t = nows[0]
                    stv = 1
            elif stv == 1:
                if not y:
                    stv = 0
                else:
                    exp.append("now")
                    if ((nows[0] - t0) & 0xffffffff) >= ((x * 1000) & 0xffffffff):
                        stv = 2
                        ret = y
            elif stv == 2:
                if not y:
                    stv = 0
        assert r["a0"] == ret, (x, y, kv, stv)
    elif kind == "arm":
        if ((kv - 7) & 255) > 1:
            exp.append(("timer", cb, 0, 250, 0))
        assert r["a0"] == 3
    else:
        if ((kv - 7) & 255) > 1:
            exp.append(("timer", y, 0, 250, 0))
            ret = 3
        elif x == 1:
            ret = 6
        elif x == 0:
            ret = 3
        else:
            ret = 2 + int(((x - 3) & 255) > 1)
        assert r["a0"] == ret, (kv, x)
    assert evs == exp, (kind, evs, exp)
    assert (g(mem, ST), g(mem, ST + 4, 4)) == (stv, t), kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
