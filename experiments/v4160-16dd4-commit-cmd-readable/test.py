import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SUBMIT = 0x16cc4
STOPS = {SUBMIT, DONE}


def drive(which):
    mem = {}
    for i in range(4):
        mem[SP + 28 + i] = (DONE >> (8 * i)) & 0xff
    pc, r, _ = run(0x16dd4, {"sp": SP, "gp": GP, "ra": DONE, "a0": which}, mem, stops=STOPS, limit=200)
    if pc == SUBMIT:
        buf = [mem.get(r["a1"] + j, 0) for j in range(r["a2"])]
        w0 = buf[0] | (buf[1] << 8) | (buf[2] << 16) | (buf[3] << 24)
        w1 = buf[4] | (buf[5] << 8) | (buf[6] << 16) | (buf[7] << 24)
        return r["a0"], r["a2"], r["a3"], w0, w1
    return ("done",)


n = 0
for which in list(range(8)) + [random.randrange(1 << 32) for _ in range(5000)]:
    a0, length, a3, w0, w1 = drive(which)
    const = 0x14500399 if which == 1 else (0x39B00370 if which == 2 else 0)
    assert a0 == which and length == 8 and a3 == 1 and w0 == const and w1 == 0, (which, a0, length, a3, hex(w0), w1)
    n += 1
res = {"cases": n, "consts": {"1": "0x14500399", "2": "0x39B00370", "else": 0}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
