import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
REPORT = 0x13ba6; BEGIN = 0x1070a
T_SLOT1 = 0x1482e; T_SLOT2 = 0x14838; T_SLOT0 = 0x14812; T_MULTI = 0x14848; T_INVALID = 0x1491a
REC = 0x2000DA00
CALLS = {REPORT, BEGIN}
TARGETS = {T_SLOT1, T_SLOT2, T_SLOT0, T_MULTI, T_INVALID}


def drive(handle, r0, r1, mode):
    mem = {REC & M: r0, (REC + 1) & M: r1, (REC + 2) & M: mode & 0xff, (REC + 3) & M: (mode >> 8) & 0xff}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a5": r0, "s0": REC, "s1": handle}
    stops = CALLS | TARGETS | {DONE}
    pc, r, _ = run(0x147e4, regs, mem, stops=stops, limit=3000)
    seq = []
    while pc in CALLS:
        seq.append((pc, r["a0"] & M, r.get("a1", 0) & M))
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=3000)
    return pc, seq


def model(r0, r1, mode):
    if r0 != 0xff or r1 != 0xff:
        return T_INVALID
    if mode == 0x1000: return T_SLOT1
    if mode == 0x2000: return T_SLOT2
    if mode != 0: return T_MULTI
    return T_SLOT0


random.seed(0x147e4)
n = 0
for _ in range(40000):
    handle = random.randrange(1 << 32)
    r0 = random.choice([0xff, 0xff, random.randrange(256)])
    r1 = random.choice([0xff, 0xff, random.randrange(256)])
    mode = random.choice([0, 0x1000, 0x2000, random.randrange(1 << 16)])
    pc, seq = drive(handle, r0, r1, mode)
    exp = model(r0, r1, mode)
    assert pc == exp, (r0, r1, mode, hex(pc), hex(exp))
    if exp == T_INVALID:
        assert seq == []
    else:
        assert [s[0] for s in seq] == [REPORT, BEGIN], (r0, r1, mode, seq)
        assert seq[0][1] == (handle & M) and seq[0][2] == 2    # report_13ba6(s1,2)
    n += 1

res = {"cases": n,
       "scope": "C0 FILTER prefix guard + mode router 0x147E4",
       "mapping": "require rec[0]==0xFF && rec[1]==0xFF else 0x1491A; report_13ba6(s1,2); "
                  "can_filter_begin_1070a(); mode=LE16(rec[2..3]): 0x1000->slot1, 0x2000->slot2, "
                  "0->slot0, else->multi-ID loop 0x14848"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
