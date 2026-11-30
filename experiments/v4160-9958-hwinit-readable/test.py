import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; T0 = 0x40000400
CALLS = {0x18f88: "gpio_init", 0x19142: "r19142", 0x19124: "r19124", 0x1917e: "r1917e", 0x19160: "r19160", 0x16e0c: "r16e0c", 0x90b0: "cancel", 0x4c000: "fill", 0x9a22: "park"}
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def drive(pc, mem, regs, csr):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALLS}, limit=3000, csr=csr)
        if pc == DONE: return evs, r
        nm = CALLS[pc]
        if nm == "park": evs.append("park"); return evs, r
        if nm == "gpio_init": evs.append((nm, r["a0"], [g(mem, r["a1"]+j, 4 if j else 2) if j in (0, 4, 8) else None for j in (0, 4, 8)] if False else (g(mem, r["a1"], 2), g(mem, r["a1"]+2, 2), g(mem, r["a1"]+4, 4), g(mem, r["a1"]+8, 4))))
        elif nm in ("fill",): evs.append((nm, r["a0"], r["a1"], r["a2"]))
        elif nm in ("r16e0c", "cancel"): evs.append((nm, r["a0"]))
        else: evs.append((nm, r["a0"], r["a1"]))
        regs = dict(r, a0=0); pc = r["ra"]
random.seed(19); n = 0
WIN = list(range(T0, T0+0x50)) + list(range(0x40010000, 0x40010020)) + list(range(0x40010800, 0x40010820)) + list(range(0xE000E000, 0xE000E000+8)) + list(range(0xE000E100, 0xE000E110)) + list(range(0xE000E420, 0xE000E430)) + list(range(0xE000E040, 0xE000E050)) + [GP+168]
def snap(m): return {a: m.get(a, 0) for a in WIN}
for _ in range(3000):
    kind = random.choice(["init", "park", "irq", "force", "off", "auto", "mode", "toggle", "gpio"])
    mem = {}; put(mem, 0x40048, 0x4c000, 4)
    for a in WIN: mem[a] = random.randrange(256)
    sysclk = random.choice([48000000, 72000000, random.getrandbits(32) | 1000000]); put(mem, GP+108, sysclk, 4)
    mem[GP+168] = random.choice([0, 1, 2])
    m0 = dict(mem); mm = dict(mem); csr = {"0x800": random.getrandbits(32)}; csr0 = dict(csr)
    base = {"sp": 0x30000000, "gp": GP, "ra": DONE}; exp = []
    if kind == "init":
        evs, r = drive(0x9958, mem, dict(base), csr)
        exp += [("fill", 0x2000bebc, 0, 20)]; put(mm, 0x40010004, g(mm, 0x40010004, 4) | 0xc00, 4)
        exp += [("gpio_init", 0x40011000, (256, 0, 3, 24))]
        put(mm, T0+0x28, ((sysclk // 1000000) - 1) & 0xffff, 2); put(mm, T0+0x1c, g(mm, T0+0x1c, 2) | 96, 2); put(mm, T0+0x20, g(mm, T0+0x20, 2) | 256, 2)
        put(mm, T0+0x10, g(mm, T0+0x10, 2) & 0xfffe, 2); put(mm, T0+0x0c, g(mm, T0+0x0c, 2) | 1, 2)
        put(mm, T0+0x2c, 0xffff, 2); put(mm, T0+0x3c, 0, 2); put(mm, T0, g(mm, T0, 2) & 0xfffe, 2)
    elif kind == "park":
        evs, r = drive(0x99e8, mem, dict(base), csr)
        exp += [("r1917e", 0x2000000, 1), ("r1917e", 0x2000000, 0), ("r16e0c", 1), ("r16e0c", 2), "park"]; put(mm, 0xE000E048, 0xbeef0080, 4)
        csr0["0x800"] &= ~136 & M
    elif kind == "irq":
        evs, r = drive(0x9a42, mem, dict(base), csr)
        exp += [("r19142", 0x2020006, 1), ("r19124", 0x101d, 1), ("r1917e", 0x2020006, 1), ("r1917e", 0x2020006, 0), ("r19160", 0x101d, 1), ("r19160", 0x101d, 0)]
        for a, v, k in ((0xE000E42D, 0, 1), (0xE000E104, 0x2000, 4), (0xE000E424, 32, 1), (0xE000E104, 16, 4), (0xE000E427, 48, 1), (0xE000E104, 128, 4)): put(mm, a, v, k)
        csr0["0x800"] = (csr0["0x800"] & ~136 & M) | 136
    elif kind == "gpio":
        pins, spd = random.getrandbits(16), random.getrandbits(32)
        evs, r = drive(0x9a24, mem, dict(base, a0=0x40011000, a1=pins, a2=spd), csr); exp += [("gpio_init", 0x40011000, (pins, 0, 3, spd))]
    elif kind == "force": evs, r = drive(0x9ad2, mem, dict(base), csr); put(mm, GP+168, 1, 1); put(mm, 0x40010814, 2, 4)
    elif kind == "off": evs, r = drive(0x9ae4, mem, dict(base), csr); put(mm, 0x40010814, 2, 4)
    elif kind == "auto":
        evs, r = drive(0x9af0, mem, dict(base), csr)
        if g(mm, GP+168) == 0: put(mm, 0x40010810, 2, 4)
    elif kind == "mode":
        on = random.choice([0, 1, 5]); evs, r = drive(0x9b02, mem, dict(base, a0=on), csr); exp += [("cancel", 0x9ad2)]; put(mm, GP+168, on & 0xff, 1)
        put(mm, 0x40010814 if on else 0x40010810, 2, 4)
    else:
        evs, r = drive(0x9b36, mem, dict(base), csr)
        if g(mm, GP+168) == 0: put(mm, 0x4001080c, g(mm, 0x4001080c, 4) ^ 2, 4)
    assert evs == exp, (kind, evs, exp)
    assert csr["0x800"] == csr0["0x800"], kind
    assert snap(mem) == snap(mm), (kind, [hex(a) for a, v in snap(mem).items() if snap(mm)[a] != v][:6])
    n += 1
res = {"cases": n}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
