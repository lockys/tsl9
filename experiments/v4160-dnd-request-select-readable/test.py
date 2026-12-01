import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
LATCH = 0xb6ea; RET = 0xa2e8
GP178 = GP + 178


def drive(branch, value):
    # enter at 0xA2D2 (the request-select tail); a4 = branch, [gp+178] = value
    mem = {GP178 & M: value}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a4": branch, "a0": 0}
    pc, r, _ = run(0xa2d2, regs, mem, stops={LATCH, RET, DONE}, limit=400)
    return pc, (r.get("a0", 0) & M)


random.seed(0xa2d2)
n = 0
for _ in range(20000):
    branch = random.choice([0, 1, 2, 3, random.randrange(256)])
    value = random.randrange(256)
    pc, a0 = drive(branch, value)
    exp = (10 if value else 12) if branch == 3 else (11 if value else 9)
    assert pc == LATCH, (branch, value, hex(pc))      # tail to command latch 0xB6EA
    assert a0 == exp, (branch, value, a0, exp)
    n += 1

res = {"cases": n,
       "scope": "DND pending-request selector 0xA2D2..0xA2E2 (tail inside 0xA204 handler)",
       "mapping": "request = (branch==3) ? (value?10:12) : (value?11:9); value=[gp+178]; "
                  "tail -> command latch 0xB6EA",
       "note": "TSL9-internal DND request codes; NOT a decoded Tesla CAN signal (no TSL9 CAN "
               "spec available; opendbc/flipper-tesla-fsd cover a different device)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
