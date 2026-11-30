import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C1299E = 0x1299e; C19BF0 = 0x19bf0; C128FE = 0x128fe
SRC1 = 0x19D08   # auipc(0x12aee) + 538
SRC2 = 0x19D68   # auipc(0x12b0c) + 604
BUF = SP - 128 + 4
STOPS = {C1299E, C19BF0, C128FE, DONE}


def drive(op):
    ev = []
    mem = {}
    pc, regs = 0x12ad0, {"sp": SP, "gp": GP, "ra": DONE, "a0": op}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev
        if pc == C1299E:
            ev.append(("1299e",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C19BF0:
            ev.append(("19bf0", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C128FE:
            ev.append(("128fe", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x12ad0 & 0xffff)
n = 0
for op in list(range(0, 4)) + [random.randrange(4, 1 << 32) for _ in range(200)]:
    ev = drive(op)
    if op == 0:
        exp = [("1299e",)]
    elif op == 1:
        exp = [("19bf0", BUF, SRC1, 94), ("128fe", BUF, 94)]
    elif op == 2:
        exp = [("19bf0", BUF, SRC2, 106), ("128fe", BUF, 106)]
    else:
        exp = []
    assert ev == exp, (op, ev, exp)
    n += 1

res = {"cases": n,
       "0x12AD0": "op 0: 0x1299E(); op 1: copy SRC1(94)->buf, 0x128FE(buf,94); op 2: copy SRC2(106)->buf, 0x128FE(buf,106); else nop",
       "SRC1": hex(SRC1), "SRC2": hex(SRC2)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
