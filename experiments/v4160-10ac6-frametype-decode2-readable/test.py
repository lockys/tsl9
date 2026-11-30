import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C106C0 = 0x106c0
FLAG2 = 0x2000BFC4   # auipc(0x10b0c) + 1208
PTR = 0x20007200
STOPS = {C106C0, DONE}


def drive(entry, p3, p4, p5):
    mem = {PTR + 3: p3 & 0xff, PTR + 4: p4 & 0xff, PTR + 5: p5 & 0xff}
    pc, regs = entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}
    pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=100)
    assert pc == C106C0, hex(pc)
    return r["a0"] & M, mem.get(FLAG2, 0) & 0xff


def model_10ac6(typ, b4):
    if typ & 64: return 83
    if b4 & 32: return 84
    if typ & 0x80: return 85
    if b4 & 16: return 86
    if (typ & 16) == 0: return 82
    return 87


def model_10b0a(b4, b5):
    if b4 & 64: return 87
    if b5 & 1: return 86
    if b5 & 2: return 84
    if (b5 & 4) == 0: return 82
    if b4 & 16: return 83
    if (b4 & 32) == 0: return 82
    return 85


random.seed(0x10ac6 & 0xffff)
n = 0
for _ in range(20000):
    p3 = random.randrange(256); p4 = random.randrange(256); p5 = random.randrange(256)
    code, _ = drive(0x10ac6, p3, p4, p5)
    assert code == model_10ac6(p3, p4), ("10ac6", p3, p4, code)

    code2, flag2 = drive(0x10b0a, p3, p4, p5)
    assert code2 == model_10b0a(p4, p5), ("10b0a", p4, p5, code2)
    assert flag2 == 1, ("10b0a flag", flag2)
    n += 1

res = {"cases": n,
       "0x10AC6": "ptr[3]/ptr[4] bit-priority -> 83/84/85/86/82/87, tailcall 0x106C0",
       "0x10B0A": "[0x2000BFC4]=1; ptr[4]/ptr[5] bit-priority -> 87/86/84/82/83/82/85, tailcall 0x106C0"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
