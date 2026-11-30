import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000c794
READY = 0x81aa; SCHED = 0x9124; FOLLOWUP = 0x13f88
H = {0x149c2: "149c2", 0x14288: "14288", 0x14a40: "14a40", 0x14382: "14382", 0x143ca: "143ca"}
STOPS = {READY, SCHED, DONE} | set(H)
IDVAL = 0x1234
OPS = [161, 163, 164, 165, 166, 167, 176]
REAL = {161: "149c2", 163: "14288", 164: "14a40", 165: "14382", 166: "14382", 167: "14382", 176: "143ca"}


def drive(opcode, ready_ret):
    mem = {}
    mem[TABLE + 2] = IDVAL & 0xff; mem[TABLE + 3] = (IDVAL >> 8) & 0xff
    mem[TABLE + 4] = 1
    pc, regs = 0x14056, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": IDVAL, "a1": opcode, "a2": 0x20050000, "a3": 7}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            return ("done",)
        if pc == READY:
            regs = dict(r, a0=ready_ret); pc = r["ra"]
        elif pc == SCHED:
            return ("sched", r["a0"], r["a1"], r["a2"], r["a3"])
        elif pc in H:
            return ("handler", H[pc])


random.seed(1423)
n = 0
for _ in range(3000):
    for opcode in OPS:
        ready = 0 if random.random() < 0.5 else random.randrange(1, 1 << 32)
        got = drive(opcode, ready)
        if ready == 0:
            exp = ("sched", FOLLOWUP, 0, 300, 0)
        else:
            exp = ("handler", REAL[opcode])
        assert got == exp, (opcode, ready, got, exp)
        n += 1
res = {"cases": n, "retry": "0x13F88 delay 300", "real_handlers": REAL}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
