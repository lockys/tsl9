import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
D052 = 0xd052; F666 = 0xf666; P9792 = 0x9792; P9508 = 0x9508; DEFER = 0x13d48
S9454 = 0x9454
GP196 = GP + 196; GP197 = GP + 197
CALLS_B176 = {D052, F666, P9792, P9508}


def drive_b176(mode, probe):
    mem = {GP196 & M: random.randrange(256), GP197 & M: random.randrange(256)}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": mode}
    stops = CALLS_B176 | {DEFER, DONE}
    pc, r, _ = run(0xb176, regs, mem, stops=stops, limit=4000)
    ev = []
    while pc in CALLS_B176:
        if pc == D052:
            r["a0"] = probe
        else:
            ev.append((pc, r["a0"] & M))
            r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=4000)
    return pc, (r.get("a0", 0) & M), ev, mem.get(GP196 & M), mem.get(GP197 & M)


random.seed(0xb176)
n = 0

# ---------------- 0xB176 ----------------
for _ in range(30000):
    mode = random.choice([0, 1, 2, random.randrange(256)])
    probe = random.choice([1, 0, random.randrange(256)])
    pc, a0, ev, g196, g197 = drive_b176(mode, probe)
    assert pc == DEFER and a0 == 0, (pc, a0)
    addrs = [e[0] for e in ev]
    args = dict(ev)
    if probe == 1:
        assert g196 == (mode & 0xff) and g197 == (mode & 0xff)
        exp_addrs = ([F666] if mode == 0 else []) + [P9792]
        assert addrs == exp_addrs, (mode, probe, addrs, exp_addrs)
        assert args[P9792] == (mode & M), (mode, args[P9792])   # 9792(mode)
    else:
        assert addrs == [P9508], addrs
    n += 1

# ---------------- 0x9792 ----------------
for _ in range(8000):
    on = random.randrange(256)
    pc, r, _ = run(0x9792, {"sp": SP, "gp": GP, "ra": DONE, "a0": on}, {}, stops={DONE, S9454}, limit=300)
    assert pc == S9454 and (r["a0"] & M) == (250 if on != 0 else 2), (on, pc, r["a0"])
    n += 1

# ---------------- 0xB1B0 ----------------
for _ in range(4000):
    v = random.randrange(256)
    pc, r, _ = run(0xb1b0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {GP196 & M: v}, stops={DONE}, limit=200)
    assert pc == DONE and (r["a0"] & M) == v
    n += 1

res = {"cases": n,
       "0xB176": "if probe_d052()==1: [gp+196]=[gp+197]=mode; if mode==0 f666(); 9792(mode); "
                 "else 9508(); tail 0x13D48(0)",
       "0x9792": "tail 0x9454(on ? 250 : 2)",
       "0xB1B0": "return [gp+196]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
