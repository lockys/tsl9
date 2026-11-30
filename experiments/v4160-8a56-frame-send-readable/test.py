import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; T = (0x8ad6 + 0x20002000 + 1718) & M
Q, N, DONE = 0x4c000, 0x4d000, 0xdead
random.seed(9); n = 0; sent = 0
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
for _ in range(4000):
    mem = {}; dp = 0x20300000
    id0, id1 = random.choice([0x11, 0x22, 0xFFFE, random.getrandbits(16)]), random.choice([0x11, 0x22, 0xFFFE, random.getrandbits(16)])
    put(mem, GP+150, id0, 2); put(mem, GP+154, id1, 2); put(mem, 0x4013c, Q, 4); put(mem, 0x40050, N, 4)
    mem[GP+148] = random.randrange(256); mem[GP+152] = random.randrange(256)
    ident = random.choice([0x11, 0x22, 0xFFFE, id0, id1, 0x33])
    cmd = random.getrandbits(32) if random.random() < .1 else random.randrange(256)
    ln = random.choice([0, 1, 7, random.randrange(0, 80), 1039, 1040])
    data = [random.randrange(256) for _ in range(ln)]
    for i, b in enumerate(data): mem[dp+i] = b
    for i in range(2*1062+16): mem[T+i-0] = 0xAA
    qans = {0: random.choice([0, 1, 1]), 1: random.choice([0, 1, 1])}
    regs = {"a0": ident, "a1": cmd, "a2": dp, "a3": ln, "gp": GP, "sp": 0x30000000, "ra": DONE}
    calls = []; pc = 0x8a56; qi = 0
    while True:
        pc, r, _ = run(pc, regs, mem, stops={Q, N, DONE}, limit=20000)
        if pc == DONE: break
        if pc == Q:
            assert r["a0"] == ident and r["a1"] == GP+128
            calls.append(("q", len(calls))); ans = qans[len([c for c in calls if c[0] == "q"])-1]; regs = dict(r, a0=ans); pc = r["ra"]; continue
        calls.append(("n", r["a0"], r["a1"])); break
    # model
    slot = None; qidx = 0; qcount = 0
    def ask():
        global qcount
        a = qans[qcount]; qcount += 1; return a
    if ln <= 1039:
        if id0 == ident and ident != 0xFFFE and ask() == 1: slot = 0
        elif id1 == ident and ident != 0xFFFE and ask() == 1: slot = 1
    nq = len([c for c in calls if c[0] == "q"])
    assert nq == qcount, (nq, qcount)
    if slot is None:
        assert calls and all(c[0] == "q" for c in calls) or not calls
        assert all(mem.get(T+i, 0xAA) == 0xAA for i in range(2*1062+16)), "wrote w/o slot"
    else:
        base = (0x8ad6 + 0x20002000 + 1718) & M       # a3 in the original
        f = base + slot*1062 + 6
        exp = [0x55, 0x7f, cmd & 0xff, ln >> 8, ln & 0xff] + data
        ck = (cmd + (ln >> 8) + (ln & 0xff) + sum(data)) & 0xff
        got = [mem[f+i] for i in range(5+ln)]
        assert got == exp and mem[f+5+ln] == ck, (got[:6], exp[:6])
        r0 = base + slot*1062
        assert mem[r0+2] | mem[r0+3] << 8 == ln + 6 and mem[r0+4] == 0 and mem[r0+5] == 0
        assert calls[-1] == ("n", mem[GP+148+4*slot], 1)
        sent += 1
    n += 1
res = {"cases": n, "frames_built": sent}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
