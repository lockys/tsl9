import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SLOT72 = 0x40000 + 72; STUB = 0xBEE0
NOTIFY = 0x13c4e
SNAP = GP + 232            # 0x200040E8
REC = 0x2000D000
BUF_D0EE = 0x2000BF38; PTR_D1A8 = 0x2000BF48


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def seed_snap(mem, s):
    for i in range(4):
        mem[(SNAP + i) & M] = s[i]


def rdsnap(mem):
    return tuple(mem.get((SNAP + i) & M) for i in range(4))


random.seed(0xd0ee)
n = 0

# ---- 0xD0EE: provider_read(0x2000BF38, 0, 16) ----
for _ in range(3000):
    mem = {}; wr(mem, SLOT72, STUB)
    pc, r, _ = run(0xd0ee, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, STUB}, limit=400)
    assert pc == STUB and (r["a0"] & M) == BUF_D0EE and (r["a1"] & M) == 0 and (r["a2"] & M) == 16
    n += 1

# ---- 0xD104 and 0xD14A change detectors ----
for entry, offs in ((0xd104, (3, 4, 5, 6)), (0xd14a, (3, 5, 7, 9))):
    for _ in range(15000):
        snap = [random.randrange(256) for _ in range(4)]
        rec = {}
        fields = [random.randrange(256) for _ in range(4)]
        # 50% force a match
        if random.random() < 0.5:
            fields = snap[:]
        mem = {}
        seed_snap(mem, snap)
        for off, val in zip(offs, fields):
            mem[(REC + off) & M] = val
        pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": REC}, mem, stops={DONE, NOTIFY}, limit=600)
        if tuple(snap) == tuple(fields):
            assert pc == DONE, (pc, entry)
            assert rdsnap(mem) == tuple(snap)
        else:
            assert pc == NOTIFY, (pc, entry)
            assert rdsnap(mem) == tuple(fields), (rdsnap(mem), fields)
        n += 1

# ---- 0xD190: return &snap ----
for _ in range(2000):
    pc, r, _ = run(0xd190, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == (SNAP & M)
    n += 1

# ---- 0xD196: provider_read(&snap, 0, 4) ----
for _ in range(3000):
    mem = {}; wr(mem, SLOT72, STUB)
    pc, r, _ = run(0xd196, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE, STUB}, limit=400)
    assert pc == STUB and (r["a0"] & M) == (SNAP & M) and (r["a1"] & M) == 0 and (r["a2"] & M) == 4
    n += 1

# ---- 0xD1A8: return 0x2000BF48 ----
for _ in range(2000):
    pc, r, _ = run(0xd1a8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == PTR_D1A8
    n += 1

res = {"cases": n,
       "0xD0EE": "tail provider[+72](0x2000BF38, 0, 16)",
       "0xD104": "4-byte change detect vs [gp+232..235] from rec[3,4,5,6]; changed-> tail 0x13C4E",
       "0xD14A": "4-byte change detect from rec[3,5,7,9]; changed-> tail 0x13C4E",
       "0xD190": "return &[gp+232]",
       "0xD196": "tail provider[+72](&[gp+232], 0, 4)",
       "0xD1A8": "return 0x2000BF48"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
