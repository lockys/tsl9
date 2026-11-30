import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC = 0x2000bfec
PKT = 0x20940000
DISP = 0x1244e
PF = {108: 0xe16c, 104: 0xe068, 300: 0xe12c}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {DISP}


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, pkt):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc == DONE:
            return evs, r, None
        if pc == DISP:
            return evs, r, (r["s3"], mem.get(PKT + 4, 0))
        a = [r[x] for x in ("a0", "a1")]
        rev = {v: off for off, v in PF.items()}
        off = rev[pc]
        ret = 0
        if off == 108: evs.append(("alloc",)); ret = pkt
        elif off == 104: evs.append(("free", a[0]))
        else: evs.append(("p300", a[0], a[1]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(78)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    handles = [random.choice([0xfffe, random.randrange(65535)]) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
    alloc = random.choice([0, PKT, PKT, PKT])
    if alloc:
        for i in range(12):
            mem[PKT + i] = random.randrange(256)
        mem[PKT + 0] = random.choice([176, 176, random.randrange(256)])
        ph = random.choice(handles + [random.randrange(65536)])
        put(mem, PKT + 2, ph, 2)
    flags = (random.randrange(0x8000)) | 0x8000
    exp = []
    ret = 0x8000 ^ flags
    disp_exp = None
    if not alloc:
        paths.add("null")
        exp.append(("alloc",))
    else:
        exp.append(("alloc",))
        if mem[PKT] != 176:
            paths.add("badhdr")
            exp.append(("free", PKT))
        else:
            h = g(mem, PKT + 2, 2)
            idx = next((i for i in range(3) if handles[i] == h), -1)
            if idx < 0:
                paths.add("nomatch")
                exp.append(("p300", PKT + 8, mem[PKT + 4]))
                exp.append(("free", PKT))
            else:
                paths.add("match%d" % idx)
                disp_exp = (idx, mem[PKT + 4])
    evs, r, disp = drive(0x119c8, {"a0": 0, "a1": flags, "sp": SP, "gp": GP, "ra": DONE}, mem, alloc)
    assert evs == exp, (alloc, evs, exp)
    if disp_exp is None:
        assert disp is None
        assert r["a0"] == ret, (hex(flags), r["a0"], ret)
    else:
        assert disp == disp_exp, (disp, disp_exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
