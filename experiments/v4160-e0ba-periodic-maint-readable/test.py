import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000

UNCOND = [0xbd00, 0xfa3c, 0xfd6a, 0xfa4a, 0xfafe, 0xf838, 0xb5c6, 0xb242]
PAIRS = [(0x8440, 0x17344), (0xa968, 0xa6aa), (0xd314, 0xd2ee), (0x181c4, 0x1811a),
         (0xc35a, 0xbd6e), (0xcd44, 0xcc8c), (0xf7d2, 0xf796), (0xf6b0, 0xf688),
         (0xf714, 0xf6ec), (0xf78c, 0xf750), (0xf6e2, 0xf6ba), (0xf746, 0xf71e),
         (0xcc82, 0xcc78), (0xf67e, 0xf672)]
TAIL = 0x13d48
CHECKERS = {c for c, _ in PAIRS}
ALL = set(UNCOND) | {c for c, _ in PAIRS} | {f for _, f in PAIRS} | {TAIL}


def run_e0ba(returns):
    """returns: dict checker_addr -> injected return value."""
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = ALL | {DONE}
    pc = 0xe0ba
    seq = []
    args_17344 = None
    args_1811a = None
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=2000)
        guard += 1; assert guard < 60
        if pc == DONE:
            break
        seq.append(pc)
        if pc == 0x17344:
            args_17344 = (regs["a0"] & M, regs["a1"] & M)
        if pc == 0x1811a:
            args_1811a = (regs["a0"] & M, regs["a1"] & M, regs["a2"] & M)
        if pc == TAIL:
            break    # tail call terminal
        regs["a0"] = returns.get(pc, 0) & M if pc in CHECKERS else 0
        pc = regs["ra"]
    return seq, args_17344, args_1811a


random.seed(0xe0ba)
n = 0
for _ in range(8000):
    returns = {c: random.choice([0, random.randrange(1, 256)]) for c, _ in PAIRS}
    seq, a17344, a1811a = run_e0ba(returns)
    exp = list(UNCOND)
    for c, f in PAIRS:
        exp.append(c)
        if returns[c] != 0:
            exp.append(f)
    exp.append(TAIL)
    assert seq == exp, (returns, seq, exp)
    # spot-check a couple of followup argument lists when they fire
    if returns[0x8440] != 0:
        assert a17344 == (0, 0)
    if returns[0x181c4] != 0:
        assert a1811a == (0, 3, 1)
    n += 1

res = {"cases": n,
       "0xE0BA": "periodic 1Hz maintenance: 8 unconditional handlers (bd00,fa3c,fd6a,fa4a,fafe,f838,"
                 "b5c6,b242), then 14 check->followup pairs (8440->17344(0,0), a968->a6aa, d314->d2ee(0), "
                 "181c4->1811a(0,3,1), c35a->bd6e(0), cd44->cc8c(0,0), f7d2->f796, f6b0->f688, f714->f6ec, "
                 "f78c->f750, f6e2->f6ba, f746->f71e, cc82->cc78(0), f67e->f672(0)), tail 0x13D48(0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
