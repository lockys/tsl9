import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; R = 0x2000b18c; E = 0x2000bdf8
OFF = {108: "get", 104: "free", 300: "handle_pkt", 316: "ready", 184: "mtu", 80: "sa", 88: "sb", 296: "alloc", 76: "copy", 212: "send", 420: "rom_req", 424: "req"}
ADDR = {nm: 0x4c000 + 0x10*i for i, nm in enumerate(OFF.values())}
NAMES = {a: nm for nm, a in ADDR.items()}
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
random.seed(14); n = 0; paths = set()
for _ in range(12000):
    mem = {}
    for off, nm in OFF.items(): put(mem, 0x40000+off, ADDR[nm], 4)
    ch = [random.randrange(256), random.randrange(256)]
    hd = [random.getrandbits(16), random.getrandbits(16)]
    put(mem, GP+148, ch[0], 1); put(mem, GP+152, ch[1], 1); put(mem, GP+150, hd[0], 2); put(mem, GP+154, hd[1], 2); attr = random.getrandbits(16); put(mem, GP+42, attr, 2)
    for i in range(2):
        r0 = R + i*1062; put(mem, r0, random.choice([0, 1, 5, 10]), 1); tot = random.randrange(0, 700); put(mem, r0+2, tot, 2)
        put(mem, r0+4, random.choice([random.randrange(0, 700), tot, 0]), 2)
        for j in range(6, 40): mem[r0+j] = random.randrange(256)
        put(mem, E+8*i, 0xAAAA, 2); put(mem, E+8*i+2, random.randrange(0, 300), 2); put(mem, E+8*i+4, 0, 4)
    channel = random.choice([ch[0], ch[1], random.randrange(256), ch[0] if random.random() < .5 else ch[1]])
    ev = random.choice([1, 2, 4, 8, 3, 5, 0, 0x8000, 0x8001, random.getrandbits(16), random.getrandbits(32)])
    # provider answers
    ans = {"get": random.choice([0, 0x20600000, 0x20600000]), "ready": [random.choice([0, 1, 1, 3]) for _ in range(4)],
           "mtu": random.randrange(0, 600), "alloc": random.choice([0, 0x20700000]), "send": random.choice([0, 0, 5])}
    pkt = 0x20600000; put(mem, pkt, random.choice([176, 176, 3]), 1); put(mem, pkt+4, random.randrange(256), 1)
    mem0 = dict(mem)
    regs = {"a0": channel, "a1": ev, "sp": 0x30000000, "gp": GP, "ra": DONE}
    evs = []; pc = 0x8614; qi = 0
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *NAMES}, limit=3000)
        if pc == DONE: break
        nm = NAMES[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3", "a4", "a5")]; ret = 0
        if nm == "get": evs.append(("get",)); ret = ans["get"]
        elif nm == "ready": evs.append(("ready", a[0], a[1])); ret = ans["ready"][qi]; qi += 1
        elif nm == "mtu": evs.append(("mtu", a[0])); ret = ans["mtu"]
        elif nm == "alloc": evs.append(("alloc", *a[:5])); ret = ans["alloc"]
        elif nm == "send": evs.append(("send", a[0], a[1], a[2], g(mem, a[1], 2))); ret = ans["send"]
        elif nm == "copy": evs.append(("copy", a[0], a[1], a[2])); ret = 0
        else: evs.append((nm, *a[:{"free":1,"handle_pkt":2,"sa":2,"sb":3,"rom_req":3,"req":6}[nm]]))
        regs = dict(r, a0=ret); pc = r["ra"]
    # ---- Python port of gatt_event.c on a copy of the initial memory
    m = dict(mem0); exp = []; qi = 0
    def Q(h):
        global qi
        v = ans["ready"][qi]; qi += 1; exp.append(("ready", h, GP+128)); return v
    def finish(): return
    def model():
        if ev & 0x8000:
            exp.append(("get",))
            if ans["get"]:
                p = ans["get"]
                if g(m, p) == 176: exp.append(("handle_pkt", p+8, g(m, p+4)))
                exp.append(("free", p))
            return (0x8000 ^ ev) & M
        if ev & 8: exp.append(("rom_req", channel, 0, 0x19de0)); return ev ^ 8
        if g(m, GP+148) == channel: sl = 0
        elif g(m, GP+152) == channel: sl = 1
        else: return 0
        h = g(m, GP+150+4*sl, 2); rec = R + sl*1062; ent = E + 8*sl
        if ev & 1:
            total, sent = g(m, rec+2, 2), g(m, rec+4, 2)
            if Q(h) == 1:
                rem = (total - sent) & 0xffff
                if 0 < rem < 0x8000:
                    exp.append(("mtu", h)); mtu = (ans["mtu"] - 3) & 0xffff
                    sg = lambda x: x - 0x10000 if x & 0x8000 else x
                    put(m, ent+2, rem if rem < mtu else mtu, 2); put(m, rec, 10, 1)
                    exp.append(("sa", channel, 2)); return ev ^ 1
            put(m, rec+2, 0, 2); return ev ^ 1
        if ev & 2:
            if g(m, rec) == 0: put(m, rec+2, 0, 2); return ev ^ 2
            exp.append(("alloc", h, 27, g(m, ent+2, 2), 0, 0)); buf = ans["alloc"]; put(m, ent+4, buf, 4)
            if not buf: put(m, rec, (g(m, rec)-1) & 0xff, 1); exp.append(("sb", channel, 2, 2)); return ev ^ 2
            exp.append(("copy", buf, rec+6+g(m, rec+4, 2), g(m, ent+2, 2)))
            ok = Q(h) & 1
            if ok:
                put(m, ent, g(m, GP+42, 2), 2); exp.append(("send", h, ent, 0, g(m, GP+42, 2))); ok = ans["send"] == 0
            if ok:
                put(m, rec+4, (g(m, rec+4, 2) + g(m, ent+2, 2)) & 0xffff, 2); exp.append(("sa", channel, 1))
            else:
                exp.append(("handle_pkt", ent, 27)); put(m, rec, (g(m, rec)-1) & 0xff, 1); exp.append(("sb", channel, 2, 2))
            return ev ^ 2
        if ev & 4: exp.append(("req", h, 12, 24, 0, 200, channel)); return ev ^ 4
        return 0
    mret = model()
    assert evs == exp, (hex(ev), evs, exp)
    assert r["a0"] == mret & M, (hex(ev), hex(r["a0"]), hex(mret))
    for a0 in list(range(R, R+2124)) + list(range(E, E+16)):
        assert mem.get(a0, 0) == m.get(a0, 0), hex(a0)
    paths.add((ev & 0x8000 and "pkt") or (ev & 8 and "rom") or ("slot%d" % (ev & 7)))
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
