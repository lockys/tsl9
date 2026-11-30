import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C17F80 = 0x17f80
G_CODE = 0x2000C928   # byte = code
G_FLG0 = 0x2000C927   # byte = 0
G_STAT = 0x2000C92C   # word status (OR-merge or overwrite)
STOPS = {C17F80, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(status, code, flag, pre_stat, pre_flg0, pre_code):
    mem = {}
    wr(mem, G_STAT, pre_stat)
    mem[G_FLG0] = pre_flg0 & 0xff
    mem[G_CODE] = pre_code & 0xff
    ev = []
    pc, regs = 0x1802e, {"sp": SP, "gp": GP, "ra": DONE, "a0": status, "a1": code, "a2": flag}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C17F80:
            ev.append(("17f80",)); return ev, mem


random.seed(0x1802e & 0xffff)
n = 0
for _ in range(20000):
    status = random.randrange(1 << 32)
    code = random.randrange(1 << 32)
    flag = random.choice([0, random.randrange(1, 1 << 32)])
    pre_stat = random.randrange(1 << 32)
    ev, mem = drive(status, code, flag, pre_stat, random.randrange(256), random.randrange(256))

    assert ev == [("17f80",)], ev
    assert mem.get(G_CODE, 0) == (code & 0xff), (code, mem.get(G_CODE))
    assert mem.get(G_FLG0, 0xff) == 0, mem.get(G_FLG0)
    exp = (status | pre_stat) & M if flag == 0 else status & M
    assert rw(mem, G_STAT) == exp, (hex(status), hex(pre_stat), flag, hex(rw(mem, G_STAT)), hex(exp))
    n += 1

res = {"cases": n,
       "effect": "[0x2000C928]=code.b; [0x2000C927]=0; [0x2000C92C]= flag? status : (status | old); tailcall 0x17F80"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
