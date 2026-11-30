import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
# six builders + configure(+360), all treated as boundaries
BUILD = {0x1316a: "A", 0x12e86: "B", 0x12f18: "C", 0x12f7a: "D", 0x13084: "E", 0x13108: "F"}
CONFIG = 0xc0f16  # arbitrary distinct boundary address stored at provider +360
PADDR = {PROV + 360: CONFIG}
STOPS = set(PADDR.values()) | set(BUILD) | {DONE}


def drive(pc, regs, mem):
    events = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000)
        if pc == DONE:
            return events
        if pc in BUILD:
            events.append(("build", BUILD[pc]))
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc == CONFIG:
            events.append(("configure", r["a0"], r["a1"], r["a2"]))
            return events  # tail call: configure returns to our caller (DONE)


mem = dict(PADDR)
mem[GP + 84] = 0x20010000
evs = drive(0x1330a, {"sp": SP, "gp": GP, "ra": DONE}, mem)
exp = [("build", s) for s in ("A", "B", "C", "D", "E", "F")] + [("configure", 0x410, 0, 0)]
assert evs == exp, (evs, exp)
res = {"sequence": [e[0] + (":" + str(e[1]) if e[0] == "build" else "") for e in evs],
       "configure_args": [0x410, 0, 0]}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
