import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
FRAMEP = 0x20060000
RET = 0x14da2

MAP = {820: 0x15182, 825: 0x14f0c, 826: 0x151a4, 850: 0x14f30, 880: 0x152d0,
       921: 0x152dc, 923: 0x152e8, 925: 0x14f6a, 947: 0x151b6, 950: 0x151d2,
       962: 0x151de, 963: 0x14f8e, 978: 0x1521c, 984: 0x15210, 991: 0x1525c,
       994: 0x15222, 995: 0x14fc8, 1001: 0x1522e, 1013: 0x14fec, 1021: 0x1526e,
       1022: 0x15262, 1025: 0x1527e, 1029: 0x15026, 1250: 0x1528a, 1251: 0x1529c,
       1267: 0x152ae, 1656: 0x1504a, 1657: 0x152ba, 2047: 0x152f4}
STOPS = set(MAP.values()) | {RET, DONE}


def drive(t):
    mem = {FRAMEP: t & 0xff, FRAMEP + 1: (t >> 8) & 0xff}
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    pc = 0x14ed8
    regs = {"sp": SP, "gp": GP, "ra": DONE, "s0": FRAMEP, "a5": t}
    pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
    return pc


n = 0
for t in range(820, 2100):
    got = drive(t)
    exp = MAP.get(t, RET)
    assert got == exp, (t, hex(got), hex(exp))
    n += 1
res = {"types_checked": n, "handled": len(MAP), "range": "820..2099", "default": "0x14DA2"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
