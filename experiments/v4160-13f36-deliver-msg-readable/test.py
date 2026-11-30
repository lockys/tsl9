import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
FIN = PROV + 104; FINFN = 0xf1a0c
DISP = 0x13e98
OBJP = 0x20040000
PADDR = {FIN: FINFN}
STOPS = {DISP, FINFN, DONE}


def drive(obj_ptr, objbytes, fin_ret):
    mem = dict(PADDR)
    if obj_ptr:
        for i, b in enumerate(objbytes):
            mem[OBJP + i] = b
    events = []
    pc, regs = 0x13f36, {"sp": SP, "gp": GP, "ra": DONE, "a0": obj_ptr}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], events
        if pc == DISP:
            events.append(("disp", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == FINFN:
            events.append(("finalize", r["a0"])); regs = dict(r, a0=fin_ret); pc = r["ra"]


random.seed(13636)
n = 0
for _ in range(20000):
    if random.random() < 0.1:
        ret, ev = drive(0, [], 0)
        assert ret == 0 and ev == []
        n += 1
        continue
    m = [random.randrange(256) for _ in range(12)]
    fin_ret = random.randrange(1 << 32)
    ret, ev = drive(OBJP, m, fin_ret)

    ident = m[0] | (m[1] << 8)
    typ = m[2]
    payload = m[4] | (m[5] << 8) | (m[6] << 16) | (m[7] << 24)
    flags = m[8] | (m[9] << 8)
    exp = [("disp", ident, typ, payload, flags), ("finalize", OBJP)]
    assert ev == exp, (m, ev, exp)
    assert ret == fin_ret
    n += 1
res = {"cases": n, "fields": "id=msg[0], channel=msg[2], src=msg[4], len=msg[8]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
