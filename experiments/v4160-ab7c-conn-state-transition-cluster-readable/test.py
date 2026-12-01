import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
QUERY = 0x8202; DISP = 0x167a6; FOLLOW = 0x13c4e
BEE0 = 0x2000BEE0; BEE8 = 0x2000BEE8; C268 = 0x2000C268
LINK = 0x2000C300


def drive(entry, regs0, mem, query_ret):
    """Run with boundary injection: 0x8202 returns query_ret; 0x167A6 records code; 0x13C4E
    and DONE are terminal. Returns (end_pc, disp_codes)."""
    regs = dict(regs0); regs.update({"sp": SP, "gp": GP, "ra": DONE})
    stops = {DONE, QUERY, DISP, FOLLOW}
    pc, r, _ = run(entry, regs, mem, stops=stops, limit=6000)
    codes = []
    while pc in (QUERY, DISP):
        if pc == QUERY:
            r["a0"] = query_ret
        else:
            codes.append(r["a0"] & M)
            r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=6000)
    return pc, r.get("a0", 0) & M, codes


def wh(mem, a, v):
    mem[a & M] = v & 0xff; mem[(a + 1) & M] = (v >> 8) & 0xff


random.seed(0xab7c)
n = 0

# ---------------- 0xAB7C ----------------
for _ in range(20000):
    cur = random.randrange(256); new = random.randrange(256); q = random.randrange(2)
    mem = {BEE8 & M: cur}
    pc, ret, codes = drive(0xab7c, {"a0": new}, mem, q)
    assert pc == DONE
    if cur == new:
        assert ret == 0 and codes == [] and mem.get(BEE8 & M) == cur
    else:
        exp_codes = []
        if q:
            exp_codes = [150 if new < cur else 151]
        assert codes == exp_codes, (cur, new, q, codes)
        assert ret == 1 and mem.get(BEE8 & M) == new
    n += 1

# ---------------- 0xABC4 ----------------
for _ in range(20000):
    gate = random.randrange(2)           # 0 -> proceed
    raw = random.randrange(256)
    cur = random.randrange(256); q = random.randrange(2)
    mem = {BEE0 & M: gate, BEE8 & M: cur, (LINK + 4) & M: raw}
    pc, ret, codes = drive(0xabc4, {"a0": LINK}, mem, q)
    ns = ((raw & 31) - 1) & 0xff
    if gate != 0:
        assert pc == DONE and codes == [] and mem.get(BEE8 & M) == cur
    elif cur == ns:
        # ab7c returns 0 -> no follow-up, no dispatch
        assert pc == DONE and codes == []
    else:
        exp_codes = [150 if ns < cur else 151] if q else []
        assert codes == exp_codes, (gate, raw, cur, ns, q, codes)
        assert mem.get(BEE8 & M) == ns
        assert pc == FOLLOW          # ab7c returned 1 -> tail follow-up
    n += 1

# ---------------- 0xABF2 ----------------
for _ in range(3000):
    v = random.randrange(256)
    pc, r, _ = run(0xabf2, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {BEE0 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1

# ---------------- 0xABFC ----------------
for _ in range(5000):
    hw = random.randrange(1 << 16)
    mem = {}; wh(mem, C268, hw)
    pc, r, _ = run(0xabfc, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, mem, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == ((hw >> 8) & 1), (hex(hw), r["a0"])
    n += 1

res = {"cases": n,
       "0xAB7C": "cur=[BEE8]; if cur==new ret 0; if query_8202(): dispatch(new<cur?150:151); "
                 "[BEE8]=new; ret 1",
       "0xABC4": "if [BEE0] ret; ns=((link[4]&31)-1)&0xff; if ab7c(ns) tail 0x13C4E",
       "0xABF2": "(uint8)[0x2000BEE0]",
       "0xABFC": "([0x2000C268]>>8)&1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
