import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; R = 0x2000bf00; E = 0x2000befc
CALL = {0xa04a: "a04a", 0x9f7a: "f9f7a", 0xb664: "b664", 0xb67a: "b67a", 0x167a6: "event", 0xb6a8: "b6a8", 0xb6bc: "b6bc", 0x181ce: "r181ce", 0x9fb2: "f9fb2", 0x9fc8: "f9fc8",
        0xa658: "a658", 0xfe6a: "fe6a", 0xed36: "ed36", 0xa02e: "a02e", 0xe220: "e220", 0xd052: "probe", 0xebac: "finish"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def sx6(v): v &= 63; return v - 64 if v & 32 else v
def drive(pc, regs, mem, A):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=4000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "finish": evs.append((nm, a[0], a[1], a[2])); return evs, r
        if nm in ("b664", "b6a8", "probe"): evs.append(nm); ret = A[nm]
        elif nm == "e220": evs.append((nm, a[0], a[1], a[2]))
        elif nm in ("event", "f9f7a", "b67a", "b6bc", "r181ce", "f9fb2", "fe6a", "ed36"): evs.append((nm, a[0] if nm != "r181ce" else (a[0] - (1 << 32) if a[0] & 0x80000000 else a[0])))
        else: evs.append(nm)
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(35); n = 0; codes = set()
for _ in range(120000):
    mem = {GP+357: random.randrange(0, 12), GP+200: random.choice([0, 0, 0, 0, 7]), R: random.randrange(2), R+1: random.randrange(2)}
    for k in range(4): mem[E+k] = random.randrange(4)
    msg = 0x20700000; f = [random.randrange(256) for _ in range(12)]; f[3] = (f[3] & ~3 & 255) | 1
    for fld in random.sample([4, 5, 6, 7, 8, 9], random.randrange(0, 6)): f[fld] = random.choice([0, 0, f[fld] & 0x0f, f[fld] & 0xf0, 0x80, 0x40])
    if random.random() < .4: f[8] |= random.choice([0, 1, 4]); f[9] &= random.choice([255, 0xaf])
    for i, b in enumerate(f): mem[msg+i] = b
    A = {"b664": random.choice([0, 1]), "b6a8": random.choice([0, 1]), "probe": random.choice([0, 2, 2])}
    m0 = dict(mem); kv = g(m0, GP+357); pre = g(m0, GP+200); pa, pb = g(m0, R), g(m0, R+1); ex = [g(m0, E+k) for k in range(4)]
    evs, r = drive(0xb730, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, A)
    exp = []; s1 = pre; ev = lambda x: exp.append(x)
    if not s1:
        m3, m4 = f[3], f[4]
        if (m4 & 192) == 128: s1 = 4
        elif (m3 & 24) == 16: s1 = 2
        else:
            v5 = sx6(f[5])
            if v5:
                ev("a04a"); ev(("f9f7a", 0)); s1 = 3 if v5 < 0 else 1
                if not pa:
                    ev("b664")
                    if A["b664"]: ev(("b67a", 0)); ev(("event", 44 if v5 < 0 else 43))
            elif (m4 & 3) == 2: s1 = 12
            elif (m4 & 12) == 8: s1 = 10
            else:
                v6 = sx6(f[6])
                if v6:
                    if v6 < 0: ev("f9fc8")
                    if not pb:
                        ev("b6a8")
                        if A["b6a8"]: ev(("b6bc", 0)); ev(("event", 46 if v6 < 0 else 45))
                    s1 = 11 if v6 < 0 else 9
                    ev("b664")
                    if A["b664"]: ev(("r181ce", v6))
                else:
                    m7 = f[7]
                    if m7 & 64: s1 = 51
                    elif m7 & 128: s1 = 52
                    elif m7 & 16: s1 = 53
                    elif m7 & 32: s1 = 54
                    elif (m3 & 96) == 64: ev(("f9fb2", 0))
        tail = True; arg = (f[9] >> 4) & 1
        if ((kv - 7) & 255) <= 1:
            w = f[8] | f[9] << 8
            if w & 1280: ev("a658"); ev(("fe6a", 1))
            elif f[9] & 16: s1 = 8
            elif f[9] & 64: s1 = 14
            elif w & 64: ev("a02e")
        elif ((kv - 5) & 250) != 0:
            a = (f[8] >> 1) & 1
            if ex[2] != a:
                ex[2] = a
                if a: ev(("e220", 5, 2, 2))
            a = (f[8] >> 2) & 1
            if ex[3] != a:
                ex[3] = a
                if a: ev(("e220", 13, 2, 2))
            tail = False
        else:
            m8 = f[8]; arg = int((m8 & 192) == 128)
            if (f[6] & 192) == 128 or (m8 & 48) == 32: ev("a658"); ev(("fe6a", 1))
            elif (m8 & 192) == 128: s1 = 8
            elif (f[9] & 3) == 2: s1 = 14
            elif (f[9] & 12) == 8:
                s1 = 15; ev("probe")
                if A["probe"] != 2: ex[1] ^= 1
            elif (f[5] & 192) == 128: ev("a02e")
        if tail:
            ev(("ed36", arg)); a = (f[3] >> 5) & 3
            if ex[2] != a:
                ex[2] = a
                if a == 2: s1 = 5
            a = (f[4] >> 4) & 3
            if ex[3] != a:
                ex[3] = a
                if a == 2: s1 = 13
    exp.append(("finish", s1, 0, 0x2000bf04))
    assert evs == exp, (kv, [list(map(str, (a, b))) for a, b in zip(evs, exp) if a != b][:2], len(evs), len(exp))
    assert [g(mem, E+k) for k in range(4)] == ex
    codes.add(s1); n += 1
res = {"cases": n, "codes": sorted(codes)}
(here/"verification_k1.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
