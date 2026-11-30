import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C9410 = 0x9410; C93AA = 0x93aa
G = 0x2000BECC   # auipc(0x9510) - 1604
PTR = 0x20007800
STOPS = {C9410, C93AA, DONE}
FIELDS = {0: 435, 2: 80, 4: 80, 6: 435, 8: 130, 10: 0, 12: 0}


def rh(mem, a):
    return (mem.get(a, 0) | (mem.get(a + 1, 0) << 8)) & 0xFFFF


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(r9410):
    mem = {}
    ev = []
    pc, regs = 0x9508, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret",), ev, mem
        if pc == C9410:
            ev.append(("9410", r["a0"])); regs = dict(r, a0=r9410); pc = r["ra"]
        elif pc == C93AA:
            ev.append(("93aa", r["a0"])); return ("tail93aa",), ev, mem


random.seed(0x9508 & 0xffff)
n = 0
for _ in range(20000):
    r9410 = random.choice([0, PTR])
    end, ev, mem = drive(r9410)
    assert ev[0] == ("9410", 3), ev
    assert rw(mem, G) == (r9410 & M), (r9410, rw(mem, G))
    if r9410 == 0:
        assert end == ("ret",) and ev == [("9410", 3)], ev
    else:
        assert end == ("tail93aa",) and ev == [("9410", 3), ("93aa", PTR)], ev
        for off, val in FIELDS.items():
            assert rh(mem, PTR + off) == val, (off, rh(mem, PTR + off), val)
    n += 1

res = {"cases": n,
       "0x09508": "ptr=0x9410(3); [0x2000BECC]=ptr; if ptr: fields[0,2,4,6,8,10,12]={435,80,80,435,130,0,0}; tail 0x93AA(ptr)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
