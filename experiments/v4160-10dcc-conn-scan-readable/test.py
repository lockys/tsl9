import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TBL1 = 0x20904000; TBL2 = 0x20905000
BFE0, BFE1, BFD4 = 0x2000bfe0, 0x2000bfe1, 0x2000bfd4
BFEC, BE8A, BE88 = 0x2000bfec, 0x2000bfda, 0x2000bfd8
P64, P88, S13E98 = 0xe0040, 0xe0058, 0x13e98
PADDR = {PROV + 64: P64, PROV + 88: P88}
STOPS = {P64, P88, S13E98}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sp_rel(x):
    return ("sp", x - SP) if SP - 0x100 <= x <= SP else x


def drive(pc, regs, mem, p64seq):
    evs = []
    it = iter(p64seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4")]
        ret = 0
        if pc == P64:
            evs.append(("p64", a[0] - TBL2, a[1], a[2]))
            ret = next(it)
        elif pc == P88:
            evs.append(("p88", a[0], a[1], a[2]))
        else:
            evs.append(("send", a[0], a[1], sp_rel(a[2]), a[3], a[4], tuple(mem.get(a[2] + i, 0) for i in range(4))))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(69)
n = 0
seen = set()
emitted = 0
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 88, TBL1, 4)
    put(mem, GP + 92, TBL2, 4)
    busy = random.choice([0, 0, 1])
    mem[BFE0] = busy
    mem[BFE1] = random.choice([0, 1])
    mem[BFD4] = random.randrange(256)
    # table1: 42 x 6 bytes, 32-bit field at +2
    t1nonzero = random.random() < 0.4
    for i in range(42):
        v = 0
        put(mem, TBL1 + 6 * i, random.randrange(65536), 2)
        if t1nonzero and random.random() < 0.1:
            v = random.randrange(1, 1 << 32)
        put(mem, TBL1 + 6 * i + 2, v, 4)
    # free slot handles
    handles = [random.choice([0xfffe, random.randrange(65535)]) for _ in range(3)]
    for i, h in enumerate(handles):
        put(mem, BFEC + 12 * i + 2, h, 2)
    # table2 content (provider p64 result is modelled, not derived from memory)
    for i in range(TBL2 if False else 0):
        pass
    p64seq = [random.choice([0, 1, 1]) for _ in range(3)]
    dest = random.randrange(65536)
    put(mem, BE8A, dest, 2)
    mem[BE88] = random.choice([0, 1])
    tag = random.randrange(256)
    entry = random.choice([0x10dcc, 0x10dcc, 0x10e82])
    seen.add(entry)
    exp = []
    if entry == 0x10dcc:
        regs = {"sp": SP, "gp": GP, "ra": DONE}
        table_nonzero = False
        emit = False
        if not busy:
            for i in range(42):
                if g(mem, TBL1 + 6 * i + 2, 4):
                    table_nonzero = True
                    break
            if not table_nonzero:
                free = next((i for i in range(3) if handles[i] == 0xfffe), 3)
                if free <= 2:
                    for j in range(3):
                        exp.append(("p64", ("sp", TBL2 + 43 * j + 3 - SP) if False else (43 * j + 3), 0, 6))
                        if p64seq[j] == 0:
                            emit = True
                            break
        if busy or table_nonzero:
            emit = True
        if emit:
            exp.append(("p88", mem[BFD4], 2, 16))
            emitted += 1
    else:
        regs = {"a0": tag, "sp": SP, "gp": GP, "ra": DONE}
        exp.append(("send", dest, 240, ("sp", -20), 3, 6, (6, 0, tag, 0)))
    evs, r = drive(entry, regs, mem, p64seq)
    # p64 arg normalisation: recorded a0-TBL2 for TBL2 ptrs
    norm = []
    for ev in evs:
        if ev[0] == "p64":
            norm.append(("p64", ev[1], ev[2], ev[3]))
        else:
            norm.append(ev)
    assert norm == exp, (hex(entry), norm, exp)
    if entry == 0x10e82:
        assert mem[BE88] == 0
    else:
        assert mem[BFE1] == 0
    n += 1
assert seen == {0x10dcc, 0x10e82}
res = {"cases": n, "entries_covered": len(seen), "requests_emitted": emitted}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
