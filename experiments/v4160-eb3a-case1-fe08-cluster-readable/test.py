import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
A155D0 = 0x155d0; AA9DE = 0xa9de; AFDF6 = 0xfdf6

n = 0
# --- 0xEB3A (case 1): tail 0x155d0(255) ---
for _ in range(5000):
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "s0": 0, "s1": 0, "s2": 0}
    pc, regs, _ = run(0xeb3a, regs, {}, stops={A155D0, DONE}, limit=300)
    assert pc == A155D0, hex(pc)
    assert regs["a0"] & M == 255
    n += 1

# --- 0xFE08: r=0xa9de(); tail 0xfdf6(r==0?1:0) ---
random.seed(0xfe08)
for _ in range(10000):
    r = random.choice([0, random.randrange(1, 1 << 32)])
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {AA9DE, AFDF6, DONE}
    pc = 0xfe08
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, {}, stops=stops, limit=300)
        guard += 1; assert guard < 10
        if pc == AA9DE:
            regs["a0"] = r & M; pc = regs["ra"]
        elif pc == AFDF6:
            assert regs["a0"] & M == (1 if (r & M) == 0 else 0)
            break
        else:
            raise AssertionError(hex(pc))
    n += 1

res = {"cases": n,
       "0xEB3A": "tail 0x155D0(255)",
       "0xFE08": "r=0xA9DE(); tail 0xFDF6(r==0?1:0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
