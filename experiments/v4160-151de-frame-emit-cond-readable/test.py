import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
EMIT = 0x82a8; RET = 0x14da2; PROC = 0xb730
FRAMEP = 0x20060000
ENTRY = {962: 0x151de, 1021: 0x1526e, 1250: 0x1528a, 1251: 0x1529c}
STOPS = {EMIT, RET, PROC, DONE}


def drive(entry, frame3):
    mem = {FRAMEP + 3: frame3}
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "s0": FRAMEP}, mem, stops=STOPS, limit=400)
    if pc == EMIT:
        return ("emit", r["a0"], r["a1"], r["a2"] - FRAMEP)
    if pc == RET:
        return ("ret",)
    if pc == PROC:
        return ("proc", r["a0"] - FRAMEP)
    return ("other", hex(pc))


def model(ft, f3):
    if ft == 962:
        m = f3 & 3
        if m == 0: return ("emit", 0, 9, 0)
        if m == 1: return ("emit", 0, 10, 0)
        return ("proc", 0)
    if ft == 1021:
        return ("emit", 0, 14, 0) if (f3 & 7) == 0 else ("ret",)
    if ft == 1250:
        return ("emit", 0, 16, 0) if (f3 & 7) == 5 else ("ret",)
    if ft == 1251:
        return ("emit", 0, 17, 0) if (f3 & 7) == 5 else ("ret",)


n = 0
for ft, entry in ENTRY.items():
    for f3 in range(256):
        got = drive(entry, f3)
        assert got == model(ft, f3), (ft, f3, got)
        n += 1
res = {"checked": n, "conds": {"962": "frame[3]&3", "1021/1250/1251": "frame[3]&7"}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
