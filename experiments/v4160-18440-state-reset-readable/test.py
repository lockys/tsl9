import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C17C4E = 0x17c4e
# globals (auipc-computed, base = pc + 0x1FFF4000) in the 0x2000C9xx region
G_932 = 0x2000C932   # byte, cleared unconditionally
G_920 = 0x2000C920   # word, cleared unconditionally (and again in branch)
GATE  = 0x2000C944   # byte, tested; cleared in branch
STOPS = {C17C4E, DONE}


def rb(mem, a):
    return mem.get(a, 0) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(flags, gate, pre920, pre932):
    mem = {}
    mem[GATE] = gate & 0xff
    mem[G_932] = pre932 & 0xff
    for i in range(4):
        mem[(G_920 + i) & M] = (pre920 >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0x18440, {"sp": SP, "gp": GP, "ra": DONE, "a0": flags}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C17C4E:
            ev.append(("17c4e",)); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x18440 & 0xffff)
n = 0
for _ in range(20000):
    flags = random.randrange(1 << 32)
    gate = random.randrange(256)
    pre920 = random.randrange(1, 1 << 32)
    pre932 = random.randrange(1, 256)
    ev, mem = drive(flags, gate, pre920, pre932)

    # unconditional: clear byte 0x2000C932 and word 0x2000C920, then call 0x17C4E
    assert rb(mem, G_932) == 0, rb(mem, G_932)
    assert rw(mem, G_920) == 0, hex(rw(mem, G_920))

    branch = (gate != 0) and (flags & 2)
    if branch:
        assert ev == [("17c4e",), ("17c4e",)], ev
        assert rb(mem, GATE) == 0, rb(mem, GATE)   # gate cleared in branch
    else:
        assert ev == [("17c4e",)], ev
        assert rb(mem, GATE) == (gate & 0xff), (rb(mem, GATE), gate)  # untouched
    n += 1

res = {"cases": n,
       "always": "[0x2000C932]=0; [0x2000C920]=0; call 0x17C4E",
       "if gate(0x2000C944)!=0 && (flags&2)": "[0x2000C944]=0; [0x2000C920]=0; tailcall 0x17C4E"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
