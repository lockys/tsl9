import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; Q = 0x2000bf2a; PRESET = 0x2000bed5; FILL = 0x4c000
CALL = {0xb6f4: "out", 0xa658: "a658", 0xfe6a: "fe6a", FILL: "fill", 0xebac: "ebac"}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE:
            return evs, r
        nm = CALL[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        if nm in ("out", "fe6a"):
            evs.append((nm, a[0]))
        elif nm in ("fill", "ebac"):
            evs.append((nm, a[0], a[1], a[2]))
        else:
            evs.append(nm)
        regs = dict(r, a0=0)
        pc = r["ra"]


def model(r, kind, x, y, st, exp):
    # st = [BF2B, BF2C]
    def to_cdbc():
        if st[0]:
            if ((st[0] - 4) & 251) != 0:
                st[1] = 4
            else:
                st[1] = 4
                exp.append("a658")
                exp.append(("fe6a", 1))

    def tail(s0):
        if s0:
            exp.append("a658")
            exp.append(("fe6a", 1))

    if kind > 10 or not ((1630 >> kind) & 1):
        s0 = x
        if y == 1:
            if r == y:
                if not s0:
                    return
                exp.append(("out", 7)); tail(s0); return
            if r == 2:
                if s0:
                    return
                s0 = 1; exp.append(("out", 6)); tail(s0); return
            if not s0:
                s0 = 1; exp.append(("out", 6)); tail(s0); return
            exp.append(("out", 7)); tail(s0); return
        if y == 0:
            if r == 1:
                exp.append(("out", 6)); return
            if r != 2:
                return
            exp.append(("out", 7)); return
        if y == 2:
            if r == 1:
                exp.append(("out", 6)); return
            if r == y:
                exp.append(("out", 7)); return
            if not s0:
                s0 = 1; exp.append(("out", 6)); tail(s0); return
            exp.append(("out", 7)); tail(s0); return
        return
    st[0] = 0
    s0 = x
    if y == 1:
        if r == y:
            if s0:
                st[0] = 4
        elif r == 2:
            if not s0:
                st[0] = 8
        else:
            st[0] = 4 if s0 else 8
    elif y == 0:
        if r == 1:
            st[0] = 6
        elif r == 2:
            st[0] = 2
    elif y == 2:
        if r == 1:
            st[0] = 4 if s0 else 6
        elif r != y:
            st[0] = 4 if s0 else 8
        else:
            st[0] = 2 if s0 else 8
    else:
        pass
    to_cdbc()


random.seed(44)
n = 0
kinds = set()
for _ in range(80000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    mem[GP + 357] = random.randrange(0, 13)
    mem[PRESET] = random.choice([0, 1, 2, 3])
    for k in range(3):
        mem[Q + k] = random.choice([0, 1, 2, 4, 6, 8, random.randrange(256)])
    msg = 0x20700000
    f = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(f):
        mem[msg + i] = b
    kind = random.choice(["pick"] * 6 + ["q", "clr", "rep"])
    kinds.add(kind)
    entry = {"pick": 0xcd6a, "q": 0xce88, "clr": 0xceaa, "rep": 0xcec0}[kind]
    x = random.choice([0, 1, 5])
    y = random.choice([0, 1, 2, 3])
    m0 = dict(mem)
    st = [g(m0, Q + 1), g(m0, Q + 2)]
    qv = g(m0, Q)
    kv = g(m0, GP + 357)
    evs, r = drive(entry, {"a0": msg if kind == "rep" else x, "a1": y, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem)
    exp = []
    if kind == "pick":
        model(g(m0, PRESET), kv, x, y, st, exp)
    elif kind == "q":
        if ((kv - 1) & 255) > 3:
            exp.append(("out", 16))
        else:
            qv = 1
    elif kind == "clr":
        exp.append(("fill", 0x2000bf24, 0, 20))
    else:
        exp.append(("ebac", 57 + ((f[4] >> 4) & 7), 57, 0x2000bf3c))
    assert evs == exp, (kind, kv, x, y, evs, exp)
    assert [g(mem, Q + k) for k in range(3)] == [qv, st[0], st[1]], kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
