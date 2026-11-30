import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C98 = 0x18e98; C90 = 0x18e90; CC4 = 0x18ec4; CF2 = 0x18ef2; CB6 = 0x18eb6
STOPS = {C98, C90, CC4, CF2, CB6, DONE}


def drive(addr, buf):
    mem = {}
    ev = []
    pc, regs = 0x9c0a, {"sp": SP, "gp": GP, "ra": DONE, "a0": addr, "a1": buf}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400, csr={})
        if pc == DONE:
            return ev
        tag = {C98: "18e98", C90: "18e90", CC4: "18ec4", CF2: "18ef2", CB6: "18eb6"}[pc]
        if pc == C90:
            ev.append(("18e90", r["a0"]))
        elif pc == CC4:
            ev.append(("18ec4", r["a0"]))
        elif pc == CF2:
            ev.append(("18ef2", r["a0"], r["a1"]))
        else:
            ev.append((tag,))
        regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x9c0a & 0xffff)
n = 0
for _ in range(20000):
    addr = random.randrange(1 << 32); buf = random.randrange(1 << 32)
    ev = drive(addr, buf)
    exp = [("18e98",), ("18e90", 49), ("18ec4", addr), ("18ef2", addr, buf), ("18eb6",)]
    assert ev == exp, (addr, buf, ev)
    n += 1

res = {"cases": n,
       "0x9C0A": "irq_disable; 0x18E98(); 0x18E90(49); 0x18EC4(addr); 0x18EF2(addr, buf); 0x18EB6(); irq_enable"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
