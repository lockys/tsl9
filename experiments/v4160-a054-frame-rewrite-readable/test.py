import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; COPY = 0x4c000
B8202, B81F8, B81EE = 0x2000bee1, 0x2000beea, 0x2000bed5
CALL = {COPY: "copy", 0x1069e: "pre", 0x9124: "start", 0x90b0: "cancel", 0xed00: "crc", 0x12a08: "send"}
OFFS = [150, 180, 65386, 65356]
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def g(m, a, k=1): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def rb(m, a, n): return [m.get(a+j, 0) for j in range(n)]
IMG = (pathlib.Path(__file__).resolve().parents[2]/'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
assert [int.from_bytes(IMG[0x1ab48-0x8000+2*i:0x1ab48-0x8000+2*i+2], 'little') for i in range(4)] == OFFS
random.seed(22); n = 0; sent = 0; paths = set()
for _ in range(20000):
    mem = {}; put(mem, 0x4004c, COPY, 4)
    for i in range(8): mem[0x1ab48+i] = IMG[0x1ab48-0x8000+i]
    cfgp = 0x20500000; put(mem, GP+84, cfgp, 4); mem[cfgp+5] = random.randrange(256)
    st = {170: random.choice([0, 0, 1, 2]), 175: random.choice([0, 1]), 176: random.randrange(4), 177: random.choice([0, 1])}
    for k, v in st.items(): mem[GP+k] = v
    mem[GP+364] = random.choice([0, 1, 1]); mem[B8202] = random.choice([0, 1, 1]); mem[B81F8] = random.choice([0, 0, 1, 3]); mem[B81EE] = random.choice([0, 1, 2, 3])
    msg = 0x20700000; f = [random.randrange(256) for _ in range(12)]
    if random.random() < .7: f[9] = (f[9] & 0x1f) | 0x40
    if random.random() < .5: f[11] = 2
    if random.random() < .8:
        val = random.randrange(1961, 2140); f[5] = (f[5] & 0xf0) | (val >> 8); f[6] = val & 255
    for i, b in enumerate(f): mem[msg+i] = b
    pre = random.choice([1, 1, 1, 0]); crcb = random.randrange(256)
    m0 = dict(mem); regs = {"a0": msg, "sp": 0x30000000, "gp": GP, "ra": DONE}; evs = []; pc = 0xa054; sentframe = None
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *CALL}, limit=3000)
        if pc == DONE: break
        nm = CALL[pc]; a = [r[x] for x in ("a0", "a1", "a2", "a3")]; ret = 0
        if nm == "pre": evs.append(("pre",)); ret = pre
        elif nm == "copy":
            data = rb(mem, a[1], a[2]); evs.append(("copy", a[1], a[2]))
            for j, b in enumerate(data): mem[a[0]+j] = b
        elif nm == "start": evs.append(("start", a[0], a[1], a[2], a[3]))
        elif nm == "cancel": evs.append(("cancel", a[0]))
        elif nm == "crc": evs.append(("crc", tuple(rb(mem, a[0], a[1])), a[1])); ret = crcb
        else: evs.append(("send", tuple(rb(mem, a[0], 12)))); sentframe = tuple(rb(mem, a[0], 12))
        regs = dict(r, a0=ret); pc = r["ra"]
    # model
    exp = [("pre",)]; s = dict(st)
    if pre:
        ena = g(m0, B8202); cond_a = int((f[9] & 0xe0) == 0x40) if ena else 0
        lvl = (mem[cfgp+5] & 3) + 1; cond_b = 1 if (lvl & 2) else int(f[11] != 2)
        if s[177] != cond_a:
            s[177] = cond_a; s[175] = cond_a
            if not cond_a: s[170] = 0; exp += [("cancel", 0x9f74), ("cancel", 0xa2ea)]
            elif cond_b: exp.append(("start", 0x9f74, 0, 6000, 0))
        go = bool(g(m0, GP+364)) and cond_a and cond_b
        if go:
            exp.append(("copy", msg, 12)); mode = g(m0, B81F8); cont = True
            if s[170] == mode:
                cont = bool(mode or s[175])
            else:
                s[170] = mode; s[176] = (s[176] + 1) & 3
                if mode == 0:
                    exp.append(("cancel", 0xa2ea)); cont = bool(s[175])
                else: exp.append(("start", 0xa2ea, 1, 2000, 0))
            if cont:
                cur = (f[5] & 15) << 8 | f[6]
                if ((cur - 1961) & 0xffff) <= 178:
                    pst = g(m0, B81EE); v = 1960 if pst == 1 else (2140 if pst == 2 else (OFFS[s[176]] + 2050) & 0xffff)
                    nf = list(f); nf[6] = v & 255; nf[5] = (nf[5] & 0xf0) | ((v >> 8) & 15); nf[7] = (nf[7] & 63) | 64; nf[9] = (nf[9] & 0xf0) | ((nf[9] + 1) & 15)
                    exp.append(("crc", tuple(nf[:7]), 7)); nf[10] = crcb; exp.append(("send", tuple(nf)))
    assert evs == exp, (evs, exp)
    for k, v in s.items(): assert g(mem, GP+k) == v, (k, g(mem, GP+k), v)
    paths.add(len(exp)); n += 1; sent += sentframe is not None
res = {"cases": n, "frames_sent": sent}
(here/"verification.json").write_text(json.dumps(res, indent=1) + chr(10)); print(res)
