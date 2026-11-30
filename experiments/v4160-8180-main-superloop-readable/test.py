import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
RESIDENT = 0x20000000
WDG = 0x40003000
S_MAIN = 0xC0AA0
A17002 = 0x17002
A12C58 = 0x12c58


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def run_super(iterations):
    mem = {}
    wr(mem, RESIDENT, S_MAIN)       # resident main-handler pointer
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {S_MAIN, A17002, A12C58}
    pc = 0x8180
    events = []
    wdg_seen = []
    target_hits = iterations * 3
    guard = 0
    while len([e for e in events]) < target_hits:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1
        assert guard < target_hits + 10
        events.append(pc)
        if pc == A12C58:                 # end of an iteration: watchdog just about to be/was written
            pass
        regs["a0"] = 0
        pc = regs["ra"]
    # run one more step so the watchdog store (which sits after the final 0x12c58 return,
    # before the next S_MAIN stop) actually executes.
    run(pc, regs, mem, stops={S_MAIN, A17002, A12C58}, limit=3000)
    return events, mem


# Each iteration must hit exactly [S_MAIN, 0x17002, 0x12c58] in order, and after 0x12c58 the
# watchdog is written. Verify by checking the repeating event pattern and the final WDG value.
n = 0
for iters in (1, 2, 3, 5, 8):
    events, mem = run_super(iters)
    expected = [S_MAIN, A17002, A12C58] * iters
    assert events == expected, (iters, events[:9], expected[:9])
    # the watchdog store executes between 0x12c58 return and the next S_MAIN; after >=1 full
    # iteration it must hold 0xAAAA
    assert rw(mem, WDG) == 0xAAAA, hex(rw(mem, WDG))
    n += 1

res = {"iteration_counts_checked": [1, 2, 3, 5, 8],
       "0x8180": "for(;;){ (*0x20000000)(); 0x17002(); 0x12C58(); [0x40003000]=0xAAAA; }"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
