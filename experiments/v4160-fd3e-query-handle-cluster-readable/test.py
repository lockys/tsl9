import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
Q82A8 = 0x82a8; FBA2 = 0xfba2
GP288 = GP + 288

random.seed(0xfd3e)
n = 0

# ---------------- 0xFD3E ----------------
for _ in range(20000):
    buf2 = random.randrange(256)   # value 0x82A8 is simulated to leave in rec[2]
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {DONE, Q82A8, FBA2}
    pc, r, _ = run(0xfd3e, regs, mem, stops=stops, limit=2000)
    # first boundary: the 0x82A8 query
    assert pc == Q82A8, pc
    assert (r["a0"] & M) == 1 and (r["a1"] & M) == 13, (r["a0"], r["a1"])
    rec = r["a2"] & M
    # simulate the record fill: set rec[2]
    mem[(rec + 2) & M] = buf2
    r["a0"] = 0
    pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=2000)
    if buf2 != 0:
        assert pc == FBA2 and (r["a0"] & M) == rec, (pc, r["a0"], rec)
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=2000)
        assert pc == DONE, pc
    else:
        assert pc == DONE, pc
    n += 1

# ---------------- 0xFD5E (setter) ----------------
for _ in range(5000):
    v = random.randrange(256)
    mem = {GP288 & M: random.randrange(256)}
    pc, r, _ = run(0xfd5e, {"sp": SP, "gp": GP, "ra": DONE, "a0": v}, mem, stops={DONE}, limit=200)
    assert pc == DONE and mem.get(GP288 & M) == v
    n += 1

# ---------------- 0xFD64 (getter) ----------------
for _ in range(5000):
    v = random.randrange(256)
    pc, r, _ = run(0xfd64, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {GP288 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1

res = {"cases": n,
       "0xFD3E": "query_82a8(1,13,rec); if rec[2] handle_fba2(rec)",
       "0xFD5E": "[gp+288]=a0", "0xFD64": "return [gp+288]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
