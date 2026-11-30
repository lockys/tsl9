import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
P76 = 0x40000 + 76
S76 = 0xC0076
FA = 0x1FFFF7EC
FB = 0x1FFFF7E8
DST = 0x20010000
PTR = 0x20011000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def seed_factory(mem, factory):
    # factory: dict of absolute addr -> byte for the 14-byte-id source region 0x1FFFF7E8..7F3
    for a, b in factory.items():
        mem[a & M] = b & 0xff


def expected_id(factory):
    # id[0..7] = [0x1FFFF7EC..], id[8..13] = [0x1FFFF7E8..]
    out = []
    for i in range(8):
        out.append(factory[(FA + i) & M])
    for i in range(6):
        out.append(factory[(FB + i) & M])
    return out


def run_with_copy(entry, regs0, mem, extra_stops=()):
    """Run, performing provider+76 copies in-harness so buffers get filled."""
    regs = dict(regs0)
    stops = {S76, DONE} | set(extra_stops)
    pc = entry
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1
        assert guard < 40
        if pc == DONE:
            return regs["a0"] & M, events
        if pc == S76:
            dst = regs["a0"] & M; src = regs["a1"] & M; ln = regs["a2"] & M
            events.append((dst, src, ln))
            for i in range(ln):
                mem[(dst + i) & M] = mem.get((src + i) & M, 0)
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


def make_factory():
    f = {}
    for i in range(14):             # 0x1FFFF7E8 .. 0x1FFFF7F5 covers both ranges
        f[(FB + i) & M] = random.randrange(256)
    # ensure both ranges fully covered (FA=FB+4 .. FA+7 = FB+11)
    for i in range(8):
        f.setdefault((FA + i) & M, random.randrange(256))
    return f


random.seed(0x92ba)
n = 0
# --- 0x92BA ---
for _ in range(10000):
    factory = make_factory()
    mem = {}
    wr(mem, P76, S76)
    seed_factory(mem, factory)
    _, events = run_with_copy(0x92ba, {"sp": SP, "gp": GP, "ra": DONE, "a0": DST}, mem)
    assert events == [(DST, FA, 8), (DST + 8, FB, 6)], events
    got = [mem.get((DST + i) & M, 0) for i in range(14)]
    assert got == expected_id(factory), (got, expected_id(factory))
    n += 1

# --- 0x92F2 ---
for _ in range(10000):
    factory = make_factory()
    eid = expected_id(factory)
    length = random.choice([14, 14, 13, 15, random.randrange(32)])
    match = random.random() < 0.5
    mem = {}
    wr(mem, P76, S76)
    seed_factory(mem, factory)
    if match:
        ptr_bytes = list(eid)
    else:
        ptr_bytes = list(eid)
        j = random.randrange(14)
        ptr_bytes[j] = (ptr_bytes[j] + 1 + random.randrange(255)) & 0xff
    for i, b in enumerate(ptr_bytes):
        mem[(PTR + i) & M] = b
    ret, _ = run_with_copy(0x92f2, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR, "a1": length}, mem)
    if length != 14:
        exp = 1
    else:
        exp = 0 if ptr_bytes[:14] == eid else 1
    assert ret == exp, (length, match, ret, exp)
    n += 1

res = {"cases": n,
       "0x92BA": "device id = copy(dst,0x1FFFF7EC,8) ++ copy(dst+8,0x1FFFF7E8,6)",
       "0x92F2": "len!=14 ->1; else build local id, compare ptr[0..13]; 0 if equal else 1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
