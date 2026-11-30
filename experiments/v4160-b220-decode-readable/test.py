import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; U = 0x2000beec; FILL = 0x4c000
CALL = {FILL: "fill", 0x9124: "timer", 0x90b0: "cancel", 0x9454: "pset", 0xf65c: "ga", 0xd3e8: "gb", 0x81b0: "now", 0x13c4e: "changed"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def drive(pc, regs, mem, ga, gb, now):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=2000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "ga": evs.append(nm); ret = ga
        elif nm == "gb": evs.append(nm); ret = gb
        elif nm == "now": evs.append(nm); ret = now
        elif nm == "timer": evs.append((nm, a[0], a[1], a[2], a[3]))
        elif nm in ("cancel", "pset"): evs.append((nm, a[0]))
        elif nm == "fill": evs.append((nm, a[0], a[1], a[2]))
        else: evs.append(nm)
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(31); n = 0; kinds = set()
for _ in range(60000):
    cfgp = 0x20500000; mem = {GP+84: cfgp & 255, GP+85: (cfgp >> 8) & 255, GP+86: (cfgp >> 16) & 255, GP+87: cfgp >> 24, 0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4}
    for i in range(100): mem[cfgp+i] = random.randrange(256)
    mem[cfgp+96] = random.choice([0, 0x40, 0x80, 0xc0, random.randrange(256)])
    put(mem, U+4, random.choice([0, 0, 12345]), 4); mem[U+8] = random.randrange(256)
    for off in (10, 12, 14): put(mem, U+off, random.getrandbits(16), 2)
    mem[GP+198] = random.randrange(256); mem[GP+199] = random.choice([0, 1, 3, 4, 5, 9]); mem[GP+352] = random.randrange(2)
    msg = 0x20700000; f = [random.randrange(256) for _ in range(12)]; f[3] = (f[3] & ~7 & 255) | random.choice([0, 4, 5, 1, 7])
    for i, b in enumerate(f): mem[msg+i] = b
    if random.random() < .4:   # force "no change" cases
        v = (f[6] >> 6) | (f[7] << 2) | ((f[8] & 1) << 10); put(mem, U+10, v, 2); mem[U+8] = f[8]
        put(mem, U+12, ((f[4] & 7) << 8) | f[3], 2); put(mem, U+14, ((f[8] & 3) << 8) | f[7], 2)
    kind = random.choice(["step", "clr", "cb", "arm", "seq", "byte", "pair", "g6", "g4", "ga", "g8"]); kinds.add(kind)
    ga, gb, now = random.choice([0, 0, 1]), random.choice([0, 0, 1]), random.randrange(0, 1 << 31)
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; m0 = dict(mem)
    c96 = g(m0, cfgp+96); dl = g(m0, U+4, 4); b4, w6, w8, wa = g(m0, U+8), g(m0, U+10, 2), g(m0, U+12, 2), g(m0, U+14, 2); step, seq, s4 = g(m0, GP+198), g(m0, GP+199), g(m0, GP+352); exp = []
    entry = {"step": 0xb220, "clr": 0xb242, "cb": 0xb254, "arm": 0xb29a, "seq": 0xb2fe, "byte": 0xb372, "pair": 0xb390, "g6": 0xb3da, "g4": 0xb3e4, "ga": 0xb3ee, "g8": 0xb3f8}[kind]
    evs, r = drive(entry, dict(base, a0=msg), mem, ga, gb, now)
    if kind == "step": step = 0x80 | (((step & 127) + 1) % 3); exp = [("pset", 1)]
    elif kind == "clr": exp = [("fill", GP+196, 0, 3)]
    elif kind == "cb":
        if (c96 & 192) and dl: dl = 0; exp = [("cancel", 0xb254), ("cancel", 0xb29a)]
    elif kind == "arm":
        exp = ["ga"]
        if not ga:
            exp.append("gb")
            if not gb:
                iv = [0, 1, 5, 10][c96 >> 6] * 60000; exp += ["now", ("timer", 0xb254, 0, iv, 0)]; dl = (now + iv) & M
    elif kind == "seq":
        k = f[3] & 7; s4 = int(seq == 4); dec = False
        if k == 0:
            if seq == 4: seq = 0
            else: dec = True
        elif k == 5:
            if seq != 4: seq = (seq + 1) & 255
        elif k == 4 and seq == 4: dec = True
        if dec:
            v = (f[6] >> 6) | (f[7] << 2) | ((f[8] & 1) << 10)
            if w6 != v: w6 = v; exp = ["changed"]
    elif kind == "byte":
        if b4 != f[8]: b4 = f[8]; exp = ["changed"]
    elif kind == "pair":
        a_, b_ = ((f[4] & 7) << 8) | f[3], ((f[8] & 3) << 8) | f[7]
        if not (w8 == a_ and wa == b_): w8, wa = a_, b_; exp = ["changed"]
    else:
        assert r["a0"] == {"g6": w6, "g4": b4, "ga": wa, "g8": w8}[kind]
    assert evs == exp, (kind, evs, exp)
    assert (g(mem, U+4, 4), g(mem, U+8), g(mem, U+10, 2), g(mem, U+12, 2), g(mem, U+14, 2), g(mem, GP+198), g(mem, GP+199), g(mem, GP+352)) == (dl, b4, w6, w8, wa, step, seq, s4), kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
