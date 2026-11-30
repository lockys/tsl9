import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
P372 = 0x40000 + 372        # [0x40174]
STUB = 0xC0372


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


random.seed(0x8b6e)
n = 0
for _ in range(20000):
    val = random.randrange(1 << 32)
    mem = {}
    wr(mem, P372, STUB)
    pc, regs, _ = run(0x8b6e, {"sp": SP, "gp": GP, "ra": DONE, "a0": val},
                      mem, stops={STUB, DONE}, limit=500)
    # provider+372 is a plain call (not tail); we stop at the stub to inspect args
    assert pc == STUB, hex(pc)
    assert regs["a0"] & M == 773, ("opcode", regs["a0"])
    assert regs["a1"] & M == 1, ("len", regs["a1"])
    ptr = regs["a2"] & M
    assert mem.get(ptr & M, None) == (val & 0xff), ("byte", mem.get(ptr & M), val & 0xff)
    n += 1

res = {"cases": n, "0x8B6E": "provider_372(773, 1, &(uint8)val)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
