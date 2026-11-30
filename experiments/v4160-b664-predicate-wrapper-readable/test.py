import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C9454 = 0x9454
G = 0x2000C233   # auipc(0xb664) - 1073
STOPS = {C9454, DONE}


def drive_b664(v):
    mem = {G: v & 0xff}
    pc, r, _ = run(0xb664, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=40)
    assert pc == DONE, hex(pc)
    return r["a0"] & M


def drive_9792(flag):
    pc, r, _ = run(0x9792, {"sp": SP, "gp": GP, "ra": DONE, "a0": flag}, {}, stops=STOPS, limit=40)
    assert pc == C9454, hex(pc)
    return r["a0"] & M


random.seed(0xb664 & 0xffff)
n = 0
for _ in range(20000):
    v = random.randrange(256)
    r = drive_b664(v)
    assert r == (1 if (v & 0x60) == 0x40 else 0), (v, r)

    flag = random.choice([0, random.randrange(1, 1 << 32)])
    a0 = drive_9792(flag)
    assert a0 == (250 if flag != 0 else 2), (flag, a0)
    n += 1

res = {"cases": n,
       "0xB664": "return ([0x2000C233] & 0x60) == 0x40",
       "0x9792": "tailcall 0x9454(flag != 0 ? 250 : 2)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
