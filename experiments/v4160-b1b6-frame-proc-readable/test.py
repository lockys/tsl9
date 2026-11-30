import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
ED00 = 0xed00; FSEND = 0x12a08
CFG = GP + 198
FRAMEP = 0x20060000
STOPS = {ED00, FSEND, DONE}


def drive(frame, cfg, ed00_ret):
    mem = {CFG: cfg}
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc = 0xb1b6
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": FRAMEP}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev + [("ret",)], mem
        if pc == ED00:
            ev.append(("ed00", r["a0"] - FRAMEP, r["a1"])); regs = dict(r, a0=ed00_ret); pc = r["ra"]
        elif pc == FSEND:
            ev.append(("fsend", r["a0"] - FRAMEP)); return ev, mem


random.seed(0xb1b6 & 0xffff)
n = 0
for _ in range(20000):
    frame = [random.randrange(256) for _ in range(16)]
    cfg = random.randrange(256)
    ed00_ret = random.randrange(1 << 32)
    ev, mem = drive(frame, cfg, ed00_ret)

    if (cfg & 0x80) == 0:
        assert ev == [("ret",)], (cfg, ev)
        assert mem[CFG] == cfg
    else:
        v = cfg & 0x7f
        exp_f3 = frame[3]
        if v <= 1:
            exp_f3 = (frame[3] & 0xE3) | ((v & 7) << 2)
        elif v == 2:
            exp_f3 = (frame[3] & 0xE3) | 0x18
        assert mem[CFG] == v, (cfg, mem[CFG])
        assert mem[FRAMEP + 3] == (exp_f3 & 0xff)
        assert mem[FRAMEP + 9] == ((frame[9] + 16) & 0xff)
        assert mem[FRAMEP + 10] == (ed00_ret & 0xff)
        assert ev == [("ed00", 0, 7), ("fsend", 0)], ev
    n += 1
res = {"cases": n, "gate": "gp[198] bit7", "send": "0x12A08"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
