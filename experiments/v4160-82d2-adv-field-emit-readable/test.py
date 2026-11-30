import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000C794          # auipc s5,0x20004 @0x82f2 ; +1186
PROV = 0x40000
COPY = PROV + 76            # [0x4004C] = provider copy fn ptr
COPY_STUB = 0xC0DE0
A8A56 = 0x8a56
DESC = 0x20010000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def seed_entry(mem, idx, h2, b4, b5):
    base = TABLE + idx * 4
    mem[(base + 2) & M] = h2 & 0xff
    mem[(base + 3) & M] = (h2 >> 8) & 0xff
    mem[(base + 4) & M] = b4 & 0xff
    mem[(base + 5) & M] = b5 & 0xff


def run_82d2(entries, desc):
    mem = {}
    wr(mem, COPY, COPY_STUB)            # provider copy pointer
    for idx, (h2, b4, b5) in enumerate(entries):
        seed_entry(mem, idx, h2, b4, b5)
    wr(mem, DESC + 0, desc["h0"], 2)
    mem[(DESC + 2) & M] = desc["len"] & 0xff
    mem[(DESC + 11) & M] = desc["b11"] & 0xff

    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": DESC}
    stops = {COPY_STUB, A8A56, DONE}
    pc = 0x82d2
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=5000)
        guard += 1
        assert guard < 50, "runaway"
        if pc == DONE:
            return regs["a0"] & M, events
        if pc == COPY_STUB:
            events.append(("copy", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M))
            pc = regs["ra"]
        elif pc == A8A56:
            a2 = regs["a2"] & M
            hdr4 = mem.get(a2 & M, 0)
            hdr5 = mem.get((a2 + 1) & M, 0)
            events.append(("emit", regs["a0"] & M, regs["a1"] & M, regs["a3"] & M, hdr4, hdr5))
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


def model(entries, desc):
    s4 = 0
    events = []
    h0 = desc["h0"] & 0xFFFF
    length = desc["len"] & 0xff
    b11 = desc["b11"] & 0xff
    for (h2, b4, b5) in entries:
        h2 &= 0xFFFF; b4 &= 0xff; b5 &= 0xff
        if h2 == 0xFFFE:
            continue
        if b5 != 2:
            continue
        if b4 == 0:
            continue
        s4 = b4
        if length > 8:          # bltu 8, len  -> skip emit when len>8
            continue
        hdr5 = h0 & 0xff
        hdr4 = ((h0 >> 8) | (b11 << 4)) & 0xff
        events.append(("copy", SP - 64 + 6, DESC + 3, length))
        events.append(("emit", h2, 192, (length + 2) & M, hdr4, hdr5))
    return s4, events


random.seed(0x82d2)
n = 0
for _ in range(20000):
    entries = []
    for _i in range(2):
        pick = random.random()
        if pick < 0.5:
            h2 = random.randrange(0x10000)
            b4 = random.randrange(0, 256)
            b5 = random.choice([2, random.randrange(256)])
        else:
            h2 = random.choice([0xFFFE, random.randrange(0x10000)])
            b4 = random.choice([0, random.randrange(256)])
            b5 = random.choice([2, 0, random.randrange(256)])
        entries.append((h2, b4, b5))
    desc = {"h0": random.randrange(0x10000),
            "len": random.choice([random.randrange(0, 9), random.randrange(0, 256)]),
            "b11": random.randrange(256)}
    got_r, got_e = run_82d2(entries, desc)
    exp_r, exp_e = model(entries, desc)
    assert got_r == exp_r, ("ret", entries, desc, got_r, exp_r)
    assert got_e == exp_e, ("events", entries, desc, got_e, exp_e)
    n += 1

res = {"cases": n,
       "0x82D2": "scan 2 table entries @0x2000C794 (stride 4): entry passes if half@2!=0xFFFE & "
                 "byte@5==2 & byte@4!=0; return=byte@4 of last passing entry; if desc.byte@2<=8 "
                 "emit: copy(sp+6, desc+3, len); 0x8A56(entry.half@2, 192, &hdr, len+2) with "
                 "hdr5=desc@0&0xFF, hdr4=((desc@0>>8)|(desc@11<<4))&0xFF"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
