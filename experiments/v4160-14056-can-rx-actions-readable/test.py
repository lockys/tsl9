import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
REPORT = 0x13ba6; CFG820C = 0x820c; STOP1074C = 0x1074c; ENABLE12A6E = 0x12a6e
EPI = 0x14098
CALLS = {REPORT, CFG820C, STOP1074C, ENABLE12A6E}
TERMS = {EPI, DONE}


def drive(entry, handle):
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "s1": handle, "s0": 0x2000D900, "s2": 1}
    stops = CALLS | TERMS
    pc, r, _ = run(entry, regs, {}, stops=stops, limit=3000)
    seq = []
    while pc in CALLS:
        seq.append((pc, r["a0"] & M, r.get("a1", 0) & M))
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, {}, stops=stops, limit=3000)
    return pc, seq


random.seed(0x147ae)
n = 0
for _ in range(10000):
    h = random.randrange(1 << 32)
    pc, seq = drive(0x147ae, h)   # STOP
    assert pc == EPI
    assert [s[0] for s in seq] == [REPORT, CFG820C, STOP1074C], seq
    assert seq[0][1] == (h & M) and seq[0][2] == 0       # report_13ba6(s1,0)
    assert seq[1][1] == 0 and seq[2][1] == 0             # cfg_slot_clear(0), can_rx_stop(0)
    n += 1
for _ in range(10000):
    h = random.randrange(1 << 32)
    pc, seq = drive(0x147c6, h)   # RECEIVE-ALL
    assert pc == EPI
    assert [s[0] for s in seq] == [REPORT, ENABLE12A6E, ENABLE12A6E, ENABLE12A6E], seq
    assert seq[0][1] == (h & M) and seq[0][2] == 2       # report_13ba6(s1,2)
    assert [seq[i][1] for i in (1, 2, 3)] == [0, 1, 2]   # enable slots 0,1,2
    n += 1

res = {"cases": n,
       "scope": "C0 CAN-receive actions: STOP 0x147AE, RECEIVE-ALL 0x147C6",
       "STOP": "report_13ba6(s1,0); cfg_slot_clear_820c(0); can_rx_stop_1074c(0)",
       "RECEIVE_ALL": "report_13ba6(s1,2); can_rx_enable_12a6e(0,1,2)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
