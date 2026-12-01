import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SUB9C4A = 0x9c4a; ST14122 = 0x14122; ST140DC = 0x140dc; TAB140BA = 0x140ba
BOUNDS = {SUB9C4A, ST14122, ST140DC, TAB140BA}


def model(cmd):
    cmd &= 0xff
    if cmd in (69, 82, 83, 85, 87):
        return SUB9C4A
    if cmd == 168:
        return ST14122
    if cmd > 168:
        return ST140DC
    return TAB140BA


random.seed(0x14056)
n = 0
# exhaustive over all command codes, with random other args
for cmd in range(256):
    for _ in range(40):
        a0 = random.randrange(1 << 32); a2 = random.randrange(1 << 32); a3 = random.randrange(1 << 32)
        regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": cmd, "a2": a2, "a3": a3}
        pc, r, _ = run(0x14056, regs, {}, stops=BOUNDS | {DONE}, limit=4000)
        exp = model(cmd)
        assert pc == exp, (cmd, hex(pc), hex(exp))
        if exp == SUB9C4A:
            # 0x1408E: sub_9c4a(a0=s1=orig a0, a1=cmd, a2=s0=orig a2, a3=s2=orig a3)
            assert (r["a0"] & M) == (a0 & M), (cmd, r["a0"], a0)
            assert (r["a1"] & M) == cmd
            assert (r["a2"] & M) == (a2 & M)
            assert (r["a3"] & M) == (a3 & M)
        n += 1

res = {"cases": n,
       "scope": "entry classifier of 0x14056 (0x14056..0x140BA); full function is 1008 instrs",
       "routing": "cmd in {69,82,83,85,87} -> sub_9c4a(a0,cmd,a2,a3); cmd==168 -> 0x14122; "
                  "cmd>168 -> 0x140DC; else -> 0x140BA jump-table dispatch"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
