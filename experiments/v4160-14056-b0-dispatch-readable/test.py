import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x1A6A4
WORDS = [0xffff9e8a, 0xffff9e9a, 0xffff9ea6, 0xffffa09a, 0xffffa0a4]
TARGETS = [0x1452e, 0x1453e, 0x1454a, 0x1473e, 0x14748]
EPI = 0x14098
REC = 0x2000DC00


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(rec0):
    mem = {REC & M: rec0}
    for i, w in enumerate(WORDS):
        wr(mem, TABLE + 4 * i, w)              # seed the jump table (data, read via lw)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0, "s0": REC, "s1": 0x55}
    pc, r, _ = run(0x14512, regs, mem, stops=set(TARGETS) | {EPI, DONE}, limit=2000)
    return pc


random.seed(0x14512)
n = 0
for _ in range(20000):
    rec0 = random.choice([0, 1, 2, 3, 4, random.randrange(256)])
    pc = drive(rec0)
    exp = TARGETS[rec0] if rec0 <= 4 else EPI
    assert pc == exp, (rec0, hex(pc), hex(exp))
    n += 1

res = {"cases": n,
       "scope": "B0 (cmd 0xB0=176) vehicle-status sub-dispatch 0x14512 (jump table @0x1A6A4)",
       "mapping": "rec[0]>4 -> return; else jump table[rec[0]] -> "
                  "{0:0x1452E,1:0x1453E,2:0x1454A,3:0x1473E,4:0x14748}"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
