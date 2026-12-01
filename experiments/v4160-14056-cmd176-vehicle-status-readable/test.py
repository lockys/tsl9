import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
REPORT = 0x13ba6; NOTIFY = 0x13c4e
OTHER = 0x14740; EPI = 0x14098
REC = 0x2000D700
CALLS = {REPORT, NOTIFY}
TERMS = {OTHER, EPI, DONE}


def drive(handle, rec0):
    mem = {REC & M: rec0}
    # s0 and s1 are callee-saved regs set by the dispatcher prologue
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "s0": REC, "s1": handle}
    stops = CALLS | TERMS
    pc, r, _ = run(0x144f8, regs, mem, stops=stops, limit=2000)
    seq = []
    while pc in CALLS:
        seq.append((pc, r["a0"] & M, r.get("a1", 0) & M))
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=2000)
    return pc, seq


random.seed(0x144f8)
n = 0
for _ in range(20000):
    handle = random.randrange(1 << 32)
    rec0 = random.choice([1, 1, random.randrange(256)])
    pc, seq = drive(handle, rec0)
    if rec0 == 1:
        assert [s[0] for s in seq] == [REPORT, NOTIFY], (rec0, seq)
        assert seq[0][1] == (handle & M) and seq[0][2] == 1, seq[0]   # report_13ba6(s1,1)
        assert pc == EPI, (rec0, hex(pc))
    else:
        assert seq == [] and pc == OTHER, (rec0, seq, hex(pc))
    n += 1

res = {"cases": n,
       "scope": "command 0xB0(176) vehicle-status sub-handler 0x144F8 (rec[0]==1 case)",
       "mapping": "if rec[0]==1: report_13ba6(s1,1); notify_13c4e(); else -> 0x14740 jump-table",
       "note": "B0 = module vehicle-status/telemetry request; see v4160-tesla-vehicle-signals-readable"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
