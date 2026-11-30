import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFD8, BFDA, C010, C028 = 0x2000bfd8, 0x2000bfda, 0x2000c010, 0x2000c028
F = 0x20920000; VAL = 0x20922000
REG, TLV, MEMSET, SEND, NOW, STORE = 0x11266, 0x10ce0, 0x8520, 0x13e98, 0x81b0, 0x114e2
P72, P76, P60 = 0xe048, 0xe04c, 0xe03c
PADDR = {PROV + 72: P72, PROV + 76: P76, PROV + 60: P60}
STOPS = set(PADDR.values()) | {REG, TLV, MEMSET, SEND, NOW, STORE}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sr(x):
    return ("sp", x - SP) if SP - 0x20 <= x <= SP + 0x100 else x


def drive(pc, regs, mem, tlvseq, p60seq, nowval):
    evs = []
    it_t = iter(tlvseq); it_p = iter(p60seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=4000)
        if pc == DONE:
            return evs
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0
        if pc == REG: evs.append(("register", a[0], a[1]))
        elif pc == TLV:
            rc, ln = next(it_t)
            put(mem, a[2], VAL, 4); mem[a[3]] = ln
            evs.append(("tlv", a[1])); ret = rc
        elif pc == MEMSET: evs.append(("memset", sr(a[0]), a[1], a[2]))
        elif pc == P72: evs.append(("fill", sr(a[0]), a[1], a[2]))
        elif pc == P76: evs.append(("copy", sr(a[0]), sr(a[1]), a[2]))
        elif pc == P60: evs.append(("p60", a[0], a[1], a[2])); ret = next(it_p)
        elif pc == SEND: evs.append(("send", a[0], a[3], sr(a[2]), tuple(mem.get(a[2] + i, 0) for i in range(4))))
        elif pc == NOW: evs.append(("now",)); ret = nowval
        else: evs.append(("store", a[0], a[1], a[2]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


def cmt4(v):
    return (v[0] == 67 and v[1] == 77 and v[2] == 84 and v[3] == 52
            and (v[4] == 53 or ((v[4] - 75) & 0xf7) == 0) and (v[5] == 51 or v[5] == 48) and v[7] == 45)


def teok(v):
    return v[0] == 84 and v[1] == 69 and v[4] == 191 and v[5] == 170


random.seed(74)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, SP + 76, DONE, 4)        # epilogue restores ra from sp+76 (prologue is above 0x11570)
    gate = random.choice([0, 1, 1])
    mem[BFD8] = gate
    put(mem, BFDA, random.randrange(65536), 2)
    last = random.choice([0, 1000, 500000])
    put(mem, GP + 336, last, 4)
    for i in range(12):
        mem[F + i] = random.randrange(256)
    mem[F + 3] = random.choice([3, 0, 5])
    # VAL payload
    vb = [random.randrange(256) for _ in range(24)]
    if random.random() < 0.5:
        vb[0:8] = [67, 77, 84, 52, random.choice([53, 75, 83]), random.choice([51, 48]), random.randrange(256), 45]
        for k in range(8, 12):
            vb[k] = random.choice([48 + random.randrange(10), random.randrange(256)])
    if random.random() < 0.4:
        vb[0:6] = [84, 69, vb[2], vb[3], 191, 170]
    for i, b in enumerate(vb):
        mem[VAL + i] = b
    v = [mem[VAL + i] for i in range(24)]
    tlvseq = [(random.choice([0, 0, 1]), random.choice([9, 15, 22, 5, 30])) for _ in range(3)]
    p60seq = [random.choice([0, 0, 1]) for _ in range(2)]
    nowval = (last + random.choice([0, 200, 349, 350, 5000])) & M
    regs = {"a0": F, "s0": F, "sp": SP, "gp": GP, "ra": DONE}
    exp = []
    idv = 0
    tit = iter(tlvseq); pit = iter(p60seq)
    exp.append(("register", mem[F + 4], F + 5))
    # status block
    if gate and mem[F + 3] != 3:
        exp.append(("tlv", 9)); rc, ln = next(tit)
        if rc == 0:
            paths.add("status")
            buf = SP + 12
            exp.append(("memset", ("sp", 12), 0, 34))
            exp.append(("fill", ("sp", 12), 0, 34))
            exp.append(("copy", ("sp", 16), F + 5, 6))
            nn = 23 if ln > 22 else ln
            exp.append(("copy", ("sp", 22), VAL, nn))
            exp.append(("send", g(mem, BFDA, 2), 34, ("sp", 12), (3, gate, mem[F + 11], mem[F + 4])))
    # CMT4 block
    exp.append(("tlv", 9)); rc, ln = next(tit)
    if rc == 0 and ln == 22 and cmt4(v):
        paths.add("cmt4")
        num = 0; variant = 0
        exp.append(("p60", C010, VAL, 22))
        if next(pit) == 0:
            exp.append(("copy", C010, VAL, 22))
            idv = (mem[F + 5] << 24) | (mem[F + 6] << 16) | (mem[F + 7] << 8) | v[6]
            for i in range(8, 12):
                c = v[i]
                if (c - 48) & 0xff <= 9:
                    num = (num * 10 + (c - 48)) & 0xffff
            variant = int(v[4] == 83)
        exp.append(("store", idv, num, variant))
    # TE block
    exp.append(("tlv", 255)); rc, ln = next(tit)
    if rc == 0 and ln == 15 and teok(v):
        paths.add("te")
        exp.append(("now",))
        if ((nowval - last) & M) > 349:
            exp.append(("p60", C028, VAL, 15))
            if next(pit) == 0:
                exp.append(("copy", C028, VAL, 15))
                idv = (mem[F + 5] << 24) | (mem[F + 6] << 16) | (mem[F + 7] << 8) | v[3]
        last = nowval
        exp.append(("store", idv, 0, 0))
    evs = drive(F if False else 0x11570, regs, mem, tlvseq, p60seq, nowval)
    assert evs == exp, (gate, [e for e in evs], [e for e in exp])
    assert g(mem, GP + 336, 4) == last
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
