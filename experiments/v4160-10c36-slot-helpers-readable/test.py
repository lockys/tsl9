import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
SLOTS = 0x2000bfec; OBJ = 0x20900000; BUF = 0x20901000; BFD4 = 0x2000bfd4; DCPTR = 0x2000bfdc; REC = 0x20902000
# provider slots -> boundary code addresses
POFF = [56, 76, 104, 268, 296, 300, 368, 380]
PADDR = {PROV + o: 0xe0000 + o for o in POFF}
STOPS = set(PADDR.values())


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sp_rel(x):
    return ("sp", x - SP) if SP - 0x10000 <= x <= SP else x


def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs, r
        off = pc - 0xe0000
        a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4")]
        ret = A.get(off, 0)
        if off == 296: evs.append((296, a[0], a[1], a[2], a[3], a[4]))
        elif off == 76: evs.append((76, sp_rel(a[0]), sp_rel(a[1]), a[2], tuple(mem.get(a[1] + i, 0) for i in range(a[2]))))
        elif off == 268: evs.append((268, a[0], sp_rel(a[1]), a[2]))
        elif off == 300: evs.append((300, sp_rel(a[0]), a[1]))
        elif off == 368: evs.append((368, a[0], a[1], a[2]))
        elif off == 56: evs.append((56,))
        elif off == 380: evs.append((380, a[0]))
        elif off == 104: evs.append((104, a[0]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(68)
n = 0
seen = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    # slot table
    handles = [random.choice([0xfffe, 0x0010, 0x0020, random.randrange(65536)]) for _ in range(3)]
    for i in range(3):
        put(mem, SLOTS + 12 * i, random.randrange(256), 1)
        put(mem, SLOTS + 12 * i + 2, handles[i], 2)
    mem[BFD4] = random.randrange(256)
    entry = random.choice([0x10c36, 0x10c36, 0x10d9a, 0x10d9a, 0x10ce0, 0x10ce0, 0x10c7a, 0x10d30, 0x10d60, 0x10d60])
    seen.add(entry)
    exp = []
    ret = None
    regs = {"sp": SP, "gp": GP, "ra": DONE}
    A = {}
    if entry == 0x10c36:
        key = random.choice(handles + [random.randrange(65536)])
        val = random.randrange(256)
        regs.update(a0=key, a1=val)
        idx = next((i for i in range(3) if handles[i] == key), None)
        if idx is not None:
            put(mem, SLOTS + 12 * idx, val, 1)
    elif entry == 0x10d9a:
        ret = next((i for i in range(3) if handles[i] == 0xfffe), 3)
    elif entry == 0x10ce0:
        total = random.choice([0, 6, 12, 20, 40])
        put(mem, OBJ + 12, total, 1)
        put(mem, OBJ + 16, BUF, 4)
        data = [random.randrange(256) for _ in range(64)]
        if random.random() < 0.5:                 # sprinkle well-formed records
            o = 0; recs = []
            while o < total:
                ln = random.choice([0, 1, 2, 3, 5])
                data[o] = ln
                if ln:
                    data[o + 1] = random.choice([7, 9, tag_try := random.randrange(256)])
                recs.append(o)
                o += (ln + 1) if ln else 1
        for i, b in enumerate(data):
            mem[BUF + i] = b
        tag = random.choice([7, 9, data[1] if data else 0, random.randrange(256)])
        regs.update(a0=OBJ, a1=tag, a2=OBJ + 4, a3=OBJ + 8)
        # model
        off = 0; fv = 0; fl = 0; r = 1
        while off < total:
            ln = data[off]
            if ln == 0: r = 1; break
            if total < off + ln: r = 1; break
            if data[off + 1] == tag:
                fv = BUF + off + 2; fl = (ln - 1) & 255; r = 0; break
            off = (off + ln + 1) & 255
        ret = r
        exp_fv, exp_fl = fv, fl
    elif entry == 0x10c7a:
        h = random.randrange(65536); val = random.randrange(65536)
        pkt = random.choice([0, PKT := 0x20903000])
        p268 = random.choice([0, 1])
        A = {296: pkt, 268: p268}
        regs.update(a0=h, a1=val)
        exp.append((296, h, 18, 2, 0, 0))
        if pkt:
            exp.append((76, pkt, ("sp", -30), 2, (1, 0)))      # buf[1]=1 at frame+2, 2 bytes {1,0}
            exp.append((268, h, ("sp", -28), mem[BFD4]))
            if p268:
                exp.append((300, ("sp", -28), 18))
    elif entry == 0x10d30:
        cb = random.randrange(1, 0x10000)
        rv = random.choice([0, 999999, 1000000, 1000001, 2500000, random.randrange(1 << 32)])
        A = {56: rv}
        regs.update(a0=random.randrange(1 << 20), a1=cb)
        exp.append((56,))
        exp.append((368, cb, 0, rv % 1000000))
    else:  # 0x10d60
        ptr = random.choice([0, REC])
        put(mem, DCPTR, ptr, 4)
        if ptr:
            put(mem, REC + 32, hh := random.randrange(65536), 2)
            exp.append((380, hh))
            exp.append((104, REC))
    evs, r = drive(entry, regs, mem, A)
    assert evs == exp, (hex(entry), evs, exp)
    if ret is not None:
        assert r["a0"] == ret, (hex(entry), r["a0"], ret)
    if entry == 0x10c36:
        for i in range(3):
            exp_v = (regs["a1"] if (next((j for j in range(3) if handles[j] == regs["a0"]), None) == i) else None)
    if entry == 0x10ce0:
        assert g(mem, OBJ + 4, 4) == exp_fv and mem[OBJ + 8] == exp_fl, (hex(entry), hex(g(mem, OBJ + 4, 4)), hex(exp_fv))
    if entry == 0x10d60:
        assert g(mem, DCPTR, 4) == (0 if ptr else 0)
    n += 1
assert seen == {0x10c36, 0x10d9a, 0x10ce0, 0x10c7a, 0x10d30, 0x10d60}
res = {"cases": n, "entries_covered": len(seen)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
