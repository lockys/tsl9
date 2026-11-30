import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P72, P128 = PROV + 72, PROV + 128
P72FN, P128FN = 0x50072, 0x50128
C17344 = 0x17344
HANDLER = 0x172B6           # auipc(0x173bc) - 262
PTR = 0x20005000           # *(gp+84) points here; byte at +6 is the flag
PADDR = {P72: P72FN, P128: P128FN}
STOPS = {P72FN, P128FN, C17344, DONE}


def drive(reg_id, flag_byte):
    mem = dict(PADDR)
    # *(gp+84) = PTR
    for i in range(4):
        mem[(GP + 84 + i) & M] = (PTR >> (8 * i)) & 0xff
    mem[PTR + 6] = flag_byte & 0xff
    ev = []
    pc, regs = 0x173a2, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev, mem.get(GP + 365, 0)
        if pc == P72FN:
            ev.append(("p72", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P128FN:
            ev.append(("p128", r["a0"])); regs = dict(r, a0=reg_id); pc = r["ra"]
        elif pc == C17344:
            ev.append(("c17344", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x173a2 & 0xffff)
n = 0
for _ in range(20000):
    reg_id = random.randrange(1 << 32)
    flag = random.randrange(256)
    ev, gp365 = drive(reg_id, flag)
    exp = [("p72", GP + 364, 0, 1), ("p128", HANDLER)]
    if flag & 1:
        exp.append(("c17344", 1, 0))
    assert ev == exp, (reg_id, flag, ev)
    assert gp365 == (reg_id & 0xff), (reg_id, gp365)
    n += 1

res = {"cases": n,
       "seq": "prov72(&gp[364],0,1); gp[365]=prov128(&0x172B6); if ([*(gp+84)+6]&1) tailcall 0x17344(1,0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
