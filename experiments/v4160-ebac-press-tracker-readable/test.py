import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000; ST = 0x20600000; BUF = 0x20700000; F8C = 0x2000bf8c
CALL = {0x81b0: 0, 0xe220: 3, 0x828c: 0, 0x167a6: 1, 0xbd5a: 1, 0x82a8: 2, 0x12a08: 0, 0xcc82: 0, 0xcc78: 1}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=5000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = A.get(pc, 0)
        if pc == 0x82a8:
            evs.append((pc, a[0], a[1]))
            for i, b in enumerate(A["frame"]):
                mem[a[2] + i] = b
        elif pc == 0x12a08:
            evs.append((pc, tuple(mem.get(a[0] + i, 0) for i in range(12))))
        else:
            evs.append((pc, *a[:CALL[pc]]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(58)
n = 0
kinds = set()
phases = set()
for _ in range(200000):
    mem = {}
    put(mem, GP + 84, CFG, 4)
    for i in range(12):
        mem[CFG + i] = random.randrange(256)
    mem[CFG + 8] = random.choice([0, 0x40, 0x20, 0x60, random.randrange(256)])
    for o in (264, 265, 266):
        mem[GP + o] = random.choice([0, 1, 0, 1, 2])
    mem[F8C] = random.choice([0, 1, 0x54])
    ids = [0, 5, 8, 58, 59, 60, 61, 62, 63, 255]
    st = [random.choice([0, 0, 1, 1, 2, 3]), random.choice([0, 1, 2, 254, 255]), random.choice(ids), random.randrange(256)]
    for i, b in enumerate(st):
        mem[ST + i] = b
    since = random.choice([0, 1000, 0xfffffff0])
    put(mem, ST + 4, since, 4)
    fr = [random.randrange(256) for _ in range(12)]
    fr[2] = random.choice([0, 9, fr[2]])
    buf = [random.randrange(256) for _ in range(3 + 255)]
    buf[2] = random.choice([0, 1, 5, 12, 255, random.randrange(256)])
    for i, b in enumerate(buf):
        mem[BUF + i] = b
    A = {0x81b0: (since + random.choice([0, 499, 500, 9000])) & M, 0x828c: random.choice([0, 1, 7]),
         0xcc82: random.choice([0, 1]), "frame": fr}
    kind = random.choice(["trk"] * 5 + ["store", "sum", "f264", "f266", "tgl"])
    kinds.add(kind)
    exp = []
    ret = None
    m0 = dict(mem)
    c8 = m0[CFG + 8]
    s264, s265, s266, f8c = (m0[GP + 264], m0[GP + 265], m0[GP + 266], m0[F8C])
    regs = {"sp": 0x30000000, "gp": GP, "ra": DONE}
    if kind == "trk":
        none = random.choice([0, 255])
        cur = random.choice(ids + [none, none, st[2], st[2]])
        regs.update(a0=cur, a1=none, a2=ST)
        entry = 0xebac
        late = ((A[0x81b0] - since) & M) > 499
        if st[0] == 0:
            if cur == none:
                if st[1]:
                    exp.append((0x81b0,))
                    if late:
                        if st[1] != 255:
                            exp.append((0xe220, st[2], st[1], 2)); phases.add(2)
                        st[1] = 0
            else:
                if ((cur - 58) & 255) <= 3 or (st[1] != 255 and (st[1] == 0 or st[2] == cur)):
                    st[1] = (st[1] + 1) & 255; st[2] = cur; st[0] = 1
                    exp.append((0xe220, cur, st[1], 0)); phases.add(0)
                else:
                    st[1] = 255
                exp.append((0x81b0,))
                since = A[0x81b0]
        elif st[0] == 1:
            if st[2] != cur:
                st[0] = 0
                exp.append((0xe220, st[2], st[1], 1)); phases.add(1)
            else:
                exp.append((0x81b0,))
                if late:
                    st[0] = 2
                    exp.append((0xe220, st[2], st[1], 3)); phases.add(3)
        elif st[0] == 2:
            if cur == none:
                exp.append((0xe220, st[2], st[1], 4)); phases.add(4)
                st[0] = st[1] = 0
    elif kind == "store":
        va, vb = random.choice([(1, 2), (0, 1), (3, 3)])
        v = random.choice([va, vb, 0, 5])
        ca, cb = 114, 115
        mem[ST] = random.choice([va, vb, 9])
        st[0] = mem[ST]
        regs.update(a0=ST, a1=v, a2=ca, a3=cb, a4=va, a5=vb)
        entry = 0xeca8
        ret = 0
        if v in (va, vb):
            exp.append((0x828c,))
            if not A[0x828c]:
                st[0] = v
            elif st[0] != v:
                st[0] = v
                exp.append((0x167a6, ca if v == va else cb))
                ret = A[0x828c]
    elif kind == "sum":
        skip = random.choice([0, 1, 4, 254, 255, 300, 0xffffffff])
        regs.update(a0=BUF, a1=skip)
        entry = 0xed00
        ret = (buf[0] + buf[1] + sum(buf[3 + i] for i in range(buf[2]) if i != skip)) & 255
    elif kind == "f264":
        v = random.choice([0, 1, 0, 1, 2])
        regs.update(a0=v)
        entry = 0xed36
        if (c8 & 64) and s264 != v:
            if (s264, v) in ((1, 0), (0, 1)):
                exp += [(0xbd5a, int(v != 0)), (0x82a8, 1, 9)]
                f = list(fr); f[3] = (f[3] & ~4 & 255) | ((v & 1) << 2)
                if f[2]:
                    exp.append((0x12a08, tuple(f)))
            s264 = v
    elif kind == "f266":
        v = random.choice([0, 1, 0, 1, 2])
        regs.update(a0=v)
        entry = 0xeda6
        if s266 != v:
            s266 = v
            if c8 & 32:
                if v:
                    exp.append((0xcc82,))
                    s265 = (A[0xcc82] ^ 1) & 255
                    if s265:
                        exp.append((0xcc78, 1))
                elif s265:
                    exp.append((0xcc78, 0))
    else:
        entry = 0xedf2
        f8c ^= 1
        f = list(fr); f[3] = (f[3] & ~4 & 255) | ((f8c & 1) << 2)
        exp += [(0x82a8, 1, 9), (0x12a08, tuple(f))]
    evs, r = drive(entry, regs, mem, A)
    assert evs == exp, (kind, evs, exp)
    if ret is not None:
        assert r["a0"] == ret, (kind, r["a0"], ret)
    assert [mem[ST + i] for i in range(4)] == st and g(mem, ST + 4, 4) == since, (kind, st)
    assert (mem[GP + 264], mem[GP + 265], mem[GP + 266], mem[F8C]) == (s264, s265, s266, f8c), kind
    assert all(mem[BUF + i] == b for i, b in enumerate(buf))
    n += 1
res = {"cases": n, "kinds": sorted(kinds), "dispatch_phases_seen": sorted(phases)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
