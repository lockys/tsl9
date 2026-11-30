import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
img = (pathlib.Path(__file__).resolve().parents[2]/"firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin").read_bytes()
GP = 0x20004000; DONE = 0xdead
OFF = {72: "fill", 416: "r416", 428: "r428", 448: "r448", 128: "reg", 372: "notify", 340: "param", 360: "cfg360", 196: "r196", 312: "r312", 304: "r304", 80: "state"}
ADDR = {nm: 0x4c000 + 0x10*i for i, nm in enumerate(OFF.values())}
ROM = {0x199e2: "rom_199e2", 0x19b16: "rom_19b16", 0x907a: "rom_907a", 0x12506: "rom_12506", 0x175e8: "rom_175e8"}
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def rb(a, n): return list(img[a-0x8000:a-0x8000+n])
random.seed(13); n = 0
for _ in range(1500):
    mem = {}
    for off, nm in OFF.items(): put(mem, 0x40000+off, ADDR[nm], 4)
    cfgp = 0x20500000; cfg = [random.randrange(256) for _ in range(16)]
    put(mem, GP+84, cfgp, 4)
    for i, b in enumerate(cfg): mem[cfgp+i] = b
    for a in (0x19dec, 0x19dfc, 0x1ab34):
        for i, b in enumerate(rb(a, 16)): mem[a+i] = b
    names = {a: nm for nm, a in ADDR.items()} | {a: nm for a, nm in ROM.items()}
    regs = {"sp": 0x30000000, "gp": GP, "ra": DONE}; evs = []; pc = 0x8e88
    ids = iter(random.sample(range(256), 8)); idlist = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *names}, limit=5000)
        if pc == DONE: break
        nm = names[pc]; a0, a1, a2, a3 = r["a0"], r["a1"], r["a2"], r["a3"]
        if nm == "notify": evs.append((nm, a0, a1, [mem.get(a2+j, 0) for j in range(a1)]))
        elif nm == "cfg360": evs.append((nm, a0, a1, [mem.get(a2+j, 0) for j in range(a1)]))
        elif nm == "reg": evs.append((nm, a0)); i = next(ids); idlist.append(i); regs = dict(r, a0=i); pc = r["ra"]; continue
        elif nm == "r304": evs.append((nm, a0, a1, a2, [mem.get(a3+j, 0) for j in range(16)]))
        elif nm in ("fill", "param", "state", "r312"): evs.append((nm, a0, a1, a2) if nm == "fill" else (nm, a0, a1))
        else: evs.append((nm,))
        regs = dict(r, a0=0); pc = r["ra"]
    # expected
    scan = rb(0x19dec, 13); mode = cfg[7] & 3
    exp = [("rom_199e2",)] if False else []
    exp = [("fill", 0x2000b18c, 0, 0x1000-1972), ("rom_199e2",), ("rom_19b16",), ("rom_907a",), ("r416",), ("r428",), ("r448",),
           ("reg", 0x8614), ("notify", 774, 13, scan), ("notify", 785, 2, [6, 0]), ("notify", 786, 2, [0xe8, 3]),
           ("param", 3, 160), ("param", 4, 160), ("notify", 773, 1, [1])]
    if mode != 3: exp.append(("param", 25, (img[0x1ab34-0x8000+mode] | (0xff00 if img[0x1ab34-0x8000+mode] & 0x80 else 0))))
    exp += [("cfg360", 1024, 1, [0]), ("r196",), ("reg", 0x8614), ("reg", 0x8614), ("r312", 0xffff, GP+128),
            ("r304", GP, 4, 16, rb(0x19dfc, 16)), ("state", idlist[0], 8), ("rom_12506",), ("rom_175e8",), ("fill", GP+144, 0, 3), ("reg", 0x8c82)]
    assert evs == exp, [(a, b) for a, b in zip(evs, exp) if a != b][:2]
    g = lambda a, k=1: sum(mem.get(a+j, 0) << (8*j) for j in range(k))
    assert (g(GP+157), g(GP+148), g(GP+152), g(GP+144)) == (idlist[0], idlist[1], idlist[2], idlist[3])
    assert (g(GP+150, 2), g(GP+154, 2)) == (0xFFFE, 0xFFFE)
    n += 1
res = {"cases": n}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
