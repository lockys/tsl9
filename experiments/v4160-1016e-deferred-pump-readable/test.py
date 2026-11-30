import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CB6A8 = 0xb6a8; C9124 = 0x9124; CBD6E = 0xbd6e; CCC8C = 0xcc8c; CF688 = 0xf688; CF6BA = 0xf6ba
SELF = 0x1016E   # auipc(0x10182) - 20
G = {304: GP + 304, 305: GP + 305, 306: GP + 306, 307: GP + 307}
STOPS = {CB6A8, C9124, CBD6E, CCC8C, CF688, CF6BA, DONE}


def drive(r_b6a8, g304, g305, g306, g307):
    mem = {G[304]: g304 & 0xff, G[305]: g305 & 0xff, G[306]: g306 & 0xff, G[307]: g307 & 0xff}
    ev = []
    pc, regs = 0x1016e, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, {k: mem.get(v, 0) & 0xff for k, v in G.items()}
        if pc == CB6A8:
            ev.append(("b6a8",)); regs = dict(r, a0=r_b6a8); pc = r["ra"]
        elif pc == C9124:
            ev.append(("9124", r["a0"], r["a1"], r["a2"], r["a3"])); return ev, {k: mem.get(v, 0) & 0xff for k, v in G.items()}
        elif pc == CBD6E:
            ev.append(("bd6e",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == CCC8C:
            ev.append(("cc8c", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == CF688:
            ev.append(("f688", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == CF6BA:
            ev.append(("f6ba", r["a0"], r["a1"])); return ev, {k: mem.get(v, 0) & 0xff for k, v in G.items()}


random.seed(0x1016e & 0xffff)
n = 0
for _ in range(20000):
    rb = random.choice([0, random.randrange(1, 1 << 32)])
    g304 = random.choice([0, random.randrange(1, 256)])
    g305 = random.choice([0, random.randrange(1, 256)])
    g306 = random.choice([0, random.randrange(1, 256)])
    g307 = random.choice([0, random.randrange(1, 256)])
    ev, gf = drive(rb, g304, g305, g306, g307)

    exp = [("b6a8",)]
    expg = {304: g304 & 0xff, 305: g305 & 0xff, 306: g306 & 0xff, 307: g307 & 0xff}
    if rb != 0:
        exp.append(("9124", SELF, 0, 100, 0))
    else:
        if g304: exp.append(("bd6e",)); expg[304] = 0
        if g305: exp.append(("cc8c", 0, 0)); expg[305] = 0
        if g306: exp.append(("f688", 0, 0)); expg[306] = 0
        if g307: exp.append(("f6ba", 0, 0)); expg[307] = 0
    assert ev == exp, (rb, g304, g305, g306, g307, ev, exp)
    assert gf == expg, (gf, expg)
    n += 1

res = {"cases": n,
       "busy": "0xB6A8()!=0 -> reschedule self: 0x9124(0x1016E,0,100,0)",
       "idle": "for flag gp[304..307] if set: clear and dispatch 0xBD6E / 0xCC8C / 0xF688 / 0xF6BA(tail)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
