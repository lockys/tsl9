import json, pathlib, sys, random
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
DISP = 0x167a6; ADD = 0x9124; CANCEL = 0x90b0
FLAG = 0x2000C200; STATE = 0x2000C210; CB = 0xBEE0  # even stub addr for timer_cb
BEE7 = 0x2000BEE7; BEE8 = 0x2000BEE8; BEE9 = 0x2000BEE9


def drive(flag_v, state_v, new_state, event_code):
    mem = {FLAG & M: flag_v, STATE & M: state_v}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": FLAG, "a1": STATE,
            "a2": new_state, "a3": event_code, "a4": CB}
    stops = {DONE, DISP, ADD, CANCEL}
    pc, r, _ = run(0xab08, regs, mem, stops=stops, limit=4000)
    hits = []
    while pc in (DISP, ADD, CANCEL):
        hits.append((pc, r["a0"] & M, r.get("a1", 0) & M, r.get("a2", 0) & M, r.get("a3", 0) & M))
        r["a0"] = 0
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=4000)
    assert pc == DONE, pc
    return hits, mem.get(FLAG & M), mem.get(STATE & M)


random.seed(0xab08)
n = 0

# case 1: no change (*state == new_state) -> no hits, no writes
for _ in range(3000):
    v = random.randrange(256)
    hits, f, s = drive(random.randrange(256), v, v, random.randrange(256))
    assert hits == [] and s == v
    n += 1

# case 2: new_state != 0, flag == 0 -> notify once + cancel; flag->1, state->new
for _ in range(3000):
    ns = random.randrange(1, 256); cur = (ns + 1 + random.randrange(255)) & 0xff
    ec = random.randrange(256)
    hits, f, s = drive(0, cur, ns, ec)
    assert [h[0] for h in hits] == [DISP, CANCEL], hits
    assert hits[0][1] == ec                       # dispatch(event_code)
    assert hits[1][1] == CB                        # cancel(timer_cb)
    assert f == 1 and s == ns
    n += 1

# case 3: new_state != 0, flag != 0 -> cancel only (no notify); flag unchanged, state->new
for _ in range(3000):
    ns = random.randrange(1, 256); cur = (ns + 1 + random.randrange(255)) & 0xff
    fv = random.randrange(1, 256)
    hits, f, s = drive(fv, cur, ns, random.randrange(256))
    assert [h[0] for h in hits] == [CANCEL], hits
    assert hits[0][1] == CB
    assert f == fv and s == ns
    n += 1

# case 4: new_state == 0 (and current != 0) -> arm 1000-tick timer; state->0
for _ in range(3000):
    cur = random.randrange(1, 256)
    hits, f, s = drive(random.randrange(256), cur, 0, random.randrange(256))
    assert [h[0] for h in hits] == [ADD], hits
    a, a0, a1, a2, a3 = hits[0]
    assert a0 == CB and a1 == 0 and a2 == 1000 and a3 == 0, hits[0]
    assert s == 0
    n += 1

# --- getters 0xAB5E / 0xAB68 / 0xAB72 ---
for addr, loc in ((0xab5e, BEE9), (0xab68, BEE8), (0xab72, BEE7)):
    for _ in range(2000):
        v = random.randrange(256)
        pc, r, _ = run(addr, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}, {loc & M: v}, stops={DONE}, limit=200)
        assert pc == DONE and (r["a0"] & M) == v
        n += 1

res = {"cases": n,
       "0xAB08": "set-substate(flag,state,new,event,cb): notify-once on turn-on + cancel; "
                 "arm 1000-tick on turn-off; store new state",
       "0xAB5E": "(uint8)[0x2000BEE9]", "0xAB68": "(uint8)[0x2000BEE8]",
       "0xAB72": "(uint8)[0x2000BEE7]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
