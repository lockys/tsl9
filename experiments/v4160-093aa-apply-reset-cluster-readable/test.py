import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
G1 = 0x2000BEC0; G2 = 0x2000BEC2; G3 = 0x2000BEC1; G4 = 0x2000BEBC
R400 = 0x40000400; R424 = 0x40000424; R42C = 0x4000042C; R43C = 0x4000043C
PTR = 0x20007C00
STOPS = {DONE}


def rh(mem, a):
    return (mem.get(a, 0) | (mem.get(a + 1, 0) << 8)) & 0xFFFF


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive_93aa(b2, g1, ctrl):
    mem = {}
    for i in range(4):
        mem[(GP84 + i) & M] = (PTR >> (8 * i)) & 0xff
    mem[PTR + 2] = b2 & 0xff
    mem[G1] = g1 & 0xff
    mem[G2] = 0x55; mem[G3] = 0x66
    for i in range(4):
        mem[G4 + i] = 0x77
    for i in range(2):
        mem[R400 + i] = (ctrl >> (8 * i)) & 0xff
        mem[R424 + i] = 0xAB
    pc, r, _ = run(0x93aa, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=60)
    assert pc == DONE, hex(pc)
    return mem


def drive_93ee():
    mem = {}
    mem[R400] = 0x0F; mem[R400 + 1] = 0x01   # ctrl = 0x010F
    pc, r, _ = run(0x93ee, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=60)
    assert pc == DONE, hex(pc)
    return mem


random.seed(0x93aa & 0xffff)
n = 0
for _ in range(20000):
    b2 = random.randrange(256); g1 = random.randrange(256); ctrl = random.randrange(1 << 16)
    mem = drive_93aa(b2, g1, ctrl)
    if (b2 | g1) != 0:
        assert mem.get(G2) == 0 and mem.get(G3) == 0 and rw(mem, G4) == 0
        assert rh(mem, R424) == 0
        assert rh(mem, R400) == (ctrl | 1), (ctrl, rh(mem, R400))
    else:
        assert mem.get(G2) == 0x55 and rh(mem, R400) == (ctrl & 0xFFFF)
    n += 1

mem = drive_93ee()
assert rh(mem, R42C) == 0xFFFF
assert rh(mem, R43C) == 0
assert rh(mem, R400) == (0x010F & ~1)   # bit0 cleared

res = {"cases": n,
       "0x93AA": "if ([*(gp+84)][2] | [0x2000BEC0]): clear globals + [0x40000424]=0; [0x40000400] |= 1 (apply)",
       "0x93EE": "[0x4000042C]=0xFFFF; [0x4000043C]=0; [0x40000400] &= ~1 (reset)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
