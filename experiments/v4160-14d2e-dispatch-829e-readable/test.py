import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SELECT = 0x829e
TBL = 0x1a6b8
TBL_WORDS = []
import pathlib as _p
binf = open(str(_p.Path(__file__).resolve().parents[2] / "firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin"), "rb").read()
for i in range(7):
    TBL_WORDS.append(int.from_bytes(binf[(TBL - 0x8000) + i * 4:(TBL - 0x8000) + i * 4 + 4], "little"))
CASES = {0: 0x14d52, 1: 0x14d5e, 2: 0x153ba, 3: 0x153da, 4: 0x153fa, 5: 0x1543a, 6: 0x1547a}
OUT = 0x1549a
TARGETS = {v: k for k, v in CASES.items()}
STOPS = {SELECT, OUT, DONE} | set(CASES.values())


def drive(arg, sel_ret):
    mem = {}
    for k, w in enumerate(TBL_WORDS):
        for j in range(4):
            mem[TBL + k * 4 + j] = (w >> (8 * j)) & 0xff
    pc = 0x14d2e
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": arg}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == SELECT:
            regs = dict(r, a0=sel_ret); pc = r["ra"]
            continue
        if pc == OUT:
            return ("out", r["s0"])
        if pc in TARGETS:
            return ("case", TARGETS[pc], r["s0"])
        if pc == DONE:
            return ("done",)


random.seed(829829)
n = 0
for _ in range(40):
    for sel in range(16):
        arg = random.randrange(1 << 32)
        got = drive(arg, sel)
        if sel <= 6:
            assert got == ("case", sel, arg), (sel, got)
        else:
            assert got == ("out", arg), (sel, got)
        n += 1
res = {"cases": n, "cases_map": {str(k): hex(v) for k, v in CASES.items()}, "out_of_range": hex(OUT)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
