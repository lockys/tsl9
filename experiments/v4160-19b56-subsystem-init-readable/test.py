import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P116 = PROV + 116
P116FN = 0x50116
# fixed-arg sub-calls, in call order
C = [0x19142, 0x19076, 0x190c6, 0x1909e, 0x190da, 0x190e6,
     0x19272, 0x19272, 0x19248, 0x19272, 0x19220, 0x19272, 0x197b8]
PADDR = {P116: P116FN}
STOPS = set(C) | {P116FN, DONE}


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive():
    mem = dict(PADDR)
    ev = []
    pc, regs = 0x19b56, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a1": 0}
    struct = None
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            return ev, struct
        if pc == P116FN:
            base = r["a0"]
            struct = [rw(mem, base), rw(mem, base + 4), rw(mem, base + 8), rw(mem, base + 12)]
            ev.append(("p116",)); regs = dict(r, a0=0); pc = r["ra"]
        else:
            ev.append((pc, r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]


ev, struct = drive()

# expected ordered sub-calls with the args the code explicitly materializes
exp = [
    (0x19142, 0x18000000, 1),
    (0x19076, 1, None),
    (0x190c6, 1, None),
    (0x1909e, 0, None),
    (0x190da, 512, None),
    (0x190e6, 1, None),
    (0x19272, None, None),
    (0x19272, None, None),
    (0x19248, 1, None),
    (0x19272, None, None),
    (0x19220, 0, None),
    (0x19272, None, None),
    (0x197b8, None, None),
    ("p116",),
]

assert len(ev) == len(exp), (len(ev), [e[0] for e in ev])
for got, e in zip(ev, exp):
    if e[0] == "p116":
        assert got == ("p116",), got
        continue
    addr, a0e, a1e = e
    assert got[0] == addr, (hex(got[0]), hex(addr))
    if a0e is not None:
        assert got[1] == a0e, (hex(addr), got[1], a0e)
    if a1e is not None:
        assert got[2] == a1e, (hex(addr), got[2], a1e)

# struct built on stack for provider +116: [0x191C6, -1, 0x3E83E80, 0]
assert struct == [0x191C6, 0xFFFFFFFF, 0x3E83E80, 0], [hex(x) for x in struct]

res = {"subcalls": len([e for e in exp if e[0] != "p116"]),
       "struct": ["0x191C6", "0xFFFFFFFF", "0x3E83E80", "0"],
       "p116": "provider+116(&struct)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
