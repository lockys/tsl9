import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
BIN = pathlib.Path(__file__).resolve().parents[2]/"firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"
img = BIN.read_bytes()
GP = 0x20004000; DONE = 0xdead
PV = {372: ("notify", 0x4c000), 88: ("state", 0x4c010), 340: ("param", 0x4c020)}
SCAN = img[0x19dec-0x8000:0x19dec-0x8000+13]
random.seed(11); n = 0; seen = set()
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def model(flags, s, peer):
    ev = []
    rep = lambda v: ev.append(("notify", 773, [v]))
    if flags & 1: rep(0); ev.append(("state", peer, 2, 2)); return ev, flags ^ 1
    if flags & 2:
        pl = [2,1,6,0x10,0xff,0x54,0x45,s["cnt"],s["b145"],0xbf,0xaa,0xff]+[0xff]*8+[5,9,0x54,0x53,0x4c,0x39]
        s["cnt"] = (s["cnt"]+1) & 0xff
        ev += [("notify", 774, pl), ("param", 3, 40), ("param", 4, 40), ("state", peer, 4, 2)]; return ev, flags ^ 2
    if flags & 4: rep(1); ev.append(("state", peer, 8, 3200 if s["slow"] else 800)); return ev, flags ^ 4
    if flags & 8: rep(0); ev.append(("state", peer, 16, 2)); return ev, flags ^ 8
    if flags & 16:
        ev += [("notify", 774, list(SCAN)), ("param", 3, 160), ("param", 4, 160), ("state", peer, 32, 2)]; return ev, flags ^ 16
    if flags & 32:
        if 0xFFFE in s["h"]: rep(1)
        return ev, flags ^ 32
    return ev, 0
for _ in range(5000):
    mem = {}
    for off, (nm, a) in PV.items(): put(mem, 0x40000+off, a, 4)
    for i, b in enumerate(SCAN): mem[0x19dec+i] = b
    s = {"h": [random.choice([0xFFFE, random.getrandbits(16)]), random.choice([0xFFFE, random.getrandbits(16)])],
         "cnt": random.randrange(256), "b145": random.randrange(256), "slow": random.choice([0, 0, 1, 7])}
    put(mem, GP+150, s["h"][0], 2); put(mem, GP+154, s["h"][1], 2); mem[GP+140] = s["cnt"]; mem[GP+145] = s["b145"]; mem[GP+146] = s["slow"]
    peer = random.getrandbits(32) if random.random() < .2 else random.randrange(256)
    flags = random.choice([random.getrandbits(8), random.getrandbits(32), 1 << random.randrange(6), 0, 0x40, 0x80])
    regs = {"a0": peer, "a1": flags, "sp": 0x30000000, "gp": GP, "ra": DONE}
    names = {a: nm for nm, a in PV.values()}; evs = []; pc = 0x8c82
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *names}, limit=3000)
        if pc == DONE: break
        nm = names[pc]
        if nm == "notify": evs.append(("notify", r["a0"], [mem[r["a2"]+j] for j in range(r["a1"])]))
        elif nm == "state": evs.append(("state", r["a0"], r["a1"], r["a2"]))
        else: evs.append(("param", r["a0"], r["a1"]))
        regs = dict(r, a0=0); pc = r["ra"]
    mev, mret = model(flags, s, peer)
    assert evs == mev, (flags, evs, mev)
    assert r["a0"] == mret & M, (hex(flags), hex(r["a0"]), hex(mret))
    assert mem[GP+140] == s["cnt"]; seen.add(flags & -flags if flags & 63 else 0); n += 1
res = {"cases": n, "paths": len(seen)}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
