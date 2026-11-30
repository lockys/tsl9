import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
DONE = 0xdead; random.seed(6); n = 0
def model(buf, off, c, ln):
    b = bytearray(buf); b[off:off+ln] = bytes([c]) * ln; return b
for _ in range(5000):
    base = 0x20100000; off = random.randrange(0, 40); ln = random.choice([random.randrange(0, 70), random.randrange(0, 20)])
    c = random.choice([0, random.randrange(256), 0xff]) | (random.getrandbits(24) << 8 if random.random() < .3 else 0)
    buf = bytes(random.randrange(256) for _ in range(160))
    mem = {base+i: v for i, v in enumerate(buf)}; dst = base + off
    pc, r, _ = run(0x8520, {"a0": dst, "a1": c, "a2": ln, "ra": DONE}, mem, stops={DONE}, limit=400)
    exp = model(buf, off, c & 0xff, ln)
    got = bytes(mem[base+i] for i in range(160))
    assert got == bytes(exp), (off, ln, c)
    assert pc == DONE and r["a0"] == dst
    n += 1
res = {"cases": n}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
