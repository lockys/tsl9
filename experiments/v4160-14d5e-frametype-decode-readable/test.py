import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
FRAMEP = 0x20060000
RET = 0x14da2   # default: return

MAP = {130: 0x1505c, 258: 0x15068, 259: 0x1507e, 280: 0x14dc2, 297: 0x1508a,
       306: 0x15096, 325: 0x150a6, 505: 0x150b2, 524: 0x14dea, 553: 0x150be,
       568: 0x14e0e, 579: 0x150d0, 585: 0x150dc, 599: 0x150ee, 602: 0x150fa,
       605: 0x14e42, 614: 0x15106, 627: 0x14e66, 658: 0x15114, 659: 0x1511a,
       692: 0x15126, 694: 0x14ea8, 737: 0x1512c, 741: 0x15138, 755: 0x1513c,
       799: 0x14ecc, 801: 0x15148, 818: 0x15154, 819: 0x15176}
HIGH = 0x14ed8   # types > 819 continue into the higher-range subtree (not mapped here)
STOPS = set(MAP.values()) | {RET, HIGH, DONE}


def drive(t):
    mem = {FRAMEP: t & 0xff, FRAMEP + 1: (t >> 8) & 0xff}
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    pc = 0x14d5e
    regs = {"sp": SP, "gp": GP, "ra": DONE, "s0": FRAMEP}
    pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
    return pc


n = 0
for t in range(0, 820):   # extraction covers types <= 819; larger types go to the higher-range subtree
    got = drive(t)
    exp = MAP.get(t, RET)
    assert got == exp, (t, hex(got), hex(exp))
    n += 1
# spot-check that types > 819 route into the higher-range subtree
for t in (820, 900, 1000, 1023):
    assert drive(t) == HIGH, (t, hex(drive(t)))
res = {"types_checked": n, "handled": len(MAP), "default": "0x14DA2 (return)", "high_range": ">819 -> 0x14ED8"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
