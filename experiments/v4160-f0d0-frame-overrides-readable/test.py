import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000; S = 0x2000bf90; MSG = 0x20700000
CALL = {0xb254: 1, 0xde82: 1, 0x167a6: 1, 0xb520: 0, 0xe20c: 0, 0x17bc4: 1, 0xd052: 0, 0x12a08: 0}


def drive(pc, regs, mem, d052):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE:
            return evs
        if pc == 0x12a08:
            evs.append((pc, r["a0"], tuple(mem.get(r["a0"] + i, 0) for i in range(12))))
        else:
            evs.append((pc, *[r[x] for x in ("a0",)][:CALL[pc]]))
        regs = dict(r, a0=d052 if pc == 0xd052 else 0x7777)
        pc = r["ra"]


def bit(b, n, on):
    return (b & ~(1 << n) & 255) | ((on & 1) << n)


random.seed(60)
n = 0
kinds = set()
sent = 0
for _ in range(200000):
    mem = {}
    for j in range(4):
        mem[GP + 84 + j] = (CFG >> (8 * j)) & 255
    c0 = random.choice([0, 8, random.randrange(256)])
    mem[CFG] = c0
    quiet = random.random() < 0.35
    s = [0 if (quiet or random.random() < 0.6) else random.choice([1, 1, 2, 3, 0x81]) for _ in range(24)]
    s[3], s[4] = random.choice([(0, 0), (1, 1), (0, 1), (1, 0)])
    s[5] = random.choice([0, 1])
    s[23] = random.choice([0, 1])
    for i, b in enumerate(s):
        mem[S + i] = b
    f = [random.randrange(256) for _ in range(12)]
    for i, b in enumerate(f):
        mem[MSG + i] = b
    kind = random.choice(["nib", "bits", "apply", "apply", "apply"])
    kinds.add(kind)
    force = random.choice([0, 0, 0, 1])
    d052 = random.choice([2, 2, 0, 4])
    exp = []
    if kind == "nib":
        entry = 0xf0d0
        hi = f[4] >> 4
        if hi:
            on = int(hi in (1, 3, 4, 6, 7, 9, 11, 13, 14))
            if s[23] != on:
                s[23] = on
                if on:
                    exp += [(0xb254, 0), (0xde82, 100), (0x167a6, 93)]
                else:
                    if hi not in (10, 15):
                        exp.append((0xb520,))
                    exp.append((0x167a6, 92))
    elif kind == "bits":
        entry = 0xf14a
        b, c = f[3] & 1, (f[9] >> 5) & 1
        if s[5] != b:
            s[5] = b
            if not b:
                exp.append((0xe20c,))
            exp += [(0x17bc4, b), (0x167a6, 82 if b else 83)]
        if s[3] != c:
            s[3] = s[4] = c
    else:
        entry = 0xf1c2
        ch = True
        if s[13]: f[3] = bit(f[3], 3, s[14])
        elif s[7]: f[3] |= 8
        elif s[18]: f[3] = bit(f[3], 3, s[19])
        elif s[11]: f[3] |= 8
        else: ch = False
        took = False
        if s[15]:
            f[5] = bit(f[5], 7, s[16]); ch = True; took = True
        elif c0 & 8:
            exp.append((0xd052,))
            if d052 == 2:
                f[5] |= 0x80; ch = True; took = True
        if not took:
            if s[20]: f[5] = bit(f[5], 7, s[21]); ch = True
            elif s[12]: f[5] |= 0x80; ch = True
        if s[8]: f[10] = (f[10] & ~0x18 & 255) | 8; ch = True
        if s[10]: s[10] = 0; f[3] |= 0x20; ch = True
        if s[9]: s[9] = 0; f[6] |= 0x80; ch = True
        if s[2]: f[6] = (f[6] & ~3 & 255) | (s[2] & 3); s[2] = 0; ch = True
        if s[0]: s[0] = 0; f[6] = (f[6] & ~0x38 & 255) | 8; ch = True
        if s[4] != s[3]:
            exp.append((0xd052,))
            if d052 == 2:
                f[9] = bit(f[9], 5, s[4]); ch = True
        if s[1]:
            if s[1] == 2: exp.append((0xde82, 1000))
            f[5] = (f[5] & ~0xe & 255) | ((s[1] & 7) << 1); s[1] = 0; ch = True
        if s[6] and ((f[5] & 1) or (f[3] & 4) or (f[10] & 0x80)):
            f[5] &= 0xfe; f[3] &= 0xfb; f[10] &= 0x7f; ch = True
        if ch or force:
            exp.append((0x12a08, MSG, tuple(f)))
            sent += 1
    evs = drive(entry, {"a0": MSG, "a1": force, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, d052)
    assert evs == exp, (kind, evs, exp)
    assert [mem[S + i] for i in range(24)] == s and [mem[MSG + i] for i in range(12)] == f, kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds), "apply_sent": sent}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
