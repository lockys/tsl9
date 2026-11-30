import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
GP175 = GP + 175; GP176 = GP + 176
CONN = 0x20005000
A829E = 0x829e; A81DE = 0x81de; A_A204 = 0xa204; A821E = 0x821e
A9124 = 0x9124; A10816 = 0x10816
CB_9F74 = 0x9f74


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_a2ee(s0, state, role, ready, g176, conn3):
    mem = {}
    wr(mem, GP84, CONN)
    mem[(CONN + 3) & M] = conn3 & 0xff
    mem[GP176 & M] = g176 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": s0}
    stops = {A829E, A81DE, A_A204, A821E, A9124, A10816, DONE}
    pc = 0xa2ee
    a204_called = [False]
    ready_arg = [None]
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1; assert guard < 30
        if pc == DONE:
            term = ("ret",); break
        if pc == A829E:
            regs["a0"] = state & M; pc = regs["ra"]; continue
        if pc == A81DE:
            regs["a0"] = role & M; pc = regs["ra"]; continue
        if pc == A_A204:
            a204_called[0] = True; regs["a0"] = 0; pc = regs["ra"]; continue
        if pc == A821E:
            ready_arg[0] = regs["a0"] & M; regs["a0"] = ready & M; pc = regs["ra"]; continue
        if pc == A10816:
            term = ("10816", regs["a0"] & M); break
        if pc == A9124:
            term = ("9124", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M, regs["a3"] & M); break
        raise AssertionError(hex(pc))
    return term, a204_called[0], ready_arg[0], (mem.get(GP175 & M, 0), mem.get(GP176 & M, 0))


def model(s0, state, role, ready, g176, conn3):
    g175_out = 0; g176_out = g176 & 0xff
    if (state & M) != 1:
        return ("10816", s0 & M), False, None, (g175_out, g176_out)
    a204 = bool(role & 1)
    if role & 2:
        # 0x821E(2) is called
        if (ready & M) != 0 and (s0 & M) != 0 and (conn3 & 15) != 15:
            g176_out = (g176 + 1) & 3
            g175_out = 1
            return ("9124", CB_9F74, 0, (s0 * 1000) & M, 0), a204, 2, (g175_out, g176_out)
        else:
            return ("ret",), a204, 2, (g175_out, g176_out)
    else:
        return ("ret",), a204, None, (g175_out, g176_out)


random.seed(0xa2ee)
n = 0
for _ in range(60000):
    s0 = random.choice([0, 1, 2, random.randrange(1 << 16)])
    state = random.choice([0, 1, 2, random.randrange(256)])
    role = random.choice([0, 1, 2, 3, 4, random.randrange(256)])
    ready = random.choice([0, random.randrange(1, 256)])
    g176 = random.randrange(256)
    conn3 = random.randrange(256)
    got = run_a2ee(s0, state, role, ready, g176, conn3)
    # g175 only observable when written; model g175_out is the written value or 0 (unwritten stays 0 in fresh mem)
    exp = model(s0, state, role, ready, g176, conn3)
    assert got == exp, (s0, state, role, ready, g176, conn3, got, exp)
    n += 1

res = {"cases": n,
       "0xA2EE": "state=0x829E(); if state!=1 tail 0x10816(s0); else role=0x81DE(); if role&1 "
                 "0xA204(s0); if role&2 { if 0x821E(2) && s0 && (conn[3]&15)!=15: gp[176]=(gp[176]+1)&3, "
                 "gp[175]=1, tail scheduler_add(0x9F74,0,s0*1000,0) else ret } else ret"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
