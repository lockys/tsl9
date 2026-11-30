import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; T = 0x2000bee0; COPY = 0x4c000
CALL = {0x81b0: "now", 0xed00: "crc", 0x12a08: "send", 0xaa2e: "pulse", 0x17320: "rf", 0x167a6: "event", 0xab08: "track", 0xab7c: "set8", 0x13c4e: "changed", 0xad48: "mode_set", 0x1069e: "pre", 0x820c: "r820c", COPY: "copy"}
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def rb(m, a, n): return [m.get(a+j, 0) for j in range(n)]
def drive(pc, regs, mem, A):
    evs = []; nows = list(A["now"])
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=4000)
        if pc == DONE: return evs, r
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4")]; ret = 0
        if nm == "now": evs.append(nm); ret = nows.pop(0)
        elif nm == "copy":
            data = rb(mem, a[1], a[2])
            for j, b in enumerate(data): mem[a[0]+j] = b
            evs.append(("copy", a[1], a[2]))
        elif nm == "crc": evs.append((nm, tuple(rb(mem, a[0], a[1])), a[1])); ret = A["crc"]
        elif nm == "send": evs.append((nm, tuple(rb(mem, a[0], 12))))
        elif nm == "track": evs.append((nm, a[0], a[1], a[2], a[3], a[4]))
        elif nm == "set8": evs.append((nm, a[0])); ret = A["set8"]
        elif nm == "pre": evs.append(nm); ret = A["pre"]
        elif nm in ("event", "mode_set", "r820c"): evs.append((nm, a[0]))
        else: evs.append(nm)
        regs = dict(r, a0=ret); pc = r["ra"]
random.seed(29); n = 0; paths = set(); sent = 0
for _ in range(60000):
    cfgp = 0x20500000; mem = {GP+84: cfgp & 255, GP+85: (cfgp >> 8) & 255, GP+86: (cfgp >> 16) & 255, GP+87: cfgp >> 24}
    for i in range(8): mem[cfgp+i] = random.randrange(256)
    mem[GP+364] = random.choice([0, 1, 1]); put(mem, 0x4004c, COPY, 4)
    for k in range(12): mem[T+k] = random.choice([0, 0, 1, 2, 3, random.randrange(256)])
    mem[T] = random.choice([0, 1]); mem[T+1] = random.choice([0, 1]); mem[T+11] = random.choice([0, 0, 2, 5])
    put(mem, GP+184, random.choice([0, 0, 100, 5000]), 4); mem[GP+188] = random.choice([0, 0, 1, 6]); mem[GP+189] = random.randrange(256)
    msg = 0x20700000; f = [random.randrange(256) for _ in range(12)]
    if random.random() < .7: f[0], f[1], f[11] = 921 & 255, 921 >> 8, 1
    if random.random() < .7: f[8] = (f[8] & ~60 & 255) | (16 if random.random() < .6 else random.randrange(16) << 2)
    for i, b in enumerate(f): mem[msg+i] = b
    kind = random.choice(["h"] * 6 + ["w1", "w2"])
    A = {"now": [random.choice([0, 100, 5000, 20000, 6000, 17000]) for _ in range(4)], "crc": random.randrange(256), "set8": random.choice([0, 1]), "pre": random.choice([0, 1])}
    m0 = dict(mem); t = {k: g(m0, T+k) for k in range(12)}; since = g(m0, GP+184, 4); burst, bval = g(m0, GP+188), g(m0, GP+189); lvl = (g(m0, cfgp+5) & 3) + 1; gate = g(m0, GP+364)
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE, "a0": msg}; entry = {"h": 0xae0e, "w1": 0xb036, "w2": 0xb05c}[kind]
    evs, r = drive(entry, dict(base), mem, A)
    exp = []; nowq = list(A["now"])
    def now(): exp.append("now"); return nowq.pop(0)
    def handler():
        global since, burst, bval
        t[0] = 1; s1 = 0; sel = f[3] & 15
        if t[9] != sel: t[9] = sel; exp.append(("mode_set", int(((sel - 3) & M) < 4))); s1 = 1
        if (f[0] | f[1] << 8) == 921 and f[11] == 1:
            exp.append(("copy", msg, 12)); c = list(f); s2 = t[1]
            if not s2:
                if since: since = 0
            else:
                if not since: since = now()
                s2 = 0
                if (c[8] & 60) == 16 and (lvl & 2):
                    gg = gate
                    if gg and ((now() - since) & M) <= 11999: c[8] = (c[8] & ~60 & 255) | 4; s2 = gg
            if t[11]: burst = 6; bval = (t[11] + 3) & 255; t[11] = 0
            if burst: burst -= 1; c[8] = (c[8] & ~60 & 255) | ((bval & 15) << 2); send = True
            else: send = bool(s2)
            if send:
                c[9] = (c[9] & 15) | ((((c[9] >> 4) + 1) << 4) & 255); exp.append(("crc", tuple(c[:7]), 7)); c[10] = A["crc"]; exp.append(("send", tuple(c)))
        if ((((f[8] >> 2) + 13) & 15)) > 4:
            if t[10]: exp.append(("event", 157)); t[10] = 0; s1 = 1
        else:
            exp.extend(["pulse", "rf"])
            if not t[10]: t[10] = 1; s1 = 1; exp.append(("event", 152))
        hi = f[3] >> 4
        if t[7] != hi:
            t[7] = hi
            exp.append(("track", T+4, T+3, int((hi & 3) != 0), 153, 0xaaf2)); exp.append(("track", T+6, T+5, int(((t[7] >> 2) & 3) != 0), 155, 0xaae2)); s1 = 1
        exp.append(("set8", f[4] & 31))
        if A["set8"] or s1: exp.append("changed")
    if kind == "h": handler()
    else:
        exp.append("pre")
        if A["pre"]: exp.append(("r820c", 1 if kind == "w1" else 2)); handler()
    assert evs == exp, (kind, evs, exp)
    for k, v in t.items(): assert g(mem, T+k) == v, (kind, k, g(mem, T+k), v)
    assert (g(mem, GP+184, 4), g(mem, GP+188)) == (since, burst)
    sent += any(isinstance(e, tuple) and e[0] == "send" for e in evs); n += 1
res = {"cases": n, "frames_sent": sent}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
