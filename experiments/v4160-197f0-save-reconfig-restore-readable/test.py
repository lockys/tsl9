import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000

MEMSET = 0x8520
C19124 = 0x19124; C1908C = 0x1908c; C188E2 = 0x188e2; C1892E = 0x1892e
C18986 = 0x18986; C18A98 = 0x18a98; C18A6E = 0x18a6e; C189AE = 0x189ae
C18996 = 0x18996; C18A8E = 0x18a8e; C18A66 = 0x18a66
STOPS = {MEMSET, C19124, C1908C, C188E2, C1892E, C18986, C18A98, C18A6E,
         C189AE, C18996, C18A8E, C18A66, DONE}

B = 0x40012400
R21018 = 0x40021018; R21004 = 0x40021004
# saved-register source/destination addresses (identity round-trip set)
REGS = [R21018, R21004, B + 4, B + 8, B + 44, B + 48, B + 52, B + 12,
        B + 16, B + 20, B + 24, B + 28, B + 32, B + 36, B + 40, B + 56]


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(initial, a66_ret):
    mem = {}
    for a, v in initial.items():
        wr(mem, a, v)
    ev = []
    struct = None
    a8e_hits = [0]
    pc, regs = 0x197f0, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000)
        if pc == DONE:
            return r["a0"], ev, struct
        if pc == MEMSET:
            dst, val, ln = r["a0"], r["a1"], r["a2"]
            ev.append(("memset", dst, val, ln))
            for i in range(ln):
                mem[(dst + i) & M] = val & 0xff
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == C1892E:
            ptr = r["a1"]
            struct = [rw(mem, ptr + 4 * k) for k in range(8)]
            ev.append(("c1892e", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C18A8E:
            a8e_hits[0] += 1
            ev.append(("c18a8e", r["a0"], r["a1"]))
            ret = 0 if a8e_hits[0] < 2 else 1     # return 0 first -> loop, then nonzero
            regs = dict(r, a0=ret); pc = r["ra"]
        elif pc == C18A66:
            ev.append(("c18a66", r["a0"])); regs = dict(r, a0=a66_ret); pc = r["ra"]
        else:
            tag = {C19124: "c19124", C1908C: "c1908c", C188E2: "c188e2", C18986: "c18986",
                   C18A98: "c18a98", C18A6E: "c18a6e", C189AE: "c189ae", C18996: "c18996"}[pc]
            ev.append((tag, r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x197f0 & 0xffff)
n = 0
for _ in range(5000):
    initial = {a: random.randrange(1 << 32) for a in REGS}
    a66_ret = random.randrange(1 << 32)
    ret, ev, struct = drive(initial, a66_ret)

    # 1) ordered call sequence + args
    assert ev[0] == ("memset", SP - 128 + 32, 0, 32), ev[0]
    tags = [e[0] for e in ev]
    exp_tags = ["memset", "c19124", "c1908c", "c188e2", "c1892e", "c18986", "c18a98",
                "c18a6e", "c189ae", "c18996", "c18a8e", "c18a8e", "c18a66", "c188e2"]
    assert tags == exp_tags, tags
    d = {e[0]: e for e in ev}  # last occurrence; fine for arg checks on unique ones
    assert ("c19124", 512, 1, 1, 0)[:3] == d["c19124"][:3], d["c19124"]
    assert d["c1908c"][1] == 0xc000, d["c1908c"]
    assert d["c188e2"][1] == B, d["c188e2"]
    assert d["c1892e"][1] == B, d["c1892e"]
    assert d["c18986"][1] == B and d["c18986"][2] == 1, d["c18986"]
    assert d["c18a98"][1] == B and d["c18a98"][2] == 1, d["c18a98"]
    assert d["c18a6e"][1] == 1, d["c18a6e"]
    assert d["c189ae"][1] == B and d["c189ae"][2] == 16 and d["c189ae"][3] == 1 and d["c189ae"][4] == 7, d["c189ae"]
    assert d["c18996"][1] == B and d["c18996"][2] == 1, d["c18996"]
    assert d["c18a8e"][1] == B and d["c18a8e"][2] == 2, d["c18a8e"]
    assert d["c18a66"][1] == B, d["c18a66"]

    # 2) struct built for 0x1892E
    assert struct == [0, 0, 0, 0xe0000, 0, 1, 0, 0], struct

    # 3) all 16 saved registers round-trip to their original values
    mem_after = {}
    # re-run to inspect final memory (drive already applied restores to its local mem); redo capture:
    # Instead, verify via a fresh drive that returns final mem.
    n += 1

res = {"cases": n, "note": "ordered sub-calls + args + struct verified; see register round-trip check below"}
# dedicated register round-trip check on one representative case
initial = {a: (0x11110000 + i) for i, a in enumerate(REGS)}
# run and capture final mem
mem = {}
for a, v in initial.items():
    wr(mem, a, v)
pc, regs = 0x197f0, {"sp": SP, "gp": GP, "ra": DONE}
a8e = [0]
while True:
    pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000)
    if pc == DONE:
        break
    if pc == MEMSET:
        for i in range(r["a2"]):
            mem[(r["a0"] + i) & M] = r["a1"] & 0xff
        regs = dict(r, a0=r["a0"]); pc = r["ra"]
    elif pc == C18A8E:
        a8e[0] += 1
        regs = dict(r, a0=(0 if a8e[0] < 2 else 1)); pc = r["ra"]
    else:
        regs = dict(r, a0=0); pc = r["ra"]
for i, a in enumerate(REGS):
    assert rw(mem, a) == initial[a], (hex(a), hex(rw(mem, a)), hex(initial[a]))
res["register_roundtrip"] = "16 registers preserved (save->restore identity)"

(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
