import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP320 = GP + 320
PTR = 0x20006200
STOPS = {DONE}


def call(entry, a0):
    mem = DRIVE_MEM[0]
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops={DONE}, limit=60)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


DRIVE_MEM = [None]


def run_entry(entry, a0, mem):
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}, mem, stops={DONE}, limit=60)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


def s16(u):
    u &= 0xFFFF
    return u - 0x10000 if u >= 0x8000 else u


random.seed(0x10556 & 0xffff)
n = 0
for _ in range(20000):
    # 0x10556: abs((int16) gp[320]) as 16-bit
    v = random.randrange(1 << 16)
    mem = {GP320: v & 0xff, GP320 + 1: (v >> 8) & 0xff}
    got = run_entry(0x10556, 0, mem)
    sv = s16(v)
    assert got == ((-sv if sv < 0 else sv) & 0xFFFF), (v, got)

    # descriptor bytes for the predicates
    d = {i: random.randrange(256) for i in range(0, 12)}
    mem = {(PTR + i): d[i] for i in d}

    def hw(off):
        return d[off] | (d[off + 1] << 8)

    # 0x1056E: ptr[3] in {9,10} && ptr[4:6]==0 && ptr[6:8]==0 && ptr[8]==0
    got = run_entry(0x1056e, PTR, dict(mem))
    exp = 1 if ((d[3] - 9) & 0xff) <= 1 and hw(4) == 0 and hw(6) == 0 and d[8] == 0 else 0
    assert got == exp, ("1056e", d[3], hw(4), hw(6), d[8], got, exp)

    # 0x1059C: ptr[3]==0 && ptr[4:6]==0 && ptr[6:8]==0 && ptr[8:10]==0 && ptr[10]==0
    got = run_entry(0x1059c, PTR, dict(mem))
    exp = 1 if d[3] == 0 and hw(4) == 0 and hw(6) == 0 and hw(8) == 0 and d[10] == 0 else 0
    assert got == exp, ("1059c", got, exp)

    # 0x105C4: ptr[3] == 4
    got = run_entry(0x105c4, PTR, dict(mem))
    exp = 1 if d[3] == 4 else 0
    assert got == exp, ("105c4", d[3], got, exp)
    n += 1

res = {"cases": n,
       "0x10556": "abs((int16)gp[320])",
       "0x1056E": "1 if ptr[3] in {9,10} and ptr[4:8]==0 and ptr[8]==0",
       "0x1059C": "1 if ptr[3]==0 and ptr[4:10]==0 and ptr[10]==0",
       "0x105C4": "1 if ptr[3]==4"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
