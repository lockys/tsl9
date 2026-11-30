import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
COPYSEND = 0x13b4c
STOPS = {COPYSEND, DONE}


def drive(entry, regs0):
    mem = {}
    pc, regs = entry, dict(regs0, sp=SP, gp=GP, ra=DONE)
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return None
        if pc == COPYSEND:
            # read the byte the src pointer points at
            b = mem.get(r["a2"], 0)
            return (r["a0"], r["a1"], r["a3"], b)


random.seed(13666)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    val = random.randrange(256)
    # 0x13F66: send_byte(id, channel, val)
    channel = random.randrange(1 << 32)
    got = drive(0x13f66, {"a0": ident, "a1": channel, "a2": val})
    assert got == (ident, channel, 1, val), got
    # 0x13F7E: send_byte_189(id, val)
    got2 = drive(0x13f7e, {"a0": ident, "a1": val})
    assert got2 == (ident, 189, 1, val), got2
    n += 1
res = {"cases": n, "len": 1, "ch189_entry": "0x13F7E"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
