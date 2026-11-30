import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BFA7 = 0x2000BFA7
CONN = 0x20005000
AB254 = 0xb254; ADE82 = 0xde82; AB520 = 0xb520; A167A6 = 0x167a6


def run_f0d0(conn4, state0):
    mem = {(CONN + 4) & M: conn4 & 0xff, BFA7 & M: state0 & 0xff}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": CONN}
    stops = {AB254, ADE82, AB520, A167A6, DONE}
    pc = 0xf0d0
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1500)
        guard += 1; assert guard < 15
        if pc == DONE:
            term = ("ret",); break
        if pc == AB254:
            events.append(("b254", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == ADE82:
            events.append(("de82", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == AB520:
            events.append("b520"); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A167A6:
            term = ("167a6", regs["a0"] & M); break
        else:
            raise AssertionError(hex(pc))
    return term, events, mem.get(BFA7 & M, 0)


def model(conn4, state0):
    role = (conn4 >> 4) & 0xF
    state0 &= 0xff
    if ((role - 1) & 0xFF) > 14:
        return ("ret",), [], state0
    new = 0 if role == 15 else (1 if ((1 << role) & 0x6ADA) else 0)
    if state0 == new:
        return ("ret",), [], state0
    events = []
    if new != 0:
        events = [("b254", 0), ("de82", 100)]
        return ("167a6", 93), events, new
    else:
        if role != 10 and role != 15:
            events = ["b520"]
        return ("167a6", 92), events, new


random.seed(0xf0d0)
n = 0
for _ in range(40000):
    conn4 = random.randrange(256)
    state0 = random.choice([0, 1, random.randrange(256)])
    got = run_f0d0(conn4, state0)
    exp = model(conn4, state0)
    assert got == exp, (conn4, state0, got, exp)
    n += 1

res = {"cases": n,
       "0xF0D0": "role=conn[4]>>4; if (role-1)&0xFF>14 ret; new=role==15?0:((1<<role)&0x6ADA?1:0); "
                 "if [0x2000BFA7]==new ret; [0x2000BFA7]=new; if new: b254(0),de82(100),tail 167a6(93); "
                 "else: if role!=10&&role!=15 b520(); tail 167a6(92)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
