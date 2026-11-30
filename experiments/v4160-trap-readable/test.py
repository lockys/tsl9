import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
NAMES = "ra tp t0 t1 t2 s0 s1 a0 a1 a2 a3 a4 a5 a6 a7 s2 s3 s4 s5 s6 s7 s8 s9 s10 s11 t3 t4 t5 t6".split()
random.seed(5); n = 0
for _ in range(2000):
    sp = 0x20008000 - 128; mem = {}; frame = [random.getrandbits(32) for _ in range(30)]
    for i, v in enumerate(frame):
        for j in range(4): mem[sp+4*i+j] = (v >> (8*j)) & 0xff
    r0 = {k: random.getrandbits(32) for k in NAMES} | {"sp": sp, "gp": 0x20004000}
    csr = {"0x804": random.getrandbits(8)}
    tag, r, _ = run(0x8448, r0, dict(mem), csr=csr)
    assert tag == "mret" and csr["0x804"] == (csr0 := csr["0x804"]) and csr["mepc"] == frame[0] and r["sp"] == sp + 128
    assert csr["0x804"] & 32
    for i, k in enumerate(NAMES): assert r[k] == frame[1+i], k
    # wrapper: handler at GP+384 (word), stop at handler entry and clobber registers
    H = 0x4b000; gp = 0x20004000
    m2 = dict(mem)
    for j in range(4): m2[gp+384+j] = (H >> (8*j)) & 0xff
    sp2 = 0x20008000; r1 = {k: random.getrandbits(32) for k in NAMES} | {"sp": sp2, "gp": gp, "ra": 0x1234}
    pc, r, _ = run(0x8498, r1, m2, stops={H})
    assert pc == H and r["a0"] == H and r["a1"] == gp + 384 and r["sp"] == sp2 - 128 and r["ra"] == 0x84de
    for i, k in enumerate(NAMES):
        if k not in ("a0", "a1"): pass
        sv = sum(m2[sp2-128+4*(1+i)+j] << (8*j) for j in range(4)); assert sv == r1[k], k
    assert all(m2.get(sp2-128+j, 0) == mem.get(sp2-128+j, 0) for j in range(4)), "slot0 untouched"
    for k in NAMES: r[k] = random.getrandbits(32)  # handler clobbers everything
    tag, r2, _ = run(0x84de, r, m2, csr={})
    assert tag == "mret" and r2["sp"] == sp2
    for i, k in enumerate(NAMES): assert r2[k] == r1[k], k
    n += 1
res = {"cases": n, "entries": ["8448", "8498"]}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
