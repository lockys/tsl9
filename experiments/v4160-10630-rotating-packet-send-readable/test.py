import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C12A08 = 0x12a08
FLAG = 0x2000BFB8   # auipc(0x1063a) - 1666
GP328 = GP + 328
T = 0x1A4F4         # auipc(0x10652) + 0xA000 - 350
BUF = SP - 32 + 4   # &sp[4]
STOPS = {C12A08, DONE}


def drive(flag, idx, table):
    mem = {FLAG: flag & 0xff, GP328: idx & 0xff}
    for i, b in enumerate(table):
        mem[T + i] = b & 0xff
    ev = []
    pc, regs = 0x10630, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem.get(GP328, 0) & 0xff, None
        if pc == C12A08:
            base = r["a0"]
            pkt = [mem.get(base + i, 0) & 0xff for i in range(12)]
            ev.append(("12a08", base))
            return ev, mem.get(GP328, 0) & 0xff, pkt


random.seed(0x10630 & 0xffff)
n = 0
for _ in range(20000):
    flag = random.choice([0, random.randrange(1, 256)])
    idx = random.randrange(16)
    table = [random.randrange(256) for _ in range(34)]
    ev, newidx, pkt = drive(flag, idx, table)

    row = 17 if flag != 0 else 0
    exp = [0x1C, 0x02,                 # 540 LE
           8,                          # [sp+6]
           table[row],                 # [sp+7] = T[row]
           0, 0, 0, 0,                 # [sp+8..11]
           0,                          # [sp+12]
           (idx << 4) & 0xFF,          # [sp+13]
           table[row + idx + 1],       # [sp+14] = T[row + idx + 1]
           0]                          # [sp+15]
    assert ev == [("12a08", BUF)], ev
    assert pkt == exp, (flag, idx, pkt, exp)
    assert newidx == ((idx + 1) & 15), (idx, newidx)
    n += 1

res = {"cases": n,
       "packet": "hw540; 8; T[row]; 0,0,0,0; 0; idx<<4; T[row+idx+1]; 0  -> 0x12A08(&pkt)",
       "row": "row = (flag[0x2000BFB8] ? 17 : 0); table base 0x1A4F4",
       "idx": "gp[328] rotating 0..15"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
