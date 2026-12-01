import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
REPORT = 0x13ba6; RESET = 0x12aa0
STOP = 0x147ae; RECV = 0x147c6; FILTER = 0x147e4; EPI = 0x14098
REC = 0x2000D800
CALLS = {REPORT, RESET}
TERMS = {STOP, RECV, FILTER, EPI, DONE}


def drive(handle, rec0, length):
    mem = {REC & M: rec0}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a1": 192, "s0": REC, "s1": handle, "s2": length}
    stops = CALLS | TERMS
    pc, r, _ = run(0x1447a, regs, mem, stops=stops, limit=3000)
    seq = []
    while pc in CALLS:
        seq.append((pc, r["a0"] & M, r.get("a1", 0) & M))
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=3000)
    return pc, seq


random.seed(0x1447a)
n = 0
for _ in range(30000):
    handle = random.randrange(1 << 32)
    length = random.choice([1, 1, 1, random.randrange(2, 20)])
    rec0 = random.choice([0, 1, 2, random.randrange(256)])
    pc, seq = drive(handle, rec0, length)
    if length != 1:
        assert pc == FILTER and seq == [], (length, rec0, hex(pc))
    elif rec0 == 0:
        assert pc == STOP and seq == [], (rec0, hex(pc))
    elif rec0 == 1:
        assert pc == RECV and seq == [], (rec0, hex(pc))
    elif rec0 == 2:
        assert [s[0] for s in seq] == [REPORT, RESET, RESET, RESET], (rec0, seq)
        assert seq[0][1] == (handle & M) and seq[0][2] == 2, seq[0]        # report_13ba6(s1,2)
        assert [seq[i][1] for i in (1, 2, 3)] == [0, 1, 2], seq            # reset slots 0,1,2
        assert pc == EPI, hex(pc)
    else:
        assert pc == EPI and seq == [], (rec0, hex(pc))                    # unknown -> return
    n += 1

res = {"cases": n,
       "scope": "command 0xC0(192) CAN diagnostic-stream control, 0x1447A (cmd==192 arm)",
       "mapping": "len==1: rec[0] 0=STOP(147AE) 1=RECEIVE_ALL(147C6) 2=PAUSE(report_13ba6(s1,2)+reset_12aa0 0/1/2) "
                  "else=ignore; len!=1=FILTER(147E4)",
       "source": "HARDWARE-LOG-PROTOCOL.md: C0 01 receive-all / C0 FFFF filter / C0 00 stop / C0 02 pause"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
