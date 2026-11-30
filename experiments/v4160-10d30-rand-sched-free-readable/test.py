import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P56, P368, P380, P104 = PROV + 56, PROV + 368, PROV + 380, PROV + 104
P56FN, P368FN, P380FN, P104FN = 0x50056, 0x50368, 0x50380, 0x50104
G_PTR = 0x2000BFDC   # [s0+8], cleared at end of 0x10D60
PADDR = {P56: P56FN, P368: P368FN, P380: P380FN, P104: P104FN}
STOPS = {P56FN, P368FN, P380FN, P104FN, DONE}


def drive_10d30(arg, r56):
    mem = dict(PADDR)
    ev = []
    pc, regs = 0x10d30, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "a1": arg}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev
        if pc == P56FN:
            ev.append(("p56",)); regs = dict(r, a0=r56); pc = r["ra"]
        elif pc == P368FN:
            ev.append(("p368", r["a0"], r["a1"], r["a2"])); return ev


def drive_10d60(ptr, v32):
    mem = dict(PADDR)
    for i in range(4):
        mem[(G_PTR + i) & M] = (ptr >> (8 * i)) & 0xff
    if ptr:
        mem[ptr + 32] = v32 & 0xff
        mem[ptr + 33] = (v32 >> 8) & 0xff
    ev = []
    pc, regs = 0x10d60, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, sum(mem.get(G_PTR + i, 0) << (8 * i) for i in range(4)) & M
        if pc == P380FN:
            ev.append(("p380", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P104FN:
            ev.append(("p104", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x10d30 & 0xffff)
n = 0
for _ in range(20000):
    arg = random.randrange(1 << 32)
    r56 = random.randrange(1 << 32)
    ev = drive_10d30(arg, r56)
    assert ev == [("p56",), ("p368", arg, 0, (r56 % 1000000) & M)], (arg, r56, ev)

    ptr = random.choice([0, 0x20007400])
    v32 = random.randrange(1 << 16)
    ev2, g = drive_10d60(ptr, v32)
    if ptr == 0:
        assert ev2 == [] and g == 0, (ptr, ev2, g)
    else:
        assert ev2 == [("p380", v32 & 0xFFFF), ("p104", ptr)] and g == 0, (ptr, v32, ev2, g)
    n += 1

res = {"cases": n,
       "0x10D30": "r=provider+56(); tailcall provider+368(arg, 0, r % 1000000)",
       "0x10D60": "ptr=[0x2000BFDC]; if ptr: provider+380(ptr[32]); provider+104(ptr); [0x2000BFDC]=0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
