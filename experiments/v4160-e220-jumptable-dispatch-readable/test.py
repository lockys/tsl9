import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000

# top-level jump table at 0x1A13C: entry[i] is a signed offset added to the base 0x1A13C.
# raw words (little-endian) read from the image:
TABLE_BASE = 0x1A13C
RAW = [0xFFFF410A, 0xFFFF49FE, 0xFFFF4542, 0xFFFF4810, 0xFFFF4A10]
def tgt(w):
    off = w - (1 << 32) if w & 0x80000000 else w
    return (TABLE_BASE + off) & M
TARGETS = [tgt(w) for w in RAW]      # 5 case handlers
DEFAULT = 0xebaa
STOPS = set(TARGETS) | {DEFAULT, DONE}


def seed_table():
    mem = {}
    for i, w in enumerate(RAW):
        a = TABLE_BASE + i * 4
        for b in range(4):
            mem[(a + b) & M] = (w >> (8 * b)) & 0xff
    return mem


def run_e220(idx):
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0x11, "a1": 0x22, "a2": idx}
    pc, regs, _ = run(0xe220, regs, mem=seed_table(), stops=STOPS, limit=200)
    return pc


n = 0
# verify the 5 valid indices route to the extracted targets, and >4 routes to default
for idx in range(0, 8):
    landed = run_e220(idx)
    if idx <= 4:
        assert landed == TARGETS[idx], (idx, hex(landed), hex(TARGETS[idx]))
    else:
        assert landed == DEFAULT, (idx, hex(landed))
    n += 1

# fuzz a bit more over the valid range
random.seed(0xe220)
for _ in range(2000):
    idx = random.choice([0, 1, 2, 3, 4, 5, 6, random.randrange(256)])
    landed = run_e220(idx)
    exp = TARGETS[idx] if idx <= 4 else DEFAULT
    assert landed == exp, (idx, hex(landed), hex(exp))
    n += 1

res = {"cases": n,
       "targets": [hex(t) for t in TARGETS],
       "0xE220": "5-way jump table @0x1A13C: if a2>4 -> default 0xEBAA; else jump to "
                 "case[a2] in {0xE246, 0xEB3A, 0xE67E, 0xE94C, 0xEB4C} (offset + 0x1A13C)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
