import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
STATE_BLOCK = 0x2000C1D0
AF1C2 = 0xf1c2; A9792 = 0x9792
CASES = [(0xf750, 0x2000BF9C), (0xf796, 0x2000BF9B)]


def run_adapter(entry, v, notify, state_addr):
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": v, "a1": notify}
    stops = {AF1C2, A9792, DONE}
    pc = entry
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            events.append(("ret",)); break
        if pc == AF1C2:
            events.append(("f1c2", regs["a0"] & M, regs["a1"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9792:
            events.append(("9792", regs["a0"] & M)); break
        else:
            raise AssertionError(hex(pc))
    return events, mem.get(state_addr & M)


random.seed(0xf750)
n = 0
for _ in range(15000):
    for entry, addr in CASES:
        v = random.randrange(1 << 16); notify = random.choice([0, 1, random.randrange(256)])
        events, st = run_adapter(entry, v, notify, addr)
        exp = [("f1c2", STATE_BLOCK, 1)]
        if notify != 0:
            exp.append(("9792", v & M))
        else:
            exp.append(("ret",))
        assert events == exp, (hex(entry), v, notify, events, exp)
        assert st == (v & 0xff)
        n += 1

res = {"cases": n,
       "0xF750": "[0x2000BF9C]=v; f1c2(0x2000C1D0,1); if notify tail 9792(v)",
       "0xF796": "[0x2000BF9B]=v; f1c2(0x2000C1D0,1); if notify tail 9792(v)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
