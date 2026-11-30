import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
Q = 0x1069e; A820C = 0x820c; FWD = 0xae0e
STOPS = {Q, A820C, FWD, DONE}


def drive(arg, q_ret):
    mem = {}
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0xb05c, {"sp": SP, "gp": GP, "ra": DONE, "a0": arg}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev + [("ret",)]
        if pc == Q:
            ev.append(("q", r["a0"])); regs = dict(r, a0=q_ret); pc = r["ra"]
        elif pc == A820C:
            ev.append(("820c", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == FWD:
            ev.append(("fwd", r["a0"])); return ev


random.seed(0xb05c & 0xffff)
n = 0
for _ in range(20000):
    arg = random.randrange(1 << 32)
    q_ret = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
    ev = drive(arg, q_ret)
    if q_ret == 0:
        assert ev == [("q", arg), ("ret",)], ev
    else:
        assert ev == [("q", arg), ("820c", 2), ("fwd", arg)], ev
    n += 1
res = {"cases": n, "logic": "q_1069E(arg) ? (820C(2); AE0E(arg)) : return"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
