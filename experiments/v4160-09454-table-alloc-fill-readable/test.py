import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C9410 = 0x9410; C93AA = 0x93aa
G = 0x2000BECC   # auipc(0x9472) - 1446
PTR = 0x20007A00
STOPS = {C9410, C93AA, DONE}


def rh(mem, a):
    return (mem.get(a, 0) | (mem.get(a + 1, 0) << 8)) & 0xFFFF


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(n, r9410):
    mem = {}
    ev = []
    pc, regs = 0x9454, {"sp": SP, "gp": GP, "ra": DONE, "a0": n}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=600)
        if pc == DONE:
            return ("ret",), ev, mem
        if pc == C9410:
            ev.append(("9410", r["a0"])); regs = dict(r, a0=r9410); pc = r["ra"]
        elif pc == C93AA:
            ev.append(("93aa", r["a0"])); return ("tail93aa",), ev, mem


random.seed(0x9454 & 0xffff)
n_cnt = 0
for _ in range(20000):
    n = random.randrange(0, 20)   # n <= 19 path
    r9410 = PTR
    end, ev, mem = drive(n, r9410)
    assert ev[0] == ("9410", (n + 1) & 0xff), ev
    assert rw(mem, G) == PTR
    assert end == ("tail93aa",) and ev[1] == ("93aa", PTR), ev
    # entries 0..n-1 filled with {3000, 40, 80}; entry n terminator hw=0
    for i in range(n):
        assert rh(mem, PTR + i * 6 + 0) == 3000, (n, i, rh(mem, PTR + i * 6))
        assert rh(mem, PTR + i * 6 + 2) == 40
        assert rh(mem, PTR + i * 6 + 4) == 80
    assert rh(mem, PTR + n * 6) == 0, ("terminator", n)
    n_cnt += 1

res = {"cases": n_cnt,
       "0x09454": "n<=19: ptr=0x9410(n+1); [0x2000BECC]=ptr; for i<n ptr[i]={3000,40,80}; ptr[n].hw=0; tail 0x93AA(ptr)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
