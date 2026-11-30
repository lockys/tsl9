import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
TABLE = 0x2000c794
FILL, COPY = 0xe048, 0xe04c
GETADDR, PREP, BLOB = 0x9e84, 0x92ba, 0xd1a8
SEND = 0x8a56
BLOBP = 0x20020000      # where status_blob() points
RECP = 0x20030000       # active record base

# per-entry value-callback addresses, in execution (packing) order
ORDER = [0xfa2a, 0xb1b0, 0xfa36, 0xa968, 0xd314, 0xd3e8, 0x181c4, 0x181c4,
         0xb5b4, 0xc35a, 0xcd44, 0x8440, 0xf6b0, 0xf714, 0xf6e2, 0xf746,
         0x8202, 0xf992, 0x821e, 0x171ba, 0x829e, 0x821e, 0x821e, 0x821e]
VALCB = set(ORDER)
PADDR = {PROV + 72: FILL, PROV + 76: COPY}
BOUND = set(PADDR.values()) | {GETADDR, PREP, BLOB, SEND} | VALCB | {DONE}


def model_entry(vals, rec, gp356, gp357):
    """vals: list of 23 callback returns in ORDER; returns packed bytes dict offset->value."""
    g = iter(vals)
    nx = lambda: next(g)
    B = {}
    b3 = 1
    b3 = ((nx() << 1) | b3) & 0xff            # fa2a
    b3 = ((nx() << 2) | b3) & 0xff            # b1b0
    b3 = ((gp357 << 4) | (nx() << 3) | b3) & 0xff   # fa36
    B[3] = b3
    b18 = nx() & 0xff                         # a968
    b18 = ((nx() << 1) | b18) & 0xff          # d314
    b18 = ((nx() << 2) | b18) & 0xff          # d3e8
    b18 = (((nx() << 3) & 0x08) | b18) & 0xff # 181c4
    b18 = (((nx() << 3) & 0x10) | b18) & 0xff # 181c4
    b18 = ((nx() << 5) | b18) & 0xff          # b5b4
    b18 = ((nx() << 6) | b18) & 0xff          # c35a
    b18 = ((nx() << 7) | b18) & 0xff          # cd44
    B[18] = b18
    b19 = nx() & 0xff                         # 8440
    b19 = ((nx() << 1) | b19) & 0xff          # f6b0
    b19 = ((nx() << 2) | b19) & 0xff          # f714
    b19 = ((nx() << 3) | b19) & 0xff          # f6e2
    b19 = ((nx() << 4) | b19) & 0xff          # f746
    b19 = ((nx() << 5) | b19) & 0xff          # 8202
    b19 = ((nx() << 6) | b19) & 0xff          # f992
    r = nx()                                  # 821e(0)
    top = 0 if (r & 0xffffffff) != 0 else (((rec[4] >> 3) ^ 1) & 1)
    b19 = ((top << 7) | b19) & 0xff
    B[19] = b19
    h = nx() & 0xffff                         # 171ba
    B[20] = h & 0xff; B[21] = (h >> 8) & 0xff
    v = nx()                                  # 829e
    B[22] = ((gp356 << 7) | (v & 31)) & 0xff
    b23 = nx() & 0xff                         # 821e(0)
    b23 = ((nx() << 1) | b23) & 0xff          # 821e(1)
    b23 = ((nx() << 2) | b23) & 0xff          # 821e(2)
    B[23] = b23
    for i in range(16):
        B[24 + i] = rec[i]
        B[59 + i] = rec[96 + i]
    return B


def build_buffer(alo, blob19, entryB):
    buf = [0] * 76
    buf[1] = alo & 0xff
    buf[2] = (alo >> 8) & 0xff
    for i in range(19):
        buf[40 + i] = blob19[i]
    for off, val in entryB.items():
        buf[off] = val
    return buf


def run_case(table_bytes, rec, blob19, gp356, gp357, alo, ahi, vals_per_entry):
    mem = dict(PADDR)
    for i, b in enumerate(table_bytes):
        mem[TABLE + i] = b
    mem[GP + 356] = gp356
    mem[GP + 357] = gp357
    mem[GP + 84] = RECP   # rv.py rd() sums mem[a+i]<<8i; a full word at the base reads back as the pointer
    for i, b in enumerate(rec):
        mem[RECP + i] = b
    for i, b in enumerate(blob19):
        mem[BLOBP + i] = b

    vstream = []
    for ve in vals_per_entry:
        vstream.extend(ve)
    it = iter(vstream)
    sends = []

    pc, regs = 0x13346, {"sp": SP, "gp": GP, "ra": DONE}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=BOUND, limit=20000)
        if pc == DONE:
            break
        if pc == FILL:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = r["a1"] & 0xff
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc == COPY:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc == GETADDR:
            regs = dict(r, a0=alo, a1=ahi); pc = r["ra"]
        elif pc == PREP:
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc == BLOB:
            regs = dict(r, a0=BLOBP); pc = r["ra"]
        elif pc in VALCB:
            regs = dict(r, a0=next(it)); pc = r["ra"]
        elif pc == SEND:
            buf = [mem.get(r["a2"] + j, 0) for j in range(r["a3"])]
            sends.append((r["a0"], r["a1"], r["a3"], tuple(buf)))
            regs = dict(r, a0=0); pc = r["ra"]
    return sends


def expected_sends(table_bytes, rec, blob19, gp356, gp357, alo, vals_per_entry):
    out = []
    for s in range(2):
        base = s * 4
        eid = table_bytes[base + 2] | (table_bytes[base + 3] << 8)
        active = table_bytes[base + 4]
        busy = table_bytes[base + 5]
        if eid == 0xFFFE or busy != 0:
            continue
        if active == 0:
            eB = {3: 1, 18: 0, 19: 0}   # present bit stays set; bitmaps/record cleared
            for i in range(16):
                eB[24 + i] = 0; eB[59 + i] = 0
        else:
            eB = model_entry(vals_per_entry[s], rec, gp356, gp357)
        buf = build_buffer(alo, blob19, eB)
        out.append((eid, 160, 76, tuple(buf)))
    return out


def main():
 random.seed(13346)
 n = 0
 for _ in range(20000):
    tb = [random.randrange(256) for _ in range(12)]
    for base in (0, 4):
        while (tb[base + 2] | (tb[base + 3] << 8)) == 0xFFFE:
            tb[base + 2] = random.randrange(256)
        tb[base + 4] = random.randrange(1, 256)
        tb[base + 5] = 0
    rec = [random.randrange(256) for _ in range(112)]
    blob = [random.randrange(256) for _ in range(19)]
    gp356 = random.randrange(256); gp357 = random.randrange(256)
    alo = random.randrange(1 << 32); ahi = random.randrange(1 << 32)
    vpe = [[random.randrange(65536) for _ in range(24)] for _ in range(2)]
    got = run_case(tb, rec, blob, gp356, gp357, alo, ahi, vpe)
    exp = expected_sends(tb, rec, blob, gp356, gp357, alo, vpe)
    assert got == exp, ("MISMATCH", n, [i for i in range(76) if got[0][3][i] != exp[0][3][i]])
    n += 1

 # branch coverage: one present-inactive slot and one busy (skipped) slot
 tb = [0] * 12
 tb[2], tb[3] = 0x10, 0x00; tb[4] = 0; tb[5] = 0
 tb[6], tb[7] = 0x20, 0x00; tb[8] = 1; tb[9] = 7
 rec = [random.randrange(256) for _ in range(112)]
 blob = [random.randrange(256) for _ in range(19)]
 vpe = [[random.randrange(65536) for _ in range(24)] for _ in range(2)]
 got = run_case(tb, rec, blob, 3, 5, 0x11223344, 0, vpe)
 exp = expected_sends(tb, rec, blob, 3, 5, 0x11223344, vpe)
 assert got == exp, ("BRANCH", got, exp)
 assert len(got) == 1 and got[0][0] == 0x10

 res = {"cases": n, "channel": 160, "len": 76, "branches": ["active", "inactive", "busy-skip"]}
 (here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
 print(res)


if __name__ == "__main__":
    main()
