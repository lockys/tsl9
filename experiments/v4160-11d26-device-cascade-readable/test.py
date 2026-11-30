import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; PROV = 0x40000; SP = 0x30000000
BFEC, BFDC = 0x2000bfec, 0x2000bfdc
PKT = 0x20940000; T92 = 0x20911000; CMD = 0x20960000
VAL838E, BUTTON, BLEM3M, BLEM3C7 = 0x838e, 0x11cdc, 0x11ee4, 0x11d7c
P60, P108, P104, P300 = 0xe03c, 0xe16c, 0xe068, 0xe12c
PF = {60: P60, 108: P108, 104: P104, 300: P300}
PADDR = {PROV + k: v for k, v in PF.items()}
STOPS = set(PADDR.values()) | {VAL838E, BUTTON, BLEM3M, BLEM3C7}
TERM = {BUTTON: "button", BLEM3M: "blem3", BLEM3C7: "cmd7"}
# ROM tag addresses for the cascade compares
MK424, QGSQ, MINIK, BLEM3 = 0x1a5e0, 0x1a5e8, 0x1a5f0, 0x1a600


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem, p60seq):
    evs = []
    it = iter(p60seq)
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=4000)
        if pc == DONE:
            return evs, "ret"
        if pc in TERM:
            return evs, TERM[pc]
        a = [r[x] for x in ("a0", "a1", "a2")]
        ret = 0
        if pc == P60: evs.append(("p60", a[0], a[2])); ret = next(it)
        elif pc == VAL838E: ret = 0
        elif pc == P108: ret = PKT
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(84)
n = 0
paths = set()
for _ in range(200000):
    mem = dict(PADDR)
    put(mem, GP + 84, 0, 4)
    put(mem, GP + 92, T92, 4)
    handles = [random.randrange(65535) for _ in range(3)]
    for i in range(3):
        put(mem, BFEC + 12 * i + 2, handles[i], 2)
        for k in range(4, 10):
            mem[BFEC + 12 * i + k] = random.randrange(256)
    idx = random.randrange(3)
    for i in range(129):
        mem[T92 + i] = random.randrange(256)
    for i in range(16):
        mem[PKT + i] = random.randrange(256)
    mem[PKT] = 176
    put(mem, PKT + 2, handles[idx], 2)
    mem[PKT + 4] = 27
    put(mem, PKT + 12, CMD, 4)
    put(mem, BFDC, 0x20950000, 4)
    rec = T92
    slot = BFEC + 12 * next(i for i in range(3) if handles[i] == handles[idx])
    # entry p60 chain to reach 0x11d26: strmatch, khid, KRemote, Insta360, VC-BB, BT KeyBoard (all match=0 except strmatch=1)
    mk = random.choice([0, 1, 1]); qg = random.choice([0, 1]); mi = random.choice([0, 1]); bl = random.choice([0, 1])
    p60seq = [1, 0, 0, 0, 0, 0, mk, qg, mi, bl]
    exp_terms = []
    # model cascade
    outcome = None
    cascade = []
    if mk != 0:
        cascade.append((MK424, 5)); outcome = "button"
    else:
        cascade.append((MK424, 5))
        if qg != 0:
            cascade.append((QGSQ, 4)); outcome = "button"
        else:
            cascade.append((QGSQ, 4))
            if mi != 0:
                cascade.append((MINIK, 13)); outcome = "button"
            else:
                cascade.append((MINIK, 13))
                cascade.append((BLEM3, 6))
                outcome = "blem3" if bl == 0 else "cmd7"
    paths.add(outcome)
    exp_p60 = [("p60", 0x1a5a8, 4), ("p60", 0x1a5b0, 7), ("p60", 0x1a5b8, 19), ("p60", 0x1a5cc, 5), ("p60", 0x1a5d4, 11)]
    exp_p60 += [("p60", t, n2) for t, n2 in cascade]
    # strmatch rec+3 compare is ("p60", rec+3, 6)
    exp = [("p60", rec + 3, 6)] + exp_p60
    evs, oc = drive(0x119c8, {"a0": 0, "a1": 0x8000, "sp": SP, "gp": GP, "ra": DONE}, mem, p60seq)
    assert oc == outcome, (mk, qg, mi, bl, oc, outcome)
    assert evs == exp, (evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
