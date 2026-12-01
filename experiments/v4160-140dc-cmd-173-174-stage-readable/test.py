import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
PRE = 0x92f2; CANCEL = 0x90b0; COND = 0x81aa; CFG = 0x9ef0; PER = 0xe20c
NOTIFY = 0x13f66; H1400C = 0x1400c; TAB = 0x140ba; CB = 0x13f88
CALLS = {PRE, CANCEL, COND, CFG, PER, NOTIFY, H1400C}
TERMS = {TAB, DONE}


def drive(cmd, a0, a2, a3, q, cond):
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": cmd, "a2": a2, "a3": a3}
    stops = CALLS | TERMS
    mem = {}
    pc, r, _ = run(0x14056, regs, mem, stops=stops, limit=6000)
    seq = []
    while pc in CALLS:
        seq.append((pc, r["a0"] & M, r.get("a1", 0) & M, r.get("a2", 0) & M))
        if pc == PRE:
            r["a0"] = q
        elif pc == COND:
            r["a0"] = cond
        else:
            r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=6000)
    return pc, seq


random.seed(0x140dc)
n = 0
for cmd in (169, 170, 172, 173, 174, 175, 200, 255):
    for _ in range(3000):
        a0 = random.randrange(1 << 32); a2 = random.randrange(1 << 32); a3 = random.randrange(1 << 32)
        q = random.randrange(2); cond = random.randrange(2)
        pc, seq = drive(cmd, a0, a2, a3, q, cond)
        if cmd not in (173, 174):
            assert pc == TAB and seq == [], (cmd, pc, seq)
            n += 1; continue
        # first call: pre_92f2(a2, a3&0xff)
        assert seq[0][0] == PRE and seq[0][1] == (a2 & M) and seq[0][2] == (a3 & 0xff), (cmd, seq[0], a2, a3)
        addrs = [s[0] for s in seq]
        if q != 0:
            assert addrs == [PRE] and pc == DONE
        else:
            exp = [PRE, CANCEL, COND]
            if cond != 0:
                exp += [CFG] + ([PER] if cmd == 174 else [])
            exp += [NOTIFY] if cmd == 174 else [H1400C]
            assert addrs == exp, (cmd, q, cond, addrs, exp)
            # cancel cb
            assert seq[1][1] == CB, (cmd, seq[1])
            # cfg arg 0
            if cond != 0:
                ci = addrs.index(CFG); assert seq[ci][1] == 0
            # final notify/handler args
            last = seq[-1]
            if cmd == 174:
                assert last[0] == NOTIFY and last[1] == (a0 & M) and last[2] == 174 and last[3] == 1, last
            else:
                assert last[0] == H1400C and last[1] == (a0 & M) and last[2] == 173, last
            assert pc == DONE
        n += 1

res = {"cases": n,
       "scope": "0x14056 slice 2: cmd>168 stage at 0x140DC (cmd 173/174); others -> 0x140BA",
       "173": "pre_92f2(a2,a3&0xff)? ret : cancel(&0x13F88); cond_81aa()?cfg_9ef0(0); handler_1400c(a0,173)",
       "174": "pre_92f2? ret : cancel(&0x13F88); cond_81aa()?{cfg_9ef0(0);periodic_e20c();}; notify_13f66(a0,174,1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
