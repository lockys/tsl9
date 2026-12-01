import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
PROV72 = 0x40000 + 72; STUB = 0xBEE0
COMMIT = 0x12abe; NOTIFY = 0x13f66; EPI = 0x14098
REC = 0x2000DB00
# stack banks (relative to the function's own sp; it does addi sp,sp,-? at entry? No: entered
# mid-function, sp already the dispatcher frame). The builder uses sp+48/24/36 within the
# 0x14056 frame (sp-192). We read them relative to the sp at 0x14848.
CALLS = {STUB, COMMIT, NOTIFY}   # STUB = provider+72 memset target
TERMS = {EPI, DONE}


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(ids):
    # rec: [FF FF] prefix then the id list as LE16
    length = 2 + 2 * len(ids)
    mem = {REC & M: 0xff, (REC + 1) & M: 0xff}
    for k, idv in enumerate(ids):
        wr(mem, REC + 2 + 2 * k, idv, 2)
    wr(mem, PROV72, STUB)
    # the 0x14056 dispatcher frame: entry did addi sp,sp,-192; so current sp = SP-192.
    cur = (SP - 192) & M
    # pre-zero the three stack banks so unwritten slots read 0 (provider+72 memset is stubbed)
    for off in range(0, 200):
        mem[(cur + off) & M] = 0
    regs = {"sp": cur, "gp": GP, "ra": DONE, "a0": 0, "s0": REC, "s1": 0x1234, "s2": length}
    stops = CALLS | TERMS
    pc, r, _ = run(0x14848, regs, mem, stops=stops, limit=8000)
    commits = []; notified = None
    while pc in CALLS:
        if pc == COMMIT:
            commits.append((r["a0"] & M, r["a1"] & M, r["a2"] & M))
        elif pc == NOTIFY:
            notified = (r["a0"] & M, r["a1"] & M, r["a2"] & M)
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=8000)
    return pc, commits, notified, mem, cur


def rd16(mem, a):
    return mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)


random.seed(0x14848)
n = 0
for _ in range(6000):
    k = random.randrange(0, 6)
    ids = []
    for _ in range(k):
        ids.append(random.choice([random.randrange(0, 0x800),           # bank0 (<=0x7ff)
                                   0x1000 | random.randrange(0x1000),    # bank1 (&0x1000)
                                   0x2000 | random.randrange(0x1000),    # bank2 (&0x2000, no 0x1000)
                                   0x4000 | random.randrange(0x800)]))   # skipped (no 0x1000/0x2000, >0x7ff)
    pc, commits, notified, mem, cur = drive(ids)
    # expected binning
    b0 = [i for i in ids if i <= 0x7ff]
    b1 = [i for i in ids if i > 0x7ff and (i & 0x1000)]
    b2 = [i for i in ids if i > 0x7ff and not (i & 0x1000) and (i & 0x2000)]
    assert pc == EPI, hex(pc)
    assert [c[0] for c in commits] == [0, 1, 2], commits
    assert commits[0][1] == (cur + 48) & M and commits[0][2] == 112
    assert commits[1][1] == (cur + 24) & M and commits[1][2] == 12
    assert commits[2][1] == (cur + 36) & M and commits[2][2] == 12
    assert notified == (0x1234, 188, 1), notified
    # check bank contents (halfwords at base + 2*idx)
    for idx, v in enumerate(b0):
        assert rd16(mem, cur + 48 + 2 * idx) == v, ('b0', ids, idx, v)
    for idx, v in enumerate(b1):
        assert rd16(mem, cur + 24 + 2 * idx) == v, ('b1', ids, idx, v)
    for idx, v in enumerate(b2):
        assert rd16(mem, cur + 36 + 2 * idx) == v, ('b2', ids, idx, v)
    n += 1

res = {"cases": n,
       "scope": "C0 FILTER multi-ID bank builder 0x14848",
       "mapping": "count=(len-2)/2; bin ids rec[2],rec[4],..: id<=0x7FF->bank0(sp+48), "
                  "&0x1000->bank1(sp+24), &0x2000->bank2(sp+36), else skip; "
                  "commit_12abe(0/1/2, bank, 112/12/12); notify_13f66(s1,188,1)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
