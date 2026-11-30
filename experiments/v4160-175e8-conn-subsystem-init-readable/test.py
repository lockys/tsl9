import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P72, P128, P452 = PROV + 72, PROV + 128, PROV + 452
P72FN, P128FN, P452FN = 0x50072, 0x50128, 0x50452
G1 = 0x2000C7A0      # state block base; handler id stored here
DISP = 0x17476       # auipc(0x1760c) - 406
PARSE = 0x174EE      # auipc(0x17644) - 342
PADDR = {P72: P72FN, P128: P128FN, P452: P452FN}
STOPS = {P72FN, P128FN, P452FN, DONE}


def rw(mem, a, n=4):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(n)) & ((1 << (8 * n)) - 1)


def drive(reg_id):
    mem = dict(PADDR)
    ev = []
    struct = None
    pc, regs = 0x175e8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev, mem.get(G1, 0) & 0xff, struct
        if pc == P72FN:
            dst, val, ln = r["a0"], r["a1"], r["a2"]
            ev.append(("p72", dst, val, ln))
            for i in range(ln):
                mem[(dst + i) & M] = val & 0xff
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == P128FN:
            ev.append(("p128", r["a0"])); regs = dict(r, a0=reg_id); pc = r["ra"]
        elif pc == P452FN:
            base = r["a0"]
            struct = {"hw0": rw(mem, base + 0, 2), "w8": rw(mem, base + 8), "w12": rw(mem, base + 12),
                      "w16": rw(mem, base + 16), "b25": mem.get(base + 25, 0) & 0xff,
                      "w4": rw(mem, base + 4), "w20": rw(mem, base + 20), "w28": rw(mem, base + 28)}
            ev.append(("p452", base)); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x175e8 & 0xffff)
n = 0
for _ in range(20000):
    reg_id = random.randrange(1 << 32)
    ev, g1b, struct = drive(reg_id)
    tags = [e[0] for e in ev]
    assert tags == ["p72", "p128", "p72", "p452"], tags
    assert ev[0] == ("p72", G1, 0, 268), ev[0]
    assert ev[1] == ("p128", DISP), ev[1]
    assert ev[2][0] == "p72" and ev[2][2] == 0 and ev[2][3] == 32, ev[2]
    assert g1b == (reg_id & 0xff), (reg_id, g1b)
    assert struct == {"hw0": 0x2501, "w8": 0x8E89BED6, "w12": 0x555555, "w16": PARSE,
                      "b25": 4, "w4": 0, "w20": 0, "w28": 0}, struct
    n += 1

res = {"cases": n,
       "seq": "p72(0x2000C7A0,0,268); [0x2000C7A0]=p128(&0x17476); p72(buf,0,32); build desc; p452(&desc)",
       "desc": {"hw0": "0x2501", "w8": "0x8E89BED6", "w12": "0x555555", "w16": "0x174EE", "b25": 4}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
