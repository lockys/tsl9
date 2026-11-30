import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P128, P88 = PROV + 128, PROV + 88
P128FN, P88FN = 0x50128, 0x50088
INIT = 0x19b56
GP388 = GP + 388
HANDLER = 0x1995c   # auipc(0x19b26) - 458
PADDR = {P128: P128FN, P88: P88FN}
STOPS = {P128FN, P88FN, INIT, DONE}


def drive(reg_id):
    mem = dict(PADDR)
    ev = []
    pc, regs = 0x19b16, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ("done", r["a0"]), ev
        if pc == P128FN:
            ev.append(("p128", r["a0"])); regs = dict(r, a0=reg_id); pc = r["ra"]
        elif pc == INIT:
            ev.append(("init",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P88FN:
            ev.append(("p88", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x19b16 & 0xffff)
n = 0
for _ in range(20000):
    reg_id = random.randrange(1 << 32)
    _end, ev = drive(reg_id)
    exp = [("p128", HANDLER), ("init",), ("p88", reg_id & 0xff, 0x2000, 0x2ee00)]
    assert ev == exp, (reg_id, ev)
    n += 1

res = {"cases": n, "seq": "gp[388]=prov128(&0x1995C); init_19b56(); tailcall prov88(gp[388],0x2000,0x2EE00)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
