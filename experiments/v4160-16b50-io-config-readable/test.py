import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
WRITE = 0x168de
STOPS = {WRITE, DONE}
# local buffer bytes (gap bytes read as 0 from a zeroed stack / rv.py mem)
BUF = [0x20, 0x24, 0, 0, 0xff, 0xe0, 0x00, 0x00]


def drive(which, idx):
    # zero the stack region the buffer lives in so gap bytes are deterministic (0)
    mem = {SP - 64 + i: 0 for i in range(80)}
    for i in range(4):
        mem[SP + 28 + i] = (DONE >> (8 * i)) & 0xff
    pc, r, _ = run(0x16b50, {"sp": SP, "gp": GP, "ra": DONE, "a0": which, "a1": idx},
                   mem, stops=STOPS, limit=200)
    if pc == WRITE:
        payload = [mem.get(r["a2"] + j, 0) for j in range(r["a3"])]
        return r["a0"], r["a1"], r["a3"], payload
    return ("done",)


n = 0
for _ in range(20000):
    which = random.randrange(1 << 32)
    idx = random.randrange(8)
    a0, sel, length, payload = drive(which, idx)
    assert a0 == which and length == 4, (which, idx)
    assert sel == BUF[idx], (idx, sel)
    assert payload == [0xff, 0xe0, 0x00, 0x00], payload
    n += 1
res = {"cases": n, "selectors": "buf[idx] of {0x20,0x24,..}", "payload": "ff e0 00 00"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
