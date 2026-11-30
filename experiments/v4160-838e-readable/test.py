import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
TBL = (0x839c + 0x20004000 + 1016) & M
PROV = 0x4a000; SEND = 0x8a56; DONE = 0xdead
def model(v, src, ln, tbl):
    ev = []; res = 0
    for i in range(2):
        e = tbl[4*i:4*i+6]; id_ = e[2] | (e[3] << 8)
        if id_ == 0xFFFE or e[5] != 2 or e[4] == 0: continue
        ln = min(ln, 30) & 0xff
        ev.append(("copy", ln, src[:ln])); ev.append(("send", id_, 192, [(v >> 8) & 0xff, (v | (v >> 16)) & 0xff], ln + 2)); res = e[4]
    return res, ev
random.seed(4); n = 0; ec = 0
for _ in range(6000):
    sp = 0x30000000; sa = 0x20100000
    v = random.getrandbits(32); ln = random.choice([random.randrange(0, 40), random.getrandbits(32) if random.random() < .1 else 5])
    src = [random.randrange(256) for _ in range(64)]
    tbl = [random.randrange(256) for _ in range(10)]
    for i in range(2):
        if random.random() < .7: tbl[4*i+5] = 2
        if random.random() < .15: tbl[4*i+2], tbl[4*i+3] = 0xFE, 0xFF
        if random.random() < .15: tbl[4*i+4] = 0
    mem = {sa+i: b for i, b in enumerate(src)} | {TBL+i: b for i, b in enumerate(tbl)}
    for i in range(4): mem[0x4004c+i] = (PROV >> (8*i)) & 0xff
    saved = {k: 100+j for j, k in enumerate("s0 s1 s2 s3 s4 s5 s6 s7 s8".split())}
    regs = {"a0": v, "a1": sa, "a2": ln, "sp": sp, "ra": DONE} | saved
    evs = []; pc = 0x838e
    while True:
        pc, r, _ = run(pc, regs, mem, stops={PROV, SEND, DONE})
        if pc == DONE: break
        if pc == PROV:
            assert r["a0"] == sp - 80 + 2 and r["a1"] == sa
            evs.append(("copy", r["a2"], [mem.get(sa+j, 0) for j in range(r["a2"])]))
        else:
            a2 = r["a2"]; assert a2 == sp - 80
            evs.append(("send", r["a0"], r["a1"], [mem[a2], mem[a2+1]], r["a3"]))
        regs = dict(r, a0=0); pc = r["ra"]
    exp, eev = model(v, src, ln, tbl)
    assert evs == eev, (evs, eev)
    assert r["a0"] == exp and r["sp"] == sp and all(r[k] == x for k, x in saved.items())
    n += 1; ec += len(evs)
for _ in range(200):
    b = random.randrange(256); gp = 0x20000000
    pc, r, _ = run(0x8440, {"gp": gp, "ra": DONE}, {gp+364: b}, stops={DONE}); assert r["a0"] == b; n += 1
res = {"cases": n, "boundary_events_checked": ec}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
