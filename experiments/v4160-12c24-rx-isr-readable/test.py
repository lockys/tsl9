import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
HW = 0x40006400
HWREAD, REG = 0x18d78, 0x12bc8
MRET1, MRET2 = 0x12c50, 0x12c54
STOPS = {HWREAD, REG, MRET1, MRET2}


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def sr(x):
    return ("sp", x - SP) if SP - 0x40 <= x <= SP else x


def drive(pc, regs, mem, pkt):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=2000)
        if pc in (MRET1, MRET2, DONE):
            return evs
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        if pc == HWREAD:
            evs.append(("hwread", a[0], a[1], sr(a[2])))
            for j, b in enumerate(pkt):
                mem[a[2] + j] = b
        elif pc == REG:
            evs.append(("register", a[0], sr(a[1]), a[2], a[3]))
        regs = dict(r, a0=0)
        pc = r["ra"]


random.seed(102)
n = 0
paths = set()
for _ in range(100000):
    mem = {}
    put(mem, GP + 84, 0, 4)
    status = random.choice([0, 0, 1, 2, 3, random.randrange(1 << 16)])
    put(mem, HW + 12, status, 4)
    pkt = [random.randrange(256) for _ in range(32)]
    exp = []
    if status & 3:
        paths.add("rx")
        exp.append(("hwread", HW, 0, ("sp", -20)))
        # after read: handle=buf[0..1], src=buf+11, count=buf[10], flag=0
        handle = pkt[0] | (pkt[1] << 8)
        exp.append(("register", handle, ("sp", -9), pkt[10], 0))
    else:
        paths.add("idle")
    evs = drive(0x12c24, {"sp": SP, "gp": GP, "ra": DONE}, mem, pkt)
    assert evs == exp, (status, evs, exp)
    n += 1
res = {"cases": n, "paths": sorted(paths)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
