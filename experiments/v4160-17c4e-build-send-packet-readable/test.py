import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C12A08 = 0x12a08
G = 0x2000C920       # auipc(0x17c5a) - 826
G4 = G + 4
STOPS = {C12A08, DONE}
BUF = SP - 32 + 4    # &sp[4]


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(gw, g4):
    mem = {}
    wr(mem, G, gw)
    mem[G4] = g4 & 0xff
    ev = []
    pc, regs = 0x17c4e, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == C12A08:
            ev.append(("12a08", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x17c4e & 0xffff)
n = 0
for _ in range(20000):
    gw = random.randrange(1 << 32)
    g4 = random.randrange(256)
    ev, mem = drive(gw, g4)
    assert ev == [("12a08", BUF)], ev
    b = [mem.get(BUF + i, 0) & 0xff for i in range(12)]
    exp = [0xF3, 0x04,                      # halfword 1267
           g4 & 0xff,                       # G[4]
           gw & 0xff, (gw >> 8) & 0xff, (gw >> 16) & 0xff, (gw >> 24) & 0xff,  # G word bytes
           b[7], b[8], b[9], b[10],         # offsets 7..10 untouched by this routine
           0x00]                            # [sp+15]
    assert b[0:7] == exp[0:7], (hex(gw), g4, b[0:7], exp[0:7])
    assert b[11] == 0, b[11]
    n += 1

res = {"cases": n,
       "packet": "buf[0:2]=1267(LE); buf[2]=G[4]; buf[3:7]=G.word (LE); buf[11]=0; 0x12A08(&buf)",
       "global": "G = 0x2000C920"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
