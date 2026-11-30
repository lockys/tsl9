import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
PROV = 0x4b100; DONE = 0xdead; random.seed(7); n = 0; calls = 0
def put(mem, a, v, k):
    for j in range(k): mem[a+j] = (v >> (8*j)) & 0xff
for _ in range(8000):
    gp = 0x20004000; mem = {}
    ida, idb = random.getrandbits(16), random.getrandbits(16)
    if random.random() < .3: idb = ida
    put(mem, gp+150, ida, 2); put(mem, gp+154, idb, 2); put(mem, 0x40058, PROV, 4)
    slots = [random.randrange(256) for _ in range(8)]
    mem[gp+148] = slots[0]; mem[gp+152] = slots[4]
    ident = random.choice([ida, idb, random.getrandbits(16), random.getrandbits(32)])
    a1 = random.choice([random.randrange(0, 40), random.getrandbits(32)])
    a2 = random.choice([0, 0, 1, random.getrandbits(32)]); a3 = random.choice([200, 200, random.randrange(256)])
    pc, r, _ = run(0x85c8, {"a0": ident, "a1": a1, "a2": a2, "a3": a3, "gp": gp, "ra": DONE}, mem, stops={PROV, DONE})
    # model
    if ida == ident: slot = 0
    elif idb == ident: slot = 1
    else: slot = None
    called = False
    if slot is not None:
        d = (a1 - 12) & 0xffff
        called = not (d <= 12 and a2 == 0 and a3 == 200)
    assert (pc == PROV) == called, (ident, ida, idb, a1, a2, a3)
    if called:
        assert (r["a0"], r["a1"], r["a2"]) == (slots[4*slot], 4, 4800); calls += 1
    else:
        assert pc == DONE
    n += 1
res = {"cases": n, "provider_calls": calls}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
