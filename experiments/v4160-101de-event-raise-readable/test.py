import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CBD6E = 0xbd6e; CCC8C = 0xcc8c; CF688 = 0xf688; CF6BA = 0xf6ba; C1016E = 0x1016e
GP84 = GP + 84
FLAG = {0: GP + 304, 1: GP + 305, 2: GP + 306, 3: GP + 307}
PTR = 0x20005C00
STOPS = {CBD6E, CCC8C, CF688, CF6BA, C1016E, DONE}
# (struct offset, mask) per type
COND = {0: (3, 0xC0), 1: (1, 0x3), 2: (6, 0x20), 3: (7, 0x40)}


def drive(typ, b1, b3, b6, b7):
    mem = {}
    for i in range(4):
        mem[(GP84 + i) & M] = (PTR >> (8 * i)) & 0xff
    mem[PTR + 1] = b1 & 0xff; mem[PTR + 3] = b3 & 0xff
    mem[PTR + 6] = b6 & 0xff; mem[PTR + 7] = b7 & 0xff
    ev = []
    pc, regs = 0x101de, {"sp": SP, "gp": GP, "ra": DONE, "a0": typ}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, {k: mem.get(v, 0) & 0xff for k, v in FLAG.items()}
        if pc == C1016E:
            ev.append(("1016e", r["a0"])); return ev, {k: mem.get(v, 0) & 0xff for k, v in FLAG.items()}
        tag = {CBD6E: "bd6e", CCC8C: "cc8c", CF688: "f688", CF6BA: "f6ba"}[pc]
        ev.append((tag, r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]


HANDLER = {0: "bd6e", 1: "cc8c", 2: "f688", 3: "f6ba"}
HARGS = {0: (1, 0), 1: (1, 0), 2: (1, 1), 3: (1, 1)}

random.seed(0x101de & 0xffff)
n = 0
for _ in range(20000):
    typ = random.choice([0, 1, 2, 3, random.randrange(4, 256)])
    b1 = random.randrange(256); b3 = random.randrange(256)
    b6 = random.randrange(256); b7 = random.randrange(256)
    ev, flags = drive(typ, b1, b3, b6, b7)

    bytes_by_off = {1: b1, 3: b3, 6: b6, 7: b7}
    expg = {0: 0, 1: 0, 2: 0, 3: 0}
    if typ in COND:
        off, mask = COND[typ]
        if bytes_by_off[off] & mask:
            a0e, a1e = HARGS[typ]
            exp = [(HANDLER[typ], a0e, a1e), ("1016e", 0)]
            expg[typ] = 1
        else:
            exp = []
    else:
        exp = []
    assert ev == exp, (typ, b1, b3, b6, b7, ev, exp)
    assert flags == expg, (typ, flags, expg)
    n += 1

res = {"cases": n,
       "dispatch": "type 0..3: if (struct[off]&mask) set gp[304+type]=1, run immediate handler, tailcall pump 0x1016E",
       "cond": {"0": "struct[3]&0xC0 -> 0xBD6E", "1": "struct[1]&3 -> 0xCC8C(1,0)",
                "2": "struct[6]&0x20 -> 0xF688(1,1)", "3": "struct[7]&0x40 -> 0xF6BA(1,1)"}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
