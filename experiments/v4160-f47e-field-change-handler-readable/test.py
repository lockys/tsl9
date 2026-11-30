import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
FLAG = 0x20005100
STATE = 0x20005200
CB = 0xC0DEE          # even callback stub
STATE_BLOCK = 0x2000C1D0
A9792 = 0x9792; A90B0 = 0x90b0; AF1C2 = 0xf1c2; A13D48 = 0x13d48


def run_f47e(newval, notify, mode, flag0):
    mem = {FLAG & M: flag0 & 0xff, STATE & M: 0xAB}
    regs = {"sp": SP, "gp": GP, "ra": DONE,
            "a0": FLAG, "a1": STATE, "a2": newval, "a3": notify, "a4": mode, "a5": CB}
    stops = {CB, A9792, A90B0, AF1C2, A13D48, DONE}
    pc = 0xf47e
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1500)
        guard += 1; assert guard < 20
        if pc == DONE:
            events.append(("ret",)); break
        if pc == CB:
            events.append(("cb", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9792:
            events.append(("9792", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A90B0:
            events.append(("cancel", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == AF1C2:
            events.append(("f1c2", regs["a0"] & M, regs["a1"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A13D48:
            events.append(("13d48", regs["a0"] & M)); break
        else:
            raise AssertionError(hex(pc))
    return events, mem.get(STATE & M), mem.get(FLAG & M)


def model(newval, notify, mode, flag0):
    nv = newval & 0xFF
    flag = flag0 & 0xff
    events = []
    if newval != 0:
        if mode == 0:
            flag = 0
            events.append(("cb", 0))
    else:
        events.append(("f1c2", STATE_BLOCK, 1))
        if mode == 0:
            events.append(("cancel", CB))
    if notify != 0:
        events.append(("9792", newval & M))
    events.append(("13d48", 0))
    return events, nv, flag


random.seed(0xf47e)
n = 0
for _ in range(40000):
    newval = random.choice([0, 1, 2, random.randrange(256)])
    notify = random.choice([0, 1, random.randrange(256)])
    mode = random.choice([0, 1, random.randrange(256)])
    flag0 = random.randrange(256)
    got = run_f47e(newval, notify, mode, flag0)
    exp = model(newval, notify, mode, flag0)
    assert got == exp, (newval, notify, mode, flag0, got, exp)
    n += 1

res = {"cases": n,
       "0xF47E": "*stateptr=newval; if newval!=0 {if mode==0 *flagptr=0, cb(0)} else {f1c2(0x2000C1D0,1); "
                 "if mode==0 cancel_90b0(cb)}; if notify 9792(newval); tail 13d48(0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
