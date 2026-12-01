import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
QUERY = 0x8202; LATCH = 0xb6f4; D05C = 0xd05c; ADD = 0x9124
GATE = GP + 354; C268 = 0x2000C268
AB02 = 0xab02


def wh(mem, a, v):
    mem[a & M] = v & 0xff; mem[(a + 1) & M] = (v >> 8) & 0xff


def drive(mode, gate_v, c268, query_ret):
    mem = {GATE & M: gate_v}
    wh(mem, C268, c268)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": mode}
    stops = {DONE, QUERY, LATCH, D05C, ADD}
    pc, r, _ = run(0xac0a, regs, mem, stops=stops, limit=6000)
    latched = []
    while pc in (QUERY, LATCH):
        if pc == QUERY:
            r["a0"] = query_ret
        else:
            latched.append(r["a0"] & M)
            r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=6000)
    args = (r.get("a0", 0) & M, r.get("a1", 0) & M, r.get("a2", 0) & M, r.get("a3", 0) & M)
    return pc, args, latched


random.seed(0xac0a)
n = 0

for _ in range(40000):
    mode = random.randrange(4)
    gate = random.choice([0, 0, random.randrange(1, 256)])   # bias toward both regimes
    c268 = random.randrange(1 << 16)
    q = random.randrange(4)
    pc, args, latched = drive(mode, gate, c268, q)
    bit = (c268 >> 8) & 1

    if gate == 0:
        assert pc == D05C and latched == []
        if mode == 0:
            assert args[:3] == (1, 1, 0), args
        elif bit == 0:
            assert args[:3] == (3, 1, 0), args
        else:
            assert args[:3] == (3, 2, 0), args
    else:
        if q == mode:
            assert pc == DONE and latched == []
        else:
            assert latched == [13], latched
            if mode == 0 or bit == 0:
                assert pc == DONE, (pc, mode, bit)
            else:
                assert pc == ADD, pc
                assert args == (AB02, 0, 300, 0), args
    n += 1

res = {"cases": n,
       "0xAC0A": "gate=[gp+354]; bit=([0x2000C268]>>8)&1; "
                 "gate==0: mode==0->D05C(1,1,0), bit==0->D05C(3,1,0), else D05C(3,2,0); "
                 "gate!=0: if query_8202()==mode return; latch_b6f4(13); if mode==0||bit==0 "
                 "return; tail sched_add_9124(&0xAB02,0,300,0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
