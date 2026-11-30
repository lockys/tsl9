import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TABLE = 0x2000c794
DEE2LHU = 0x2000c24c
FILL, COPY = 0xe048, 0xe04c
SEND = 0x8a56
D190P = 0x20022000   # 4-byte source for d190 copy
D754P = 0x20023000   # 5-byte source for d754 copy

# packed value callbacks, in execution order (10130 called twice)
VAL_ORDER = [0x10402, 0xd052, 0xa9bc, 0xb082, 0xe058, 0xa976, 0xd4e0, 0x100f6,
             0xf65c, 0xdee2, 0xf992, 0xc462, 0xe038, 0x1008a, 0xd048,
             0x10130, 0x10130, 0x100c8, 0xd322, 0x10408, 0x81f8,
             0xb3ee, 0xb3f8, 0xb3da, 0xb3e4, 0xd472, 0xd468, 0xd4ea, 0xab68, 0xab72]
VALSET = set(VAL_ORDER)
D190, D754 = 0xd190, 0xd754
PADDR = {PROV + 72: FILL, PROV + 76: COPY}
BOUND = set(PADDR.values()) | VALSET | {D190, D754, SEND, DONE}

MASK = 0xffffffff


def model(stream, dee2_lhu, d190_bytes, d754_bytes):
    """stream: iterator of packed callback returns in VAL_ORDER. Returns 33-byte list."""
    B = bytearray(33)
    g = iter(stream)
    nx = lambda: next(g)

    def rw(o):
        return int.from_bytes(bytes(B[o:o + 4]), "little")

    def ww(o, v):
        B[o:o + 4] = (v & MASK).to_bytes(4, "little")

    def rh(o):
        return B[o] | (B[o + 1] << 8)

    def wh(o, v):
        B[o] = v & 0xff; B[o + 1] = (v >> 8) & 0xff

    # --- word @0 ---
    ww(0, (rw(0) & 0xFFFFFE00) | (nx() & 0x1FF))                 # 10402
    ww(0, (rw(0) & 0xFFFFF1FF) | ((nx() & 7) << 9))              # d052
    ww(0, (rw(0) & 0xFFFFCFFF) | ((nx() & 3) << 12))            # a9bc
    ww(0, (rw(0) & 0xFFFF3FFF) | ((nx() & 3) << 14))            # b082
    ww(0, (rw(0) & 0xFFF0FFFF) | ((nx() & 15) << 16))           # e058
    B[2] = ((nx() << 4) | B[2]) & 0xff                          # a976
    ww(0, (rw(0) & 0x80FFFFFF) | ((nx() & 127) << 24))          # d4e0
    v = nx()                                                    # 100f6
    ww(0, ((rw(0) << 1 & MASK) >> 1) | ((v & 1) << 31))
    # --- word @4 ---
    ww(4, (rw(4) & 0xFFFFFFFE) | (1 if nx() == 0 else 0))       # f65c seqz
    d = nx() & 1                                                # dee2
    bit2 = ((dee2_lhu >> 14) ^ 1) & 1
    ww(4, (rw(4) & 0xFFFFFFF9) | (d << 1) | (bit2 << 2))
    ww(4, (rw(4) & 0xFFFFFFF7) | ((nx() & 1) << 3))             # f992
    ww(4, (rw(4) & 0xFFFFFFEF) | ((nx() & 1) << 4))             # c462
    ww(4, (rw(4) & 0xFFFFFFDF) | ((nx() & 1) << 5))             # e038
    ww(4, (rw(4) & 0x3F) | ((nx() << 6) & MASK))               # 1008a
    # --- copy @8 (d190, 4 bytes) ---
    B[8:12] = bytes(d190_bytes[:4])
    # --- byte @12 (d048) + word @12 ---
    B[12] = nx() & 0xff                                         # d048
    ww(12, (rw(12) & 0xFFF800FF) | ((nx() & 0x7FF) << 8))       # 10130(1)
    ww(12, (rw(12) & 0xC007FFFF) | ((nx() & 0x7FF) << 19))      # 10130(0)
    c = nx() & 0xffff                                          # 100c8
    ww(12, ((rw(12) << 2 & MASK) >> 2) | ((c & 3) << 30))
    # --- halfword @16 ---
    wh(16, (rh(16) & 0xF000) | ((c >> 2) & 0xFFF))             # 100c8 high part
    wh(16, (rh(16) & 0xCFFF) | ((nx() & 3) << 12))             # d322
    wh(16, (rh(16) & 0xBFFF) | ((nx() & 1) << 14))             # 10408
    wh(16, (rh(16) & 0x7FFF) | ((nx() & 1) << 15))             # 81f8
    # --- copy @18 (d754, 5 bytes) ---
    B[18:23] = bytes(d754_bytes[:5])
    # --- bytes @23.. ---
    v = nx()                                                   # b3ee
    B[23] = v & 0xff
    B[24] = (B[24] & 0xFC) | ((v >> 8) & 3)
    v = nx()                                                   # b3f8
    B[24] = (B[24] & 3) | ((v & 63) << 2)
    B[25] = (B[25] & 0xE0) | ((v >> 6) & 31)
    v = nx()                                                   # b3da
    B[25] = (B[25] & 31) | ((v & 7) << 5)
    B[26] = (v >> 3) & 0xff
    B[27] = nx() & 0xff                                        # b3e4
    v = nx()                                                   # d472
    B[30] = (B[30] & 63) | ((v & 3) << 6)
    B[31] = (B[31] & 0x80) | ((v >> 2) & 127)
    v = nx()                                                   # d468
    B[28] = v & 0xff
    B[29] = (B[29] & 0xF0) | ((v >> 8) & 15)
    v = nx()                                                   # d4ea
    B[29] = (B[29] & 15) | ((v & 15) << 4)
    B[30] = (B[30] & 0xC0) | ((v >> 4) & 63)
    v = nx()                                                   # ab68
    B[31] = (B[31] & 127) | ((v & 1) << 7)
    B[32] = (B[32] & 0xF0) | ((v >> 1) & 15)
    v = nx()                                                   # ab72
    B[32] = (B[32] & 15) | ((v << 4) & 0xF0)
    return list(B)


def drive(table_bytes, guard, dee2_lhu, d190_bytes, d754_bytes, stream):
    mem = dict(PADDR)
    mem[TABLE] = guard                       # byte 0 = pending flag (word read via lbu)
    for i, b in enumerate(table_bytes):
        mem[TABLE + i] = (guard if i == 0 else b)
    mem[DEE2LHU] = dee2_lhu
    for i, b in enumerate(d190_bytes):
        mem[D190P + i] = b
    for i, b in enumerate(d754_bytes):
        mem[D754P + i] = b
    it = iter(stream)
    sends = []
    pc, regs = 0x137c0, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=BOUND, limit=20000)
        if pc == DONE:
            return sends
        if pc == FILL:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = r["a1"] & 0xff
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc == COPY:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc == D190:
            regs = dict(r, a0=D190P); pc = r["ra"]
        elif pc == D754:
            regs = dict(r, a0=D754P); pc = r["ra"]
        elif pc in VALSET:
            regs = dict(r, a0=next(it)); pc = r["ra"]
        elif pc == SEND:
            buf = [mem.get(r["a2"] + j, 0) for j in range(r["a3"])]
            sends.append((r["a0"], r["a1"], r["a3"], tuple(buf)))
            regs = dict(r, a0=0); pc = r["ra"]


def expected(table_bytes, guard, dee2_lhu, d190_bytes, d754_bytes, stream):
    if guard != 0:
        return []
    B = tuple(model(stream, dee2_lhu, d190_bytes, d754_bytes))
    out = []
    for s in range(2):
        base = s * 4
        eid = table_bytes[base + 2] | (table_bytes[base + 3] << 8)
        if eid != 0xFFFE and table_bytes[base + 5] == 1 and table_bytes[base + 4] != 0:
            out.append((eid, 176, 33, B))
    return out


random.seed(137)
n = 0
for _ in range(20000):
    guard = 0 if random.random() < 0.85 else random.randrange(1, 256)
    tb = [random.randrange(256) for _ in range(12)]
    for base in (0, 4):
        while (tb[base + 2] | (tb[base + 3] << 8)) == 0xFFFE:
            tb[base + 2] = random.randrange(256)
        if random.random() < 0.6:
            tb[base + 5] = 1; tb[base + 4] = random.randrange(1, 256)   # sendable
        else:
            tb[base + 5] = random.choice([0, 2, 5]); tb[base + 4] = random.randrange(256)
    dee2_lhu = random.randrange(1 << 16)
    d190 = [random.randrange(256) for _ in range(4)]
    d754 = [random.randrange(256) for _ in range(5)]
    stream = [random.randrange(1 << 16) for _ in range(len(VAL_ORDER))]
    got = drive(tb, guard, dee2_lhu, d190, d754, stream)
    exp = expected(tb, guard, dee2_lhu, d190, d754, stream)
    if got != exp:
        diff = [i for i in range(33) if got and exp and got[0][3][i] != exp[0][3][i]]
        raise AssertionError(("MISMATCH", n, "bytes", diff,
                              "got", got[0] if got else None, "exp", exp[0] if exp else None))
    n += 1
res = {"cases": n, "channel": 176, "len": 33, "value_queries": len(VAL_ORDER)}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
