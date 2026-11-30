import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; BUF = (0x8a12 + 0x20003000 - 58) & M
TICK, DELIVER, FWD, DONE = 0x81b0, 0x14056, 0x4c000, 0xdead
random.seed(8); n = 0; delivered = 0; fwd = 0; busy = 0
def put(m, a, v, k):
    for j in range(k): m[a+j] = (v >> (8*j)) & 0xff
def get(m, a, k): return sum(m.get(a+j, 0) << (8*j) for j in range(k))
def frame(cmd, pl):
    sm = (cmd + (len(pl) >> 8) + (len(pl) & 0xff) + sum(pl)) & 0xff
    return [0x55, 0x7f, cmd, len(pl) >> 8, len(pl) & 0xff] + list(pl) + [sm]
def model(st, data, now):
    ev = []
    if now - st["tick"] > 299: st["state"] = 0
    st["tick"] = now
    for c in data:
        s = st["state"]
        if s == 0: st["state"] = 1 if c == 0x55 else 0
        elif s == 1:
            if c == 0x7f: st["state"] = 2; st["sum"] = 0
            else: st["state"] = 0
        elif s == 2: st["state"] = 3; st["cmd"] = c; st["sum"] = (st["sum"] + c) & 0xff
        elif s == 3: st["state"] = 4; st["len"] = (c << 8) & 0xffff; st["sum"] = (st["sum"] + c) & 0xff
        elif s == 4:
            st["idx"] = 0; st["len"] |= c
            st["state"] = 6 if st["len"] == 0 else (0 if st["len"] > 1040 else 5); st["sum"] = (st["sum"] + c) & 0xff
        elif s == 5:
            if st["idx"] > 1039: st["state"] = 0; continue
            st["buf"][st["idx"]] = c; st["idx"] += 1
            st["state"] = 5 if st["idx"] < st["len"] else 6; st["sum"] = (st["sum"] + c) & 0xff
        elif s == 6:
            if st["sum"] == c: ev.append(("deliver", st["cmd"], bytes(st["buf"][:st["len"]]), st["len"]))
            st["state"] = 0
        else: st["state"] = 0
    return ev
for _ in range(3000):
    mem = {}; f = 0x20200000; idp = 0x20200100; data_p = 0x20201000
    typ = random.choice([2, 2, 2, 1]); flags = random.choice([0, 0, 0, 0x20, 0x10]); did = random.choice([0x1234, 0x2902, 0x1234, 0x9999]); dval = random.choice([7, 7, 8])
    xid, xval = 0x1234, 7
    mem[f] = typ; put(mem, f+4, idp, 4); mem[f+8] = flags; put(mem, f+10, dval, 2); put(mem, idp, did, 2)
    put(mem, GP+36, 0x20200200, 4); put(mem, 0x20200200, xid, 2); put(mem, GP+42, xval, 2)
    put(mem, 0x40144, FWD, 4)
    st = {"state": random.choice([0, 0, 1, 2, 3, 4, 5, 6, 7]), "cmd": random.randrange(256), "sum": random.randrange(256),
          "idx": random.randrange(0, 20), "len": random.randrange(0, 30), "tick": random.randrange(0, 1000), "buf": [random.randrange(256) for _ in range(1040)]}
    if st["state"] == 5: st["idx"] = min(st["idx"], st["len"]) if st["len"] else 0
    put(mem, GP+156, st["state"], 1); mem[GP+164] = st["cmd"]; mem[GP+165] = st["sum"]
    put(mem, GP+138, st["idx"], 2); put(mem, GP+142, st["len"], 2); put(mem, GP+160, st["tick"], 4)
    for i, b in enumerate(st["buf"]): mem[BUF+i] = b
    data = []
    for _k in range(random.randrange(1, 4)):
        if random.random() < .6:
            pl = [random.randrange(256) for _ in range(random.choice([0, 1, 5, random.randrange(0, 60), 1040, 1041]))]
            fr = frame(random.randrange(256), pl)
            if random.random() < .2: fr[-1] ^= 1
            if random.random() < .15: fr[random.randrange(len(fr))] = random.randrange(256)
            data += fr
        else: data += [random.randrange(256) for _ in range(random.randrange(0, 12))]
    for i, b in enumerate(data): mem[data_p+i] = b
    now = st["tick"] + random.choice([0, 5, 299, 300, 1000]) ; model_st = dict(st, buf=list(st["buf"]))
    regs = {"a0": 0xabcd, "a1": f, "a2": data_p, "a3": len(data), "gp": GP, "sp": 0x30000000, "ra": DONE, "a4": 4, "a5": 99}
    evs = []; pc = 0x888c; ret = None
    while True:
        pc, r, _ = run(pc, regs, mem, stops={TICK, DELIVER, FWD, DONE}, limit=100000)
        if pc == DONE: ret = r["a0"]; break
        if pc == FWD:
            assert r["a5"] == 1 and r["a0"] == 0xabcd and r["a1"] == f; evs.append("fwd"); ret = "fwd"; break
        if pc == TICK: regs = dict(r, a0=now & M); pc = r["ra"]; continue
        evs.append(("deliver", r["a1"], bytes(mem.get(r["a2"]+j, 0) for j in range(r["a3"])), r["a3"])); assert r["a0"] == 0xabcd
        regs = dict(r, a0=0); pc = r["ra"]
    # model
    if flags & 0x20: assert ret == 8 and not evs; busy += 1
    elif typ != 2: assert ret == 0 and not evs
    elif did == 0x2902: assert evs == ["fwd"]; fwd += 1
    elif did != xid or dval != xval: assert ret == 0 and not evs
    else:
        mev = model(model_st, data, now)
        assert ret == 0 and evs == mev, (evs, mev)
        assert (get(mem, GP+156, 1), mem[GP+164], mem[GP+165], get(mem, GP+138, 2), get(mem, GP+142, 2), get(mem, GP+160, 4)) == \
               (model_st["state"], model_st["cmd"], model_st["sum"], model_st["idx"], model_st["len"], model_st["tick"]), ("state", st)
        assert [mem.get(BUF+i, 0) for i in range(1040)] == model_st["buf"]
        delivered += len(evs)
    n += 1
res = {"cases": n, "delivered_frames": delivered, "forwarded": fwd, "busy": busy}
(here/"verification.json").write_text(json.dumps(res, indent=1)+"\n"); print(res)
