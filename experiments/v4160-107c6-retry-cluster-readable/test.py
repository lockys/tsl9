import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1074C = 0x1074c; C820C = 0x820c; C9124 = 0x9124
CBFN = 0x7000   # function pointer passed to 0x107C6 in a3
CTRP = 0x20006600
FLAG = 0x2000BFB8
SCHED_1061C = 0x1061C
STOPS = {C1074C, C820C, C9124, CBFN, DONE}


# ---- 0x107C0: tail 0x1074C(0) ----
def drive_107c0():
    pc, r, _ = run(0x107c0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {}, stops=STOPS, limit=60)
    return pc, (r["a0"] & M if pc == C1074C else None)


# ---- 0x107C6(counter, limit, state, cb, cb_arg) ----
def drive_107c6(ctr0, limit, state, cb_arg, r_cb):
    mem = {CTRP: ctr0 & 0xff}
    ev = []
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": CTRP, "a1": limit, "a2": state, "a3": CBFN, "a4": cb_arg}
    pc = 0x107c6
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret",), ev, mem.get(CTRP, 0) & 0xff
        if pc == CBFN:
            ev.append(("cb", r["a0"])); regs = dict(r, a0=r_cb); pc = r["ra"]
        elif pc == C820C:
            ev.append(("820c", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C1074C:
            ev.append(("1074c", r["a0"])); return ("tail1074c",), ev, mem.get(CTRP, 0) & 0xff


# ---- 0x10816(secs): [FLAG]=1; schedule 0x1061C after max(secs,1)*1000 ----
def drive_10816(secs):
    mem = {}
    pc, r, _ = run(0x10816, {"sp": SP, "gp": GP, "ra": DONE, "a0": secs}, mem, stops=STOPS, limit=60)
    assert pc == C9124, hex(pc)
    return r["a0"], r["a1"], r["a2"], r["a3"], mem.get(FLAG, 0) & 0xff


random.seed(0x107c6 & 0xffff)
# 0x107C0
pc, a0 = drive_107c0()
assert pc == C1074C and a0 == 0, (hex(pc), a0)

n = 0
for _ in range(20000):
    ctr0 = random.randrange(256)
    limit = random.randrange(1, 256)
    state = random.randrange(256)
    cb_arg = random.randrange(1 << 32)
    r_cb = random.choice([0, random.randrange(1, 1 << 32)])
    end, ev, ctr1 = drive_107c6(ctr0, limit, state, cb_arg, r_cb)

    exp = [("cb", cb_arg)]
    if (r_cb & M) == 0:
        exp_ctr = 0; exp_end = ("ret",)
    else:
        inc = (ctr0 + 1) & 0xff
        if inc >= limit:
            exp.append(("820c", 0)); exp.append(("1074c", state))
            exp_ctr = 0; exp_end = ("tail1074c",)
        else:
            exp_ctr = inc; exp_end = ("ret",)
    assert ev == exp and end == exp_end and ctr1 == exp_ctr, (ctr0, limit, state, r_cb, ev, exp, ctr1, exp_ctr)
    n += 1

# 0x10816
for secs in [0, 1, 2, 5, 100]:
    a0, a1, a2, a3, flag = drive_10816(secs)
    t = max(secs, 1)
    assert a0 == SCHED_1061C and a1 == 0 and a2 == (t * 1000) & M and a3 == 0 and flag == 1, (secs, a0, a2, flag)

res = {"cases": n,
       "0x107C0": "tailcall 0x1074C(0)",
       "0x107C6": "r=cb(arg); if r==0 [ctr]=0; else inc=([ctr]+1)&255; if inc>=limit: [ctr]=0,0x820C(0),tail 0x1074C(state); else [ctr]=inc",
       "0x10816": "[0x2000BFB8]=1; 0x9124(0x1061C,0,max(secs,1)*1000,0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
