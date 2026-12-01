import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
NOTIFY = 0x13f66; ACC_A = 0x13e0e; ACC_B = 0x13dd4
CONN = 0x2000D200; REC = 0x2000D300
CALLS = {NOTIFY, ACC_A, ACC_B}
KONST = [0x41, 0x61, 0x42, 0x62]


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(a0, rec, a3, conn12):
    mem = {}
    wr(mem, GP + 84, CONN)
    for i in range(4):
        mem[(CONN + 12 + i) & M] = conn12[i]
        mem[(REC + i) & M] = rec[i]
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": 168, "a2": REC, "a3": a3}
    stops = CALLS | {DONE}
    pc, r, _ = run(0x14056, regs, mem, stops=stops, limit=6000)
    seq = []
    while pc in CALLS:
        seq.append((pc, r["a0"] & M, r.get("a1", 0) & M, r.get("a2", 0) & M))
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=6000)
    return pc, seq


def model(a0, rec, a3, conn12):
    if a3 != 4:
        return ('ret', [])
    for i in range(4):
        if rec[i] != conn12[i] and rec[i] != KONST[i]:
            return ('notify', [(NOTIFY, a0, 168, 0)])
    return ('accept', [(ACC_A, a0, 1, None), (ACC_B, 0, None, None)])


random.seed(0x14122)
n = 0
for _ in range(60000):
    a0 = random.randrange(1 << 32)
    a3 = random.choice([4, 4, 4, random.randrange(256)])
    conn12 = [random.randrange(256) for _ in range(4)]
    # bias rec to frequently match (conn or konst) so the all-match path is exercised
    rec = []
    for i in range(4):
        rec.append(random.choice([conn12[i], KONST[i], random.randrange(256)]))
    pc, seq = drive(a0, rec, a3, conn12)
    kind, exp = model(a0, rec, a3, conn12)
    assert pc == DONE, (kind, pc)
    addrs = [s[0] for s in seq]
    if kind == 'ret':
        assert addrs == []
    elif kind == 'notify':
        assert addrs == [NOTIFY], (rec, conn12, addrs)
        assert seq[0][1] == (a0 & M) and seq[0][2] == 168 and seq[0][3] == 0, seq[0]
    else:
        assert addrs == [ACC_A, ACC_B], (rec, conn12, addrs)
        assert seq[0][1] == (a0 & M) and seq[0][2] == 1, seq[0]   # accept_13e0e(a0,1)
        assert seq[1][1] == 0, seq[1]                             # accept_13dd4(0)
    n += 1

res = {"cases": n,
       "scope": "0x14056 slice 3: cmd==168 stage at 0x14122",
       "0x14122": "if a3!=4 return; for i in 0..3: v=rec[i]; if v!=conn[12+i] && v!=konst[i] "
                  "{ notify_13f66(a0,168,0); return } ; accept_13e0e(a0,1); accept_13dd4(0). "
                  "konst=0x62426141 LE {0x41,0x61,0x42,0x62}"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
