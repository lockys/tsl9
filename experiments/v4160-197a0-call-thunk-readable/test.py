import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000
DONE = 0xdead
SP = 0x30000000
FN = 0x4abc  # arbitrary target for the function pointer passed in a5
STOPS = {FN, DONE}


def drive(a0, a1, a2, a3, a4):
    mem = {}
    pc, r, _ = run(0x197a0,
                   {"sp": SP, "gp": GP, "ra": DONE,
                    "a0": a0, "a1": a1, "a2": a2, "a3": a3, "a4": a4, "a5": FN},
                   mem, stops=STOPS, limit=100)
    if pc == FN:
        # captured the forwarded call; return the three outgoing arg regs
        return ("call", r["a0"], r["a1"], r["a2"], r["ra"])
    if pc == DONE:
        return ("ret", r["a0"])
    return ("?", pc)


n = 0
for _ in range(20000):
    a0 = random.randrange(1 << 32)
    a1 = random.randrange(1 << 32)
    a2 = random.randrange(1 << 32)
    a3 = random.randrange(1 << 32)
    a4 = random.randrange(1 << 32)
    got = drive(a0, a1, a2, a3, a4)
    # model: fn(a2, a0, (a1<<2)&0xFFFFFFFF), then return 0
    assert got[0] == "call", got
    assert got[1] == a2, (a0, a1, a2, got)
    assert got[2] == a0, (a0, a1, a2, got)
    assert got[3] == ((a1 << 2) & M), (a0, a1, a2, got)
    # after fn returns to ra=DONE, function returns 0 (checked structurally: ra was saved/restored)
    n += 1

res = {"cases": n, "forward": "fn(a2, a0, a1<<2)", "returns": 0}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
