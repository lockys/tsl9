import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TABLE = 0x2000c794; FIN = PROV + 104; FINFN = 0xf1a0c
DISP = 0x13e98
OBJP = 0x20040000
PADDR = {FIN: FINFN}
STOPS = {DISP, FINFN, DONE}


def drive(tb, obj_ptr, objbytes, fin_ret):
    mem = dict(PADDR)
    for i, b in enumerate(tb):
        mem[TABLE + i] = b
    if obj_ptr:
        for i, b in enumerate(objbytes):
            mem[OBJP + i] = b
    events = []
    pc, regs = 0x13eb4, {"sp": SP, "gp": GP, "ra": DONE, "a0": obj_ptr}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], events
        if pc == DISP:
            events.append(("disp", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == FINFN:
            events.append(("finalize", r["a0"])); regs = dict(r, a0=fin_ret); pc = r["ra"]


random.seed(13524)
n = 0
for _ in range(20000):
    if random.random() < 0.1:
        ret, ev = drive([0] * 12, 0, [], 0)
        assert ret == 0 and ev == []
        n += 1
        continue
    tb = [random.randrange(256) for _ in range(12)]
    for base in (0, 4):
        while (tb[base + 2] | (tb[base + 3] << 8)) == 0xFFFE:
            tb[base + 2] = random.randrange(256)
        if random.random() < 0.5:
            tb[base + 5] = 0; tb[base + 4] = random.randrange(1, 256)   # deliverable
        else:
            tb[base + 5] = random.choice([1, 3]); tb[base + 4] = random.randrange(256)
    objbytes = [random.randrange(256) for _ in range(64)]
    fin_ret = random.randrange(1 << 32)
    ret, ev = drive(tb, OBJP, objbytes, fin_ret)

    exp = []
    for s in range(2):
        b = s * 4
        eid = tb[b + 2] | (tb[b + 3] << 8)
        if eid != 0xFFFE and tb[b + 5] == 0 and tb[b + 4] != 0:
            exp.append(("disp", eid, 186, OBJP + 1, objbytes[0]))
    exp.append(("finalize", OBJP))
    assert ev == exp, (tb, ev, exp)
    assert ret == fin_ret
    n += 1
res = {"cases": n, "channel": 186, "payload_at": "obj+1", "len": "obj[0]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
