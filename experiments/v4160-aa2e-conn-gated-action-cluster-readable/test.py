import json, pathlib, sys, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CONN = 0x2000C100
AA2E = 0xaa2e
S8202 = 0x8202; S8440 = 0x8440; S9124 = 0x9124; S90B0 = 0x90b0; DISP = 0x17344


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def drive(entry, conn_present, conn_byte, inj):
    """Run `entry`, seeding the connection and injecting returns for helper calls in `inj`.
    Returns (end_pc, hits) where hits is a list of (addr, a0, a1, a2, a3) at each boundary."""
    mem = {}
    if conn_present:
        wr(mem, GP + 84, CONN)
        mem[(CONN + 4) & M] = conn_byte
    else:
        wr(mem, GP + 84, 0)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = set(inj.keys()) | {DONE, DISP}
    pc, r, _ = run(entry, regs, mem, stops=stops, limit=4000)
    hits = []
    while pc in inj:
        hits.append((pc, r["a0"] & M, r.get("a1", 0) & M, r.get("a2", 0) & M, r.get("a3", 0) & M))
        r["a0"] = inj[pc]
        pc, r, _ = run(r["ra"] & ~1, r, mem, stops=stops, limit=4000)
    end = (pc, r.get("a0", 0) & M, r.get("a1", 0) & M)
    return end, hits


n = 0

# ---------------- 0xAA2E ----------------
# gate closed: no connection -> no boundary, returns to DONE, no dispatch
end, hits = drive(AA2E, False, 0, {S8202: 0, S8440: 0})
assert end[0] == DONE and hits == []; n += 1
# gate closed: bit 0x10 clear
end, hits = drive(AA2E, True, 0x00, {S8202: 1, S8440: 0})
assert end[0] == DONE and hits == []; n += 1
# gate open, query==0 -> stop after 0x8202, no dispatch
end, hits = drive(AA2E, True, 0x10, {S8202: 0, S8440: 0})
assert [h[0] for h in hits] == [S8202] and end[0] == DONE; n += 1
# gate open, query!=0, guard!=0 -> stop after 0x8440, no dispatch
end, hits = drive(AA2E, True, 0x10, {S8202: 1, S8440: 7})
assert [h[0] for h in hits] == [S8202, S8440] and end[0] == DONE; n += 1
# gate open, query!=0, guard==0 -> dispatch(1,0)
end, hits = drive(AA2E, True, 0x11, {S8202: 1, S8440: 0})
assert [h[0] for h in hits] == [S8202, S8440]
assert end[0] == DISP and end[1] == 1 and end[2] == 0; n += 1

# ---------------- 0xAA60 ----------------
# gate closed
end, hits = drive(0xaa60, True, 0x00, {S8440: 0, S9124: 0})
assert end[0] == DONE and hits == []; n += 1
# gate open, guard!=0 -> no schedule, no dispatch
end, hits = drive(0xaa60, True, 0x10, {S8440: 3, S9124: 0})
assert [h[0] for h in hits] == [S8440] and end[0] == DONE; n += 1
# gate open, guard==0 -> schedule(action_aa2e,1,1000,0) then dispatch(1,0)
end, hits = drive(0xaa60, True, 0x10, {S8440: 0, S9124: 0})
assert [h[0] for h in hits] == [S8440, S9124]
addr, a0, a1, a2, a3 = hits[1]
assert a0 == AA2E and a1 == 1 and a2 == 1000 and a3 == 0, hits[1]
assert end[0] == DISP and end[1] == 1 and end[2] == 0; n += 1

# ---------------- 0xAAA0 ----------------
# gate closed
end, hits = drive(0xaaa0, True, 0x00, {S8440: 0, S90B0: 0})
assert end[0] == DONE and hits == []; n += 1
# gate open, guard==0 -> no cancel, no dispatch
end, hits = drive(0xaaa0, True, 0x10, {S8440: 0, S90B0: 0})
assert [h[0] for h in hits] == [S8440] and end[0] == DONE; n += 1
# gate open, guard!=0 -> cancel(action_aa2e) then dispatch(0,0)
end, hits = drive(0xaaa0, True, 0x10, {S8440: 5, S90B0: 0})
assert [h[0] for h in hits] == [S8440, S90B0]
assert hits[1][1] == AA2E, hits[1]
assert end[0] == DISP and end[1] == 0 and end[2] == 0; n += 1

res = {"cases": n,
       "gate": "conn=*(gp+84); proceed if conn && (conn[4]&0x10)",
       "0xAA2E": "if query_8202() && !guard_8440(): dispatch_17344(1,0)",
       "0xAA60": "if !guard_8440(): sched_add_9124(&0xAA2E,1,1000,0); dispatch_17344(1,0)",
       "0xAAA0": "if guard_8440(): sched_cancel_90b0(&0xAA2E); dispatch_17344(0,0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
