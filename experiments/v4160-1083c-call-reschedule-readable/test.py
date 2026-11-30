import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C820C = 0x820c; C9124 = 0x9124
CBFN = 0x7100   # the function pointer passed in a0
SCHED = 0x107C0  # auipc(0x1085a) - 154
STOPS = {CBFN, C820C, C9124, DONE}


def drive(arg, r_cb):
    mem = {}
    ev = []
    pc, regs = 0x1083c, {"sp": SP, "gp": GP, "ra": DONE, "a0": CBFN, "a1": arg}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, r["a0"] & M
        if pc == CBFN:
            ev.append(("cb", r["a0"])); regs = dict(r, a0=r_cb); pc = r["ra"]
        elif pc == C820C:
            ev.append(("820c", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C9124:
            ev.append(("9124", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x1083c & 0xffff)
n = 0
for _ in range(20000):
    arg = random.randrange(1 << 32)
    r_cb = random.choice([0, random.randrange(1, 1 << 32)])
    ev, ret = drive(arg, r_cb)

    exp = [("cb", arg)]
    if (r_cb & M) != 0:
        exp.append(("820c", 0))
        exp.append(("9124", SCHED, 0, 2000, 0))
    assert ev == exp, (arg, r_cb, ev, exp)
    assert ret == (r_cb & M), (r_cb, ret)
    n += 1

res = {"cases": n,
       "logic": "r = cb(arg); if r != 0: 0x820C(0); 0x9124(0x107C0, 0, 2000, 0); return r"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
