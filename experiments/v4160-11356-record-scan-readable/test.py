import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
A155D0 = 0x155d0; HK = 0x10dcc; PROV88 = PROV + 88; PROV88FN = 0x40058
ST = 0x2000bfc8; ST24 = 0x2000bfe0
RECS = 0x20050000
PADDR = {PROV88: PROV88FN}
STOPS = {A155D0, HK, PROV88FN, DONE}


def drive(mode, recs, st_b0, st_b1, st_target, st_b10):
    mem = dict(PADDR)
    mem[ST] = st_b0; mem[ST + 1] = st_b1; mem[ST + 10] = st_b10
    for j in range(4):
        mem[ST + 4 + j] = (st_target >> (8 * j)) & 0xff
    mem[GP + 88] = RECS
    for i, b in enumerate(recs):
        mem[RECS + i] = b
    for i in range(4):
        mem[SP + 28 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0x11356, {"sp": SP, "gp": GP, "ra": DONE, "a0": mode}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000)
        if pc == DONE:
            return ev + [("ret",)], mem
        if pc == A155D0:
            ev.append(("155d0", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == HK:
            ev.append(("hk",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == PROV88FN:
            ev.append(("prov88", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]


def model(mode, recs, st_b0, st_b1, st_target, st_b10):
    ev = []
    if st_target == 0:
        return ev + [("ret",)]
    if st_b1 != 0:
        ev.append(("hk",))
        if mode != 0:
            return ev + [("ret",)]
        ev.append(("prov88", st_b0, 8, 32))
        return ev + [("ret",)]  # tail call returns to caller (DONE)
    for off in range(0, 252, 6):
        rec = recs[off:off + 6]
        key = (rec[2] | (rec[3] << 8)) | ((rec[4] | (rec[5] << 8)) << 16)
        if key != st_target:
            continue
        if mode == 1:
            ev.append(("155d0", 255))
        else:
            ev.append(("155d0", rec[1] if st_b10 else rec[0]))
            ev.append(("prov88", st_b0, 16, 160))
    return ev + [("ret",)]


random.seed(0x11356 & 0xffff)
n = 0
for _ in range(20000):
    mode = random.choice([0, 1, 2])
    st_b0 = random.randrange(256); st_b1 = random.choice([0, 0, random.randrange(1, 256)])
    st_b10 = random.randrange(256)
    st_target = random.choice([0, random.randrange(1 << 32)])
    recs = [random.randrange(256) for _ in range(252)]
    # sometimes plant a matching key in a random record
    if st_target and random.random() < 0.6:
        slot = random.randrange(42) * 6
        recs[slot + 2] = st_target & 0xff; recs[slot + 3] = (st_target >> 8) & 0xff
        recs[slot + 4] = (st_target >> 16) & 0xff; recs[slot + 5] = (st_target >> 24) & 0xff
    ev, mem = drive(mode, recs, st_b0, st_b1, st_target, st_b10)
    exp = model(mode, recs, st_b0, st_b1, st_target, st_b10)
    assert ev == exp, (mode, st_b1, hex(st_target), ev[:4], exp[:4])
    if st_target and st_b1 != 0:
        assert mem[ST + 1] == 0 and mem[ST24] == 0
    n += 1
res = {"cases": n, "records": 42, "stride": 6, "state": hex(ST)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
