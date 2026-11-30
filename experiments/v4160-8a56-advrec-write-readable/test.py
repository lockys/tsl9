import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BASE = 0x2000B18C            # auipc a3,0x20002 @0x8ad6 ; +1718
GP150 = GP + 150
GP154 = GP + 154
GP148 = GP + 148
PROV = 0x40000
P316 = PROV + 316           # [0x4013C]
P80 = PROV + 80             # [0x40050]
S316 = 0xC0316
S80 = 0xC0080
SRC = 0x20012000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rb(mem, a):
    return mem.get(a & M, 0)


def rh(mem, a):
    return (mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)) & 0xFFFF


def run_8a56(key, s3, reclen, src_bytes, gp150, gp154, r316_seq, gp148_bytes):
    mem = {}
    wr(mem, P316, S316); wr(mem, P80, S80)
    # seed the two possible provider+80 arg bytes (gp[148], gp[152]) first, then the
    # key halfwords gp[150]/gp[154] -- which share this region at non-overlapping offsets.
    for i, b in enumerate(gp148_bytes):
        mem[(GP148 + i) & M] = b & 0xff
    wr(mem, GP150, gp150, 2); wr(mem, GP154, gp154, 2)
    for i, b in enumerate(src_bytes):
        mem[(SRC + i) & M] = b & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE,
            "a0": key, "a1": s3, "a2": SRC, "a3": reclen}
    stops = {S316, S80, DONE}
    pc = 0x8a56
    events = []
    r316_i = [0]
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=20000)
        guard += 1
        assert guard < 60
        if pc == DONE:
            events.append(("ret",))
            return events, mem
        if pc == S316:
            events.append(("p316", regs["a0"] & M, regs["a1"] & M))
            regs["a0"] = r316_seq[r316_i[0]] & M
            r316_i[0] += 1
            pc = regs["ra"]
        elif pc == S80:
            events.append(("p80", regs["a0"] & M, regs["a1"] & M))
            return events, mem      # tail call -> terminal
        else:
            raise AssertionError(hex(pc))


def model(key, s3, reclen, src_bytes, gp150, gp154, r316_seq, gp148_bytes):
    key &= 0xFFFF
    events = []
    if reclen > 1039:
        return events + [("ret",)], None
    c2 = None
    ri = 0
    if gp150 == key and key != 0xFFFE:
        events.append(("p316", key, GP + 128))
        if r316_seq[ri] == 1:
            c2 = 0
        ri += 1
    if c2 is None:
        if gp154 == key and key != 0xFFFE:
            events.append(("p316", key, GP + 128))
            if r316_seq[ri] == 1:
                c2 = 1
            ri += 1
    if c2 is None:
        return events + [("ret",)], None
    # build expected buffer
    p = BASE + c2 * 1062
    d = p + 6
    rl = reclen & M
    rec = {}
    rec[d + 0] = 0x55; rec[d + 1] = 0x7F
    rec[d + 2] = s3 & 0xff
    rec[d + 3] = (rl >> 8) & 0xff
    rec[d + 4] = rl & 0xff
    csum = ((rl & 0xff) + (s3 & 0xff) + ((rl >> 8) & 0xff)) & 0xff
    for i in range(rl):
        b = src_bytes[i] & 0xff
        rec[d + 5 + i] = b
        csum = (csum + b) & 0xff
    rec[d + 5 + rl] = csum
    # header region
    tot = (rl + 6) & 0xFFFF
    hdr = {p + 2: tot & 0xff, p + 3: (tot >> 8) & 0xff, p + 4: 0, p + 5: 0}
    arg = gp148_bytes[c2 * 4] & 0xff
    events.append(("p80", arg, 1))
    return events, (c2, rec, hdr)


random.seed(0x8a56)
n = 0
for _ in range(12000):
    key = random.choice([random.randrange(0x10000), 0xFFFE, 0x1234])
    gp150 = random.choice([key, random.randrange(0x10000), 0xFFFE])
    gp154 = random.choice([key, random.randrange(0x10000), 0xFFFE])
    s3 = random.randrange(256)
    reclen = random.choice([random.randrange(0, 20), random.randrange(0, 1040),
                            1039, 1040, random.randrange(1040, 1200)])
    src = [random.randrange(256) for _ in range(min(reclen, 1039) + 1)]
    r316 = [random.choice([0, 1, 2]) for _ in range(2)]
    gp148 = [random.randrange(256) for _ in range(8)]

    ev, mem = run_8a56(key, s3, reclen, src, gp150, gp154, r316, gp148)
    exp_ev, exp_buf = model(key, s3, reclen, src, gp150, gp154, r316, gp148)
    assert ev == exp_ev, ("events", key, gp150, gp154, reclen, ev, exp_ev)
    if exp_buf is not None:
        c2, rec, hdr = exp_buf
        for a, b in rec.items():
            assert rb(mem, a) == b, ("rec", hex(a), rb(mem, a), b, "reclen", reclen)
        for a, b in hdr.items():
            assert rb(mem, a) == b, ("hdr", hex(a), rb(mem, a), b)
    n += 1

res = {"cases": n,
       "0x8A56": "adv/scanrsp record writer: reclen>1039 -> ret; pick channel via gp[150]/gp[154] "
                 "key match + provider+316==1 (c2=0 adv / c2=1 scanrsp); write record at "
                 "BASE+c2*1062+6 {0x7F55, s3, reclen(hi,lo), src[0..], checksum}; header at "
                 "+2=reclen+6,+4=0; tail provider+80(gp[148+c2*4], 1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
