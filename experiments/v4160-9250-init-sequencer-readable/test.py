import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000

SEQ = [0x18834, 0x9a42, 0x1973c, 0x9f4c, 0x131c2, 0x8e88, 0x9b4e, 0x9958,
       0x9f12, 0x12d92, 0x14c8a, 0x154a6, 0x17040, 0x173a2, 0x17bf6]

mem = {}
regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
stops = set(SEQ) | {DONE}
pc = 0x9250
events = []
guard = 0
while True:
    pc, regs, _ = run(pc, regs, mem, stops=stops, limit=2000)
    guard += 1
    assert guard < 40
    if pc == DONE:
        break
    events.append(pc)
    if pc == 0x17bf6:          # tail call -> terminal (no return)
        break
    regs["a0"] = 0
    pc = regs["ra"]

assert events == SEQ, [hex(x) for x in events]

res = {"calls": len(events),
       "0x9250": "master init sequencer: " + " -> ".join(hex(x) for x in SEQ) + " (last is tail call)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
