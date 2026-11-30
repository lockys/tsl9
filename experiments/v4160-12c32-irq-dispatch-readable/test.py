import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C18D78 = 0x18d78; C12BC8 = 0x12bc8
BUF = SP - 32 + 12   # &sp[12]
STOPS = {C18D78, C12BC8, DONE}


def drive(frame):
    mem = {}
    ev = []
    pc, regs = 0x12c32, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ev
        if pc == C18D78:
            dst = r["a2"]
            ev.append(("18d78", r["a1"], dst))
            for i, b in enumerate(frame):
                mem[(dst + i) & M] = b & 0xff
            regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C12BC8:
            ev.append(("12bc8", r["a0"], r["a1"], r["a2"], r["a3"])); return ev


random.seed(0x12c32 & 0xffff)
n = 0
for _ in range(20000):
    frame = [random.randrange(256) for _ in range(24)]
    ev = drive(frame)
    cmd = frame[0] | (frame[1] << 8)
    exp = [("18d78", 0, BUF), ("12bc8", cmd, BUF + 11, frame[10], 0)]
    assert ev == exp, (frame[:12], ev, exp)
    n += 1

res = {"cases": n,
       "irq": "0x18D78(0, &buf); 0x12BC8(buf.hw[0], &buf[11], buf[10], 0); mret"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
