import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
H = 0x16b0a
F360 = GP + 360; F361 = GP + 361; F362 = GP + 362
STOPS = {H, DONE}


def drive(cfg):
    mem = {F360: cfg, F361: 0xAA, F362: 0xBB}
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc, regs = 0x17002, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev, mem
        if pc == H:
            ev.append(("h", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


for cfg in range(256):
    ev, mem = drive(cfg)
    exp = []
    f = cfg
    a1, a2 = 0xAA, 0xBB
    if f & 1:
        f &= ~1; exp.append(("h", 1)); a1 = 0
    if f & 2:
        f &= ~2; exp.append(("h", 2)); a2 = 0
    assert ev == exp, (cfg, ev, exp)
    assert mem[F360] == (f & 0xff), (cfg, mem[F360])
    assert mem[F361] == a1 and mem[F362] == a2, (cfg, mem[F361], mem[F362])
res = {"checked": 256, "bit0": "0x16B0A(1)+clear gp[361]", "bit1": "0x16B0A(2)+clear gp[362]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
