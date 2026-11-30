import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; Q = 0x2000bf6a; BIT = 0x2000bf68; PA, PB = 0x20800000, 0x20800001
CALL = {0x13c4e: "changed", 0xd052: "probe", 0xfe1c: "out", 0x167a6: "event", 0xb254: "tcb"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem, probe):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=1000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        ret = 0
        if nm == "probe":
            evs.append(nm)
            ret = probe
        elif nm == "changed":
            evs.append(nm)
        else:
            evs.append((nm, r["a0"]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(52)
n = 0
kinds = set()
for _ in range(100000):
    cfgp = 0x20500000
    mem = {GP + 84: cfgp & 255, GP + 85: (cfgp >> 8) & 255, GP + 86: (cfgp >> 16) & 255, GP + 87: cfgp >> 24}
    for i in range(8):
        mem[cfgp + i] = random.randrange(256)
    mem[cfgp + 6] = random.choice([0, 0x10, 0x80, 0x90, random.randrange(256)])
    for k in range(4):
        mem[Q + k] = random.choice([2, 2, 2, 1, 0, 3])
    mem[GP + 257] = random.choice([0, 1])
    mem[BIT] = random.choice([0, 1])
    mem[PA] = random.choice([0, 1, 2, 3])
    mem[PB] = random.choice([0, 1, 2, 3])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    f[3] = random.choice([f[3], (random.randrange(0, 7) << 3), (random.randrange(0, 16) << 3)])
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["upd", "upd", "upd", "out", "bit"])
    kinds.add(kind)
    v = random.choice([0, 1, 2, 3, 2, 1])
    on = random.choice([0, 1])
    probe = random.choice([2, 2, 0, 1])
    m0 = dict(mem)
    c6 = g(m0, cfgp + 6)
    q = [g(m0, Q + k) for k in range(4)]
    pa, pb, act, bit = g(m0, PA), g(m0, PB), g(m0, GP + 257), g(m0, BIT)
    all2 = all(x == 2 for x in q)
    if kind == "upd":
        regs = {"a0": PA, "a1": PB, "a2": v}
        entry = 0xd956
    elif kind == "out":
        regs = {"a0": on}
        entry = 0xda36
    else:
        regs = {"a0": msg}
        entry = 0xda74
    regs.update({"sp": 0x30000000, "gp": GP, "ra": DONE})
    evs, r = drive(entry, regs, mem, probe)
    exp = []
    if kind == "upd":
        pa = v
        if ((v - 1) & 255) <= 1:
            if pb != v:
                pb = v
                exp.append("changed")
            if all2:
                if act:
                    act = 0
                    if c6 & 16:
                        if c6 & 128:
                            exp.append("probe")
                            if probe != 2:
                                exp.append(("out", 0))
                        else:
                            exp.append(("out", 0))
                    exp.append(("event", 105))
            elif 1 in q:
                if not act:
                    act = 1
                    if c6 & 16:
                        exp.append(("out", 1))
                    exp += [("event", 104), ("tcb", 0)]
    elif kind == "out":
        if c6 & 128:
            if on:
                exp.append(("out", 1))
            elif not (c6 & 16) or all2:
                exp.append(("out", 0))
    else:
        if not (f[3] & 7):
            fld = (f[3] >> 3) & 15
            if 1 <= fld <= 4:
                b = int(fld != 2)
                if bit != b:
                    bit = b
                    exp += ["changed", ("event", int(bit == 0) + 196)]
    assert evs == exp, (kind, evs, exp)
    assert (g(mem, PA), g(mem, PB), g(mem, GP + 257), g(mem, BIT)) == (pa, pb, act, bit), kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
