import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CANCEL = 0x90b0; DEFER = 0x13d48
CONN = 0x2000C400; BED1 = 0x2000BED1
A3CC = 0xa3cc


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(entry, conn4, gate):
    mem = {BED1 & M: gate}
    wr(mem, GP + 84, CONN)
    mem[(CONN + 4) & M] = conn4
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {DONE, CANCEL, DEFER}
    pc, r, _ = run(entry, regs, mem, stops=stops, limit=4000)
    cancels = []
    while pc == CANCEL:
        cancels.append(r["a0"] & M)
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=4000)
    return pc, (r.get("a0", 0) & M), cancels, mem.get(BED1 & M)


random.seed(0xa664)
n = 0

# ---------------- 0xA664 (arm) ----------------
for _ in range(25000):
    f = random.randrange(256); gate = random.randrange(256)
    pc, a0, cancels, bed1 = drive(0xa664, f, gate)
    if (f & 6) == 0:
        assert pc == DONE and cancels == [] and bed1 == gate
    elif ((f & 32) | gate) != 0:
        assert pc == DONE and cancels == [] and bed1 == gate
    else:
        assert cancels == [A3CC], cancels
        assert bed1 == 1
        assert pc == DEFER and a0 == 0
    n += 1

# ---------------- 0xA6AA (disarm) ----------------
for _ in range(15000):
    gate = random.randrange(256)
    pc, a0, cancels, bed1 = drive(0xa6aa, random.randrange(256), gate)
    if gate == 0:
        assert pc == DONE and cancels == [] and bed1 == 0
    else:
        assert cancels == [A3CC], cancels
        assert bed1 == 0
        assert pc == DEFER and a0 == 0
    n += 1

res = {"cases": n,
       "0xA664": "f=conn[4]; if !(f&6) ret; if ((f&32)|[BED1]) ret; [BED1]=1; "
                 "cancel(&0xA3CC); tail 0x13D48(0)",
       "0xA6AA": "if ![BED1] ret; [BED1]=0; cancel(&0xA3CC); tail 0x13D48(0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
