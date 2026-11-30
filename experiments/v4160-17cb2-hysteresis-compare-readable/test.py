import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
FLAG = 0x20005000   # &flag byte (a0)
WORD = 0x20005010   # &status word (a2)
STOPS = {DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(flag, mode, word, mask_hi, mask_lo, value, thr):
    mem = {FLAG: flag & 0xff}
    wr(mem, WORD, word)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": FLAG, "a1": mode, "a2": WORD,
            "a3": mask_hi, "a4": mask_lo, "a5": value, "a6": thr}
    pc, r, _ = run(0x17cb2, regs, mem, stops=STOPS, limit=60)
    assert pc == DONE, hex(pc)
    return mem.get(FLAG, 0) & 0xff, rw(mem, WORD)


def model(flag, mode, word, mask_hi, mask_lo, value, thr):
    if (flag & 0xff) == 0:
        return flag & 0xff, word & M
    d = (value - thr + 5) & M
    if d > 10:
        cmp = 1 if (value & M) > (thr & M) else 0   # sltu(thr, value)
        if mode != 0:
            new_flag = cmp
            if (value & M) > (thr & M):
                word |= mask_hi
        else:
            new_flag = cmp ^ 1
            if (value & M) <= (thr & M):
                word |= mask_lo
    else:
        new_flag = 0
    return new_flag & 0xff, word & M


random.seed(0x17cb2 & 0xffff)
n = 0
for _ in range(20000):
    flag = random.choice([0, random.randrange(1, 256)])
    mode = random.choice([0, random.randrange(1, 1 << 32)])
    word = random.randrange(1 << 32)
    mask_hi = random.randrange(1 << 32)
    mask_lo = random.randrange(1 << 32)
    # values: mix near-threshold (to exercise the +/-5 band) and far
    thr = random.randrange(1 << 16)
    value = thr + random.randint(-12, 12) if random.random() < 0.6 else random.randrange(1 << 16)
    value &= M
    gf, gw = drive(flag, mode, word, mask_hi, mask_lo, value, thr)
    ef, ew = model(flag, mode, word, mask_hi, mask_lo, value, thr)
    assert gf == ef and gw == ew, (flag, mode, hex(word), value, thr, gf, ef, hex(gw), hex(ew))
    n += 1

res = {"cases": n,
       "logic": "if flag==0 noop; d=(value-thr+5); if d>10 (|value-thr|>5): flag=cmp[mode] and word|=mask; else flag=0",
       "mode!=0": "flag=(value>thr); if value>thr word|=mask_hi",
       "mode==0": "flag=(value<=thr); if value<=thr word|=mask_lo"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
