import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; P = 0x2000bf25; B30 = 0x2000bf30
CALL = {0x8202: "enabled", 0x82a8: "rec", 0xfaf8: "faf8", 0xfa7c: "fa7c", 0xc7aa: "flag", 0xa658: "a658", 0xfe6a: "fe6a",
        0xed36: "ed36", 0xebac: "ebac"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def rb(m, a, n):
    return [m.get(a + j, 0) for j in range(n)]


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if nm == "enabled":
            evs.append(nm)
            ret = A["enabled"]
        elif nm == "rec":
            evs.append((nm, a[0], a[1]))
            for j, b in enumerate(A["rec"]):
                mem[a[2] + j] = b
        elif nm in ("faf8", "flag", "fe6a", "ed36"):
            evs.append((nm, a[0]))
        elif nm == "fa7c":
            evs.append((nm, tuple(rb(mem, a[0], 12))))
        elif nm == "ebac":
            evs.append((nm, a[0], a[1], a[2]))
        else:
            evs.append(nm)
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(41)
n = 0
kinds = set()
for _ in range(80000):
    cfgp = 0x20500000
    mem = {GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24}
    for i in range(4):
        mem[cfgp + i] = random.randrange(256)
    mem[cfgp + 1] = random.choice([0, 1, 2, 3, 4, 5, 7, random.randrange(256)])
    for k in range(5):
        mem[P + k] = random.choice([0, 0, 1, 2, 3])
    mem[GP + 357] = random.choice([6, 9, 10, 0, 3, 11, 5])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[6] = random.choice([112, 113, f[6]])
    if random.random() < .3:
        f[5] = 0
    for i, b in enumerate(f):
        mem[msg + i] = b
    A = {"enabled": random.choice([0, 1]), "rec": [random.randrange(256) for _ in range(12)]}
    A["rec"][2] = random.choice([0, 5])
    kind = random.choice(["step", "step", "frame"])
    kinds.add(kind)
    m0 = dict(mem)
    s = [g(m0, P + k) for k in range(5)]
    cfg1 = g(m0, cfgp + 1)
    kv = g(m0, GP + 357)
    exp = []
    out = 0x20800000
    mem[out] = 0
    evs, r = drive(0xc7e8 if kind == "step" else 0xc8a2, {"a0": out if kind == "step" else msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, A)
    if kind == "step":
        armed_b, armed_a, seen, rot, hold = s
        if not armed_a:
            res = 1 if armed_b else 0
            outv = 1 if armed_b else 0
        else:
            a4 = (cfg1 & 3) + 1 if (cfg1 & 3) else 2
            rot = (rot + 1) % a4
            if (cfg1 & 4):
                exp.append("enabled")
                if not A["enabled"]:
                    exp.append(("rec", 1, 8))
                    if A["rec"][2]:
                        exp.append(("faf8", int(rot != 0) + 1))
                        exp.append(("fa7c", tuple(A["rec"])))
            res = 2
            if not rot:
                res = 1
                if hold:
                    hold -= 1
                    if not hold:
                        exp.append(("flag", 0))
            outv = 1
        s = [armed_b, armed_a, seen, rot, hold]
        assert r["a0"] == res and g(mem, out) == outv
    else:
        armed_b, armed_a, seen, rot, hold = s
        if not seen:
            seen = (1 if f[6] == 112 else 0) if f[5] else 0
        s = [armed_b, armed_a, seen, rot, hold]
        if kv == 6 or ((kv - 9) & 255) <= 1:
            if (((f[6] & 3) - 1) & 255) <= 1:
                exp += ["a658", ("fe6a", 1)]
        else:
            exp.append(("ebac", 67 + ((f[4] >> 4) & 3), 67, B30))
            if f[5] & 15:
                exp += ["a658", ("fe6a", 1)]
            exp.append(("ed36", (f[4] >> 4) & 3))
    assert evs == exp, (kind, evs, exp)
    assert [g(mem, P + k) for k in range(5)] == s, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
