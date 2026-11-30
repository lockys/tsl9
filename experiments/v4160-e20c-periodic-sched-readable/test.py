import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
A9124 = 0x9124
CB_E0BA = 0xe0ba

n = 0
for _ in range(5000):
    mem = {}
    pc, regs, _ = run(0xe20c, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0},
                      mem, stops={A9124, DONE}, limit=300)
    assert pc == A9124, hex(pc)   # tail
    assert regs["a0"] & M == CB_E0BA, hex(regs["a0"])
    assert regs["a1"] & M == 0
    assert regs["a2"] & M == 1000
    assert regs["a3"] & M == 0
    n += 1

res = {"cases": n, "0xE20C": "tail scheduler_add_9124(0xE0BA, 0, 1000, 0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
