import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
LATCH = 0x2000BF0C
A171DE = 0x171de
A9FC8 = 0x9fc8


def rb(mem, a):
    return mem.get(a & M, None)


# --- 0xB6EA ---
random.seed(0xb6ea)
n = 0
for _ in range(5000):
    cmd = random.randrange(1 << 16)
    mem = {}
    pc, regs, _ = run(0xb6ea, {"sp": SP, "gp": GP, "ra": DONE, "a0": cmd},
                      mem, stops={DONE}, limit=200)
    assert pc == DONE
    assert rb(mem, LATCH) == (cmd & 0xff)
    n += 1

# --- 0xB6F4 ---
for _ in range(20000):
    cmd = random.choice([0, 1, 11, 12, 17, 18, 19, random.randrange(256)])
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": cmd}
    stops = {A171DE, A9FC8, DONE}
    pc = 0xb6f4
    calls = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 10
        if pc == DONE:
            break
        if pc == A171DE:
            calls.append(("171de", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9FC8:
            calls.append(("9fc8",)); regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    valid = ((cmd - 1) & 0xff) <= 17
    if not valid:
        assert calls == [] and rb(mem, LATCH) is None, (cmd, calls)
    else:
        exp = [("171de", cmd)]
        if cmd <= 11 or cmd == 18:
            exp.append(("9fc8",))
        assert calls == exp, (cmd, calls, exp)
        assert rb(mem, LATCH) == (cmd & 0xff)
    n += 1

res = {"cases": n,
       "0xB6EA": "[0x2000BF0C] = (uint8)cmd",
       "0xB6F4": "if (cmd-1)&0xFF > 17 ret; sub_171de(cmd); if cmd<=11||cmd==18 0x9FC8(); [0x2000BF0C]=cmd"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
