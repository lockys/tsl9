import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
Q = 0x16994; A = 0x16a7c; FIN = 0x16a30
STOPS = {Q, A, FIN, DONE}


def drive(which, q_ret):
    mem = {}
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0x16b0a, {"sp": SP, "gp": GP, "ra": DONE, "a0": which}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev + [("ret",)]
        if pc == Q:
            ev.append(("q", r["a0"], r["a1"])); regs = dict(r, a0=q_ret); pc = r["ra"]
        elif pc == A:
            ev.append(("a", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == FIN:
            ev.append(("fin", r["a0"], r["a1"], r["a2"])); return ev


random.seed(0x16b0a & 0xffff)
n = 0
for _ in range(20000):
    which = random.randrange(1 << 32)
    q_ret = random.randrange(1 << 32)
    ev = drive(which, q_ret)
    exp = [("q", which, 44)]
    if q_ret & 1:
        exp.append(("a", which, 97))
    if q_ret & 2:
        exp.append(("a", which, 113))
    exp.append(("fin", which, 44, 0))
    assert ev == exp, (which, q_ret, ev, exp)
    n += 1
res = {"cases": n, "query": "0x16994(which,44)", "bits": "1->97, 2->113", "fin": "0x16A30"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
