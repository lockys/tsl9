import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; REL = 0x4c000; ST = 0x4c010
random.seed(12); n = 0
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
for _ in range(3000):
    h = [random.choice([0xFFFE, random.getrandbits(16)]) for _ in range(2)]
    mem = {}; put(mem, GP+150, h[0], 2); put(mem, GP+154, h[1], 2); put(mem, 0x4017c, REL, 4); put(mem, 0x40058, ST, 4)
    regs = {"sp": 0x30000000, "gp": GP, "ra": DONE}; evs = []; pc = 0x8e18
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, REL}, limit=500)
        if pc == DONE: break
        evs.append(r["a0"]); regs = dict(r, a0=0); pc = r["ra"]
    assert evs == [x for x in h if x != 0xFFFE] and r["sp"] == 0x30000000
    b0, b1, b2 = (random.randrange(256) for _ in range(3)); mem = {GP+144: b0}; put(mem, 0x40058, ST, 4)
    pc, r, _ = run(0x8e6a, {"a0": b1, "a1": b2, "gp": GP}, mem, stops={ST})
    assert pc == ST and (r["a0"], r["a1"], r["a2"]) == (b0, 1, 2) and mem[GP+145] == b1 and mem[GP+146] == b2
    n += 1
res = {"cases": n}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
