import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
TBL = (0x82f2 + 0x20004000 + 1186) & M
PROV = 0x4a000; SEND = 0x8a56; DONE = 0xdead
def model(m, tbl):
    ev = []; res = 0
    for i in range(2):
        e = tbl[4*i:4*i+6]; id_ = e[2] | (e[3] << 8)
        if id_ != 0xFFFE and e[5] == 2 and e[4] != 0:
            res = e[4]
            if m[2] <= 8:
                w = m[0] | (m[1] << 8)
                hdr = [((w >> 8) | (m[11] << 4)) & 0xff, w & 0xff]
                ev.append(("copy", m[2], list(m[3:3+m[2]])))
                ev.append(("send", id_, 192, hdr, m[2] + 2))
    return res, ev
random.seed(3); n = 0; evcount = 0
for _ in range(6000):
    mp = 0x20100000; sp = 0x30000000
    m = [random.randrange(256) for _ in range(12)]
    if random.random() < .7: m[2] = random.randrange(0, 10)
    tbl = [random.randrange(256) for _ in range(10)]
    for i in range(2):
        if random.random() < .7: tbl[4*i+5] = 2
        if random.random() < .15: tbl[4*i+2], tbl[4*i+3] = 0xFE, 0xFF
        if random.random() < .15: tbl[4*i+4] = 0
    mem = {mp+i: v for i, v in enumerate(m)} | {TBL+i: v for i, v in enumerate(tbl)}
    for i in range(4): mem[0x4004c+i] = (PROV >> (8*i)) & 0xff
    regs = {"a0": mp, "sp": sp, "ra": DONE, "s0": 11, "s1": 22, "s2": 33, "s3": 44, "s4": 55, "s5": 66, "s6": 77, "s7": 88, "s8": 99, "s9": 111}
    evs = []; pc = 0x82d2
    while True:
        pc, r, _ = run(pc, regs, mem, stops={PROV, SEND, DONE})
        if pc == DONE: break
        if pc == PROV:
            evs.append(("copy", r["a2"], [mem.get(r["a1"]+j, 0) for j in range(r["a2"])]))
            assert r["a0"] == sp - 64 + 6 and r["a1"] == mp + 3
        else:
            a2 = r["a2"]; assert a2 == sp - 64 + 4
            evs.append(("send", r["a0"], r["a1"], [mem[a2], mem[a2+1]], r["a3"]))
        regs = dict(r, a0=0); pc = r["ra"]
    exp_res, exp_ev = model(m, tbl)
    assert evs == exp_ev, (evs, exp_ev)
    assert r["a0"] == exp_res and r["sp"] == sp
    for k, v in (("s0", 11), ("s1", 22), ("s2", 33), ("s3", 44), ("s4", 55), ("s5", 66), ("s6", 77), ("s7", 88), ("s8", 99), ("s9", 111)):
        assert r[k] == v, k
    n += 1; evcount += len(evs)
res = {"cases": n, "boundary_events_checked": evcount}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
