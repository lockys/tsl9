import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
QUERY = 0x8202; GUARD = 0x8440; A38E = 0xa38e
ADD = 0x9124; CANCEL = 0x90b0
A3CC = 0xa3cc; A4CC = 0xa4cc; A4D8 = 0xa4d8
CONN = 0x2000C800
BED0 = 0x2000BED0; BED1 = 0x2000BED1; BED2 = 0x2000BED2; BED3 = 0x2000BED3
GP353 = GP + 353; GP357 = GP + 357
CALLS = {QUERY, GUARD, A38E}


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(code, inj, g0, g1, g2, g3, gp353, gp357, c4, c6):
    mem = {BED0 & M: g0, BED1 & M: g1, BED2 & M: g2, BED3 & M: g3,
           GP353 & M: gp353, GP357 & M: gp357}
    wr(mem, GP + 84, CONN)
    mem[(CONN + 4) & M] = c4
    mem[(CONN + 6) & M] = c6
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": code}
    stops = CALLS | {ADD, CANCEL, DONE}
    pc, r, _ = run(0xa4ee, regs, mem, stops=stops, limit=8000)
    events = []
    while True:
        if pc in CALLS:
            r["a0"] = inj[pc]
            pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=8000)
        elif pc == CANCEL and (r["ra"] & M) != DONE:   # call-form cancel -> resume
            events.append(("cancel", r["a0"] & M))
            r["a0"] = 0
            pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=8000)
        else:
            break
    if pc == ADD:
        term = ("add", r["a0"] & M, r["a1"] & M, r["a2"] & M, r["a3"] & M)
    elif pc == CANCEL:
        term = ("cancel_tail", r["a0"] & M)
    else:
        assert pc == DONE, pc
        term = ("ret",)
    final = (mem.get(BED0 & M), mem.get(BED1 & M), mem.get(BED2 & M), mem.get(BED3 & M))
    return events, term, final


def model(code, q, guard, a38e, g0, g1, g2, g3, gp353, gp357, c4, c6):
    ev = []
    G0, G1, G2, G3 = g0, g1, g2, g3
    if ((code - 1) & 0xff) > 1:
        if G1 != 2:
            return ev, ("ret",), (G0, G1, G2, G3)
        if not a38e:
            G1 = 1
            return ev, ("ret",), (G0, G1, G2, G3)
        G1 = 3; G2 = 0
        delay = ((((c6 >> 1) & 7) * 1000) + 100) & M
        return ev, ("add", A3CC, 0, delay, 0), (G0, G1, G2, G3)
    if not q:
        if G1 != 3:
            return ev, ("ret",), (G0, G1, G2, G3)
        G1 = 2
        return ev, ("cancel_tail", A3CC), (G0, G1, G2, G3)
    f = c4
    if G0 == 0:
        if (f & 38) != 32:
            return ev, ("ret",), (G0, G1, G2, G3)
        if gp353 == 0:
            return ev, ("ret",), (G0, G1, G2, G3)
        if not guard:
            return ev, ("ret",), (G0, G1, G2, G3)
        G3 = code & 0xff
        return ev, ("add", A4D8, 0, 500, 0), (G0, G1, G2, G3)
    G0 = 0
    if f & 32:
        if f & 6:
            return ev, ("ret",), (G0, G1, G2, G3)
        if gp353 == 0:
            return ev, ("ret",), (G0, G1, G2, G3)
    else:
        if (f & 6) == 0:
            return ev, ("ret",), (G0, G1, G2, G3)
        if G1 == 0:
            return ev, ("ret",), (G0, G1, G2, G3)
        if gp353 != 0:
            return ev, ("ret",), (G0, G1, G2, G3)
        G1 = 2
        ev.append(("cancel", A3CC))
    if ((gp357 - 1) & 0xff) > 3:
        return ev, ("ret",), (G0, G1, G2, G3)
    G3 = code & 0xff
    return ev, ("add", A4CC, 0, 500, 0), (G0, G1, G2, G3)


random.seed(0xa4ee)
n = 0
for _ in range(120000):
    code = random.choice([0, 1, 2, 3, random.randrange(256)])
    q = random.randrange(2); guard = random.randrange(2); a38e = random.randrange(2)
    g0 = random.randrange(256); g1 = random.choice([0, 1, 2, 3, random.randrange(256)])
    g2 = random.randrange(256); g3 = random.randrange(256)
    gp353 = random.choice([0, random.randrange(1, 256)])
    gp357 = random.choice([0, 1, 2, 3, 4, 5, random.randrange(256)])
    c4 = random.randrange(256); c6 = random.randrange(256)
    inj = {QUERY: q, GUARD: guard, A38E: a38e}
    ev, term, final = drive(code, inj, g0, g1, g2, g3, gp353, gp357, c4, c6)
    eev, eterm, efinal = model(code, q, guard, a38e, g0, g1, g2, g3, gp353, gp357, c4, c6)
    assert ev == eev, (ev, eev, (code, q, guard, a38e, g0, g1, gp353, gp357, c4, c6))
    assert term == eterm, (term, eterm, (code, q, guard, a38e, g0, g1, gp353, gp357, c4, c6))
    assert final == efinal, (final, efinal, (code, q, guard, a38e, g0, g1, gp353, gp357, c4, c6))
    n += 1

res = {"cases": n,
       "0xA4EE": "conn-state orchestrator: code!in{1,2}->[BED1]==2?retry->[BED1]=3,add(&A3CC,delay) "
                 ": [BED1]=1; !query->[BED1]==3?[BED1]=2,cancel(&A3CC); "
                 "[BED0]==0 path->guard->add(&A4D8,500); else clear BED0, f&32 vs f&6/BED1/gp353 "
                 "gating -> gp357<=4 -> add(&A4CC,500)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
