import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF98 = 0x2000BF98; BF9D = 0x2000BF9D; BF9F = 0x2000BF9F; BFA2 = 0x2000BFA2
BFA1 = 0x2000BFA1
A9792 = 0x9792; AF47E = 0xf47e
CB_F4D0 = 0xf4d0


def call_get(entry, addr):
    v = random.randrange(256)
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {addr & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v, (hex(entry), v, r["a0"])


random.seed(0xf672)
n = 0
for _ in range(5000):
    call_get(0xf67e, BF98)
    call_get(0xf6b0, BF9D)
    call_get(0xf6e2, BF9F)
    call_get(0xf714, BFA2)
    n += 4
    # 0xF672 setter
    v = random.randrange(1 << 16)
    mem = {}
    pc, regs, _ = run(0xf672, {"sp": SP, "gp": GP, "ra": DONE, "a0": v}, mem, stops={A9792, DONE}, limit=200)
    assert pc == A9792, hex(pc)          # tail
    assert mem.get(BF98 & M) == (v & 0xff)
    n += 1

# --- 0xF688 adapter: tail 0xF47E(0xBFA1, 0xBF9D, newval, notify, [0xBF9F], 0xF4D0) ---
for _ in range(10000):
    newval = random.randrange(1 << 16); notify = random.randrange(1 << 16)
    mode = random.randrange(256)
    mem = {BF9F & M: mode}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": newval, "a1": notify}
    pc, regs, _ = run(0xf688, regs, mem, stops={AF47E, DONE}, limit=300)
    assert pc == AF47E, hex(pc)          # tail
    assert regs["a0"] & M == BFA1
    assert regs["a1"] & M == BF9D
    assert regs["a2"] & M == (newval & M)
    assert regs["a3"] & M == (notify & M)
    assert regs["a4"] & M == mode
    assert regs["a5"] & M == CB_F4D0
    n += 1

res = {"cases": n,
       "0xF672": "[0x2000BF98]=v; tail 0x9792()",
       "0xF67E/0xF6B0/0xF6E2/0xF714": "state getters ([0x2000BF98]/[0x9D]/[0x9F]/[0xA2])",
       "0xF688": "tail 0xF47E(0x2000BFA1, 0x2000BF9D, newval, notify, [0x2000BF9F], 0xF4D0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
