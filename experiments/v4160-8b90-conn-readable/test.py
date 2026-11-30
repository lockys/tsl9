import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead
P = {"notify": (372, 0x4c000), "slotcmd": (80, 0x4c010), "slotcfg": (216, 0x4c020), "unk": (380, 0x4c030)}
CLOSE = 0x13e0e
random.seed(10); n = 0; paths = set()
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def get(m, a, k): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def model(op, m, st):
    ev = []
    if op < 2: return ev, "lt2"
    if op <= 3:
        if m[2] != 6: return ev, "op23-no6"
        h = m[4] | m[5] << 8
        if st["h"][0] == h: s = 0
        elif st["h"][1] == h: s = 1
        else: return ev, "op23-nomatch"
        st["h"][s] = 0xFFFE; ev += [("notify", 773, 1, [1]), ("close", h, 0)]; return ev, "close"
    if op != 4 or m[2] != 5: return ev, "other"
    h = m[10] | m[11] << 8
    if st["h"][0] == 0xFFFE: s = 0
    elif st["h"][1] == 0xFFFE: s = 1
    else: return [("unk", h)], "unk"
    st["h"][s] = h
    ev += [("slotcmd", st["sb"][s], 4), ("slotcfg", h, [247 & 0xff, 247 >> 8], st["sb"][s])]
    st["notify"] = int((0 if st["h"][0] == 0xFFFE else (1 if st["h"][1] == 0xFFFE else 2)) < 2)
    ev.append(("notify", 773, 1, [st["notify"]])); return ev, "open"
for _ in range(6000):
    mem = {}; mp = 0x20400000
    h0 = random.choice([0xFFFE, 0xFFFE, random.getrandbits(16)]); h1 = random.choice([0xFFFE, random.getrandbits(16), 0xFFFE])
    sb = [random.randrange(256), random.randrange(256)]
    put(mem, GP+150, h0, 2); put(mem, GP+154, h1, 2); mem[GP+148] = sb[0]; mem[GP+152] = sb[1]
    for k, (off, addr) in P.items(): put(mem, 0x40000+off, addr, 4)
    op = random.choice([0, 1, 2, 3, 4, 4, 4, 5, random.getrandbits(32)])
    m = [random.randrange(256) for _ in range(16)]
    m[2] = random.choice([5, 6, 5, 6, random.randrange(256)])
    if random.random() < .5: put(mem, 0, 0, 0); m[4], m[5] = h0 & 0xff, h0 >> 8
    elif random.random() < .5: m[4], m[5] = h1 & 0xff, h1 >> 8
    for i, b in enumerate(m): mem[mp+i] = b
    st = {"h": [h0, h1], "sb": sb}
    regs = {"a0": op, "a1": mp, "sp": 0x30000000, "gp": GP, "ra": DONE}
    evs = []; pc = 0x8b90
    names = {a: k for k, (o, a) in P.items()}
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, CLOSE, *names}, limit=2000)
        if pc == DONE: break
        if pc in names:
            k = names[pc]
            if k == "notify": evs.append(("notify", r["a0"], r["a1"], [mem[r["a2"]+j] for j in range(r["a1"])]))
            elif k == "slotcmd": evs.append(("slotcmd", r["a0"], r["a1"]))
            elif k == "slotcfg": evs.append(("slotcfg", r["a0"], [mem[r["a1"]], mem[r["a1"]+1]], r["a2"]))
            else: evs.append(("unk", r["a0"]))
        else: evs.append(("close", r["a0"], r["a1"]))
        regs = dict(r, a0=0); pc = r["ra"]
    mev, path = model(op, m, st); paths.add(path)
    assert evs == mev, (op, m, evs, mev)
    assert [get(mem, GP+150, 2), get(mem, GP+154, 2)] == st["h"]
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
