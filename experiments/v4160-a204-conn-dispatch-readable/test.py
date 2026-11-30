import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
GP172 = GP + 172; GP174 = GP + 174; GP178 = GP + 178; GP179 = GP + 179; GP180 = GP + 180
CONN = 0x20005000
A8202 = 0x8202
P56 = 0x40000 + 56
S56 = 0xC0056
AD05C = 0xd05c
AB6EA = 0xb6ea


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_a204(a0, g172, g174, g178, g179, g180, conn4, conn9, s8202, p56):
    mem = {}
    wr(mem, P56, S56)
    wr(mem, GP84, CONN)
    mem[(CONN + 4) & M] = conn4 & 0xff
    mem[(CONN + 9) & M] = conn9 & 0xff
    mem[GP172 & M] = g172 & 0xff
    mem[GP174 & M] = g174 & 0xff
    mem[GP178 & M] = g178 & 0xff
    mem[GP179 & M] = g179 & 0xff
    mem[GP180 & M] = g180 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}
    stops = {A8202, S56, AD05C, AB6EA, DONE}
    pc = 0xa204
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1; assert guard < 30
        if pc == DONE:
            term = ("ret",)
            break
        if pc == A8202:
            regs["a0"] = s8202 & M; pc = regs["ra"]; continue
        if pc == S56:
            regs["a0"] = p56 & M; pc = regs["ra"]; continue
        if pc == AD05C:
            term = ("d05c", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M); break
        if pc == AB6EA:
            term = ("b6ea", regs["a0"] & M); break
        raise AssertionError(hex(pc))
    return term, (mem.get(GP178 & M, 0), mem.get(GP179 & M, 0), mem.get(GP180 & M, 0))


def model(a0, g172, g174, g178, g179, g180, conn4, conn9, s8202, p56):
    g178 &= 0xff; g179 &= 0xff; g180 &= 0xff
    if g172 != 0:
        if a0 == 0:
            return ("ret",), (g178, g179, g180)
        if (s8202 & M) == 0:
            return ("ret",), (g178, g179, g180)
        return ("d05c", 3, 1, 0), (g178, g179, g180)
    # g172 == 0
    if a0 == 0:
        if g179 == 0:
            return ("ret",), (g178, g179, g180)
        g179 = (g179 - 1) & 0xFF
        if g179 != 0:
            return ("ret",), (g178, g179, g180)
        g178 = 1 if g178 == 0 else 0
    else:
        if g179 != 0:
            return ("ret",), (g178, g179, g180)
        g179 = a0 & 0xFF
        hi = (conn4 >> 6) & 3
        if hi == 2:
            g180 = 1 if g180 == 0 else 0
        elif hi == 3:
            g180 = 3
        elif hi == 1:
            g180 = 1
        else:
            g180 = 0
        lo = conn9 & 3
        if lo == 3:
            g178 = (p56 & M) & 1
        elif lo == 1:
            g178 = 1
        elif lo == 0:
            g178 = 0
        # lo == 2: unchanged
    # L_a26e
    if g180 != 0:
        if g180 == 3:
            code = 10 if g178 != 0 else 12
        else:
            code = 11 if g178 != 0 else 9
        return ("b6ea", code), (g178, g179, g180)
    else:
        if g174 != 0:
            return ("ret",), (g178, g179, g180)
        code = 3 if g178 != 0 else 1
        return ("b6ea", code), (g178, g179, g180)


random.seed(0xa204)
n = 0
for _ in range(60000):
    a0 = random.choice([0, 1, 2, random.randrange(256)])
    g172 = random.choice([0, random.randrange(1, 256)])
    g174 = random.choice([0, random.randrange(1, 256)])
    g178 = random.randrange(256)
    g179 = random.choice([0, 1, 2, random.randrange(256)])
    g180 = random.choice([0, 1, 3, random.randrange(256)])
    conn4 = random.randrange(256)
    conn9 = random.randrange(256)
    s8202 = random.choice([0, random.randrange(1, 1 << 32)])
    p56 = random.randrange(1 << 32)
    got = run_a204(a0, g172, g174, g178, g179, g180, conn4, conn9, s8202, p56)
    exp = model(a0, g172, g174, g178, g179, g180, conn4, conn9, s8202, p56)
    assert got == exp, (a0, g172, g174, g178, g179, g180, conn4, conn9, s8202, p56, got, exp)
    n += 1

res = {"cases": n,
       "0xA204": "connection command dispatch over gp[172,174,178,179,180], conn[4]>>6, conn[9]&3; "
                 "gp172!=0 -> 0x8202 gate -> d05c(3,1,0); gp172==0 -> update state bytes then "
                 "b6ea(code 9/10/11/12 from gp[180],gp[178]) or (gp[180]==0) b6ea(1/3) unless gp[174]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
