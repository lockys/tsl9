import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; LB, TG = 0x2000befc, 0x2000befd
CALL = {0xd53c: "d53c", 0xeca8: "upd", 0xeda6: "eda6", 0xd052: "probe", 0xebac: "tail"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def drive(pc, regs, mem, probe):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4", "a5")]; ret = 0
        if nm == "upd": evs.append((nm, a[0], a[1], a[2], a[3], a[4], a[5]))
        elif nm == "probe": evs.append(nm); ret = probe
        elif nm == "eda6": evs.append((nm, a[0]))
        elif nm == "tail":
            evs.append(("tail", a[0], a[1], a[2])); return evs, r
        else: evs.append(nm)
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(34); n = 0; codes = set()
for _ in range(80000):
    mem = {GP+357: random.randrange(0, 12), LB: random.randrange(2), TG: random.randrange(2), GP+200: random.randrange(256)}
    msg = 0x20700000; f = [random.randrange(256) for _ in range(12)]
    f[3] = (f[3] & ~3 & 255)                                   # k == 0 half only
    if random.random() < .5: f[7] = f[8] = 0
    if random.random() < .3: f[3] &= ~12 & 255
    if random.random() < .3: f[9] = (f[9] & 63) | random.choice([0, 64, 128, 192])
    for i, b in enumerate(f): mem[msg+i] = b
    probe = random.choice([2, 2, 1, 0]); m0 = dict(mem); kv = g(m0, GP+357)
    evs, r = drive(0xb730, {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem, probe)
    exp = []; lb, tg = g(m0, LB), g(m0, TG)
    bit = (f[3] >> 4) & 1
    if lb != bit: lb = bit; exp.append("d53c")
    exp.append(("upd", GP+201, f[9] & 3, 118, 119, 2, 1)); exp.append(("upd", GP+202, (f[9] >> 4) & 3, 132, 133, 2, 1))
    exp.append(("upd", GP+203, f[10] >> 6, 134, 135, 2, 1)); exp.append(("upd", GP+204, (f[9] >> 2) & 3, 126, 127, 2, 1))
    t, c9, c10 = f[10] & 3, f[9] & 192, f[10] & 12
    sel = (1 if c10 == 4 else 2 if c10 == 8 else 0) if (t == 1 and c9 == 64) else 2 if t == 2 else 2 if (c9 == 128 or c10 == 8) else 0
    exp.append(("upd", GP+205, sel, 130, 131, 2, 1)); exp.append(("eda6", (f[3] >> 2) & 1))
    code = 0
    if f[3] & 8: code = 55
    elif f[3] & 4: code = 56
    else:
        a, c = f[7], f[8]
        for cond, v in ((a & 3, 19), (a & 12, 20), (c & 3, 21), (c & 12, 22), (a & 48, 23), (a & 192, 24), (c & 48, 25), (c & 192, 26)):
            if cond: code = v; break
    if ((kv - 7) & 255) <= 1:
        if (f[6] & 192) == 128:
            exp.append("probe")
            if probe != 2: tg ^= 1
            code = 15
    else:
        p, q, s = f[4], f[5], f[6]
        for cond, v in (((p & 3) == 2, 35), ((p & 12) == 8, 36), ((p & 48) == 32, 37), ((p & 192) == 128, 38), ((q & 3) == 2, 39), ((q & 12) == 8, 40), ((q & 48) == 32, 41), ((q & 192) == 128, 42), ((s & 192) == 128, 27), ((s & 48) == 32, 28), ((s & 12) == 8, 29), ((s & 3) == 2, 30)):
            if cond: code = v; break
    if evs and evs[-1][0] == "tail": evs = evs[:-1]
    assert evs == exp, (evs, exp)
    assert g(mem, GP+200) == code and g(mem, LB) == lb and g(mem, TG) == tg, (g(mem, GP+200), code)
    codes.add(code); n += 1
res = {"cases": n, "codes": sorted(codes)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
