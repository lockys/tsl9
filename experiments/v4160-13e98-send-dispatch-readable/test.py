import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SEND = 0x8a56; COPYSEND = 0x13b4c
STOPS = {SEND, COPYSEND, DONE}


def drive(ident, channel, src, length):
    mem = {}
    pc, regs = 0x13e98, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": ident, "a1": channel, "a2": src, "a3": length}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("none",)
        if pc == SEND:
            return ("send", r["a0"], r["a1"], r["a2"], r["a3"])
        if pc == COPYSEND:
            return ("copysend", r["a0"], r["a1"], r["a2"], r["a3"])


random.seed(13098)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    channel = random.randrange(1 << 32)
    src = 0 if random.random() < 0.4 else (0x20060000 + random.randrange(1 << 16))
    length = 0 if random.random() < 0.4 else random.randrange(1, 256)
    got = drive(ident, channel, src, length)
    if src != 0 and length != 0:
        exp = ("copysend", ident, channel, src, length)
    else:
        exp = ("send", ident, channel, src, length)
    assert got == exp, (src, length, got, exp)
    n += 1
res = {"cases": n, "copysend": "0x13B4C", "send": "0x8A56"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
