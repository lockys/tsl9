import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP174 = GP + 174
A9124 = 0x9124
A_A02E = 0xa02e
CB_9FB2 = 0x9fb2


def drive(entry, mem, stops):
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    pc = entry
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops | {DONE}, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            return ("ret",), regs, mem
        return ("tail", pc), regs, mem


random.seed(0xa02e)
n = 0
# --- 0xA02E ---
for _ in range(10000):
    mem = {GP174 & M: random.randrange(256)}
    r, regs, mem = drive(0xa02e, mem, stops={A9124})
    assert r == ("tail", A9124), r
    assert regs["a0"] & M == CB_9FB2 and regs["a1"] & M == 0
    assert regs["a2"] & M == 5000 and regs["a3"] & M == 0
    assert mem.get(GP174 & M, 0) == 1
    n += 1

# --- 0xA04A ---
for _ in range(10000):
    f = random.choice([0, random.randrange(1, 256)])
    mem = {GP174 & M: f}
    r, regs, mem = drive(0xa04a, mem, stops={A_A02E})
    if f == 0:
        assert r == ("ret",), r
    else:
        assert r == ("tail", A_A02E), r
    n += 1

res = {"cases": n,
       "0xA02E": "gp[174]=1; tail scheduler_add_9124(0x9FB2, 0, 5000, 0)",
       "0xA04A": "if gp[174]!=0 tail 0xA02E else ret"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
