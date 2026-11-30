import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
COPY = 0xe04c
# six preset builders, treated as verified boundaries here
BUILD = {0x1316a: "A", 0x12e86: "B", 0x12f18: "C", 0x12f7a: "D", 0x13084: "E", 0x13108: "F"}
PADDR = {PROV + 76: COPY}
STOPS = set(PADDR.values()) | set(BUILD) | {DONE}

# slot -> (ram, storage, n)
SLOT = {
    "A": (0x2000c29c, 0x08077a00, 112),
    "B": (0x2000c494, 0x08077900, 256),
    "C": (0x2000c30c, 0x08077800, 256),
    "D": (0x2000c594, 0x08077700, 256),
    "E": (0x2000c694, 0x08077600, 256),
    "F": (0x2000c40c, 0x08077500, 133),
}


def model(sto):
    out = []
    A = sto["A"]
    for i in range(4):
        if ((A[12 + i] - 32) & 0xff) > 94:
            out.append("A"); break
    for s in ("B", "C", "D", "E"):
        if sto[s][255] != 90:
            out.append(s)
    if sto["F"][132] != 90:
        out.append("F")
    return out


def drive(pc, regs, mem):
    builds = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000)
        if pc == DONE:
            return builds
        if pc == COPY:
            a0, a1, a2 = r["a0"], r["a1"], r["a2"]
            for j in range(a2):
                mem[a0 + j] = mem.get(a1 + j, 0)
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc in BUILD:
            builds.append(BUILD[pc])
            regs = dict(r, a0=0); pc = r["ra"]


random.seed(1312)
n = 0
for _ in range(20000):
    mem = dict(PADDR)
    mem[GP + 84] = 0x20010000
    sto = {}
    for s, (ram, st, ln) in SLOT.items():
        # bias markers so both valid/invalid branches get exercised
        buf = [random.randrange(256) for _ in range(ln)]
        if s != "A" and random.random() < 0.5:
            buf[-1 if s != "F" else 132] = 90  # F marker at 132, others at last byte (255)
        if s == "A":
            # sometimes make tag printable
            if random.random() < 0.5:
                for k in range(12, 16):
                    buf[k] = random.randrange(32, 127)
        sto[s] = buf
        for i, b in enumerate(buf):
            mem[st + i] = b
    builds = drive(0x131c2, {"sp": SP, "gp": GP, "ra": DONE}, mem)
    exp = model(sto)
    assert builds == exp, (builds, exp)
    # verify copies landed in RAM
    for s, (ram, st, ln) in SLOT.items():
        assert [mem[ram + i] for i in range(ln)] == sto[s]
    n += 1
res = {"cases": n, "slots": list(SLOT), "builders": list(BUILD.values())}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
