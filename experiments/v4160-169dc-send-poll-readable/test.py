import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CMD5 = 0x1693e; TIMER = 0x81b0; READ = 0x16994
STOPS = {CMD5, TIMER, READ, DONE}
M32 = 0xffffffff


def drive(which, want, timers, reads):
    mem = {}
    for i in range(4):
        mem[SP + 28 + i] = (DONE >> (8 * i)) & 0xff
    it_t = iter(timers); it_r = iter(reads)
    ev = []
    pc, regs = 0x169dc, {"sp": SP, "gp": GP, "ra": DONE, "a0": which, "a1": want}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=2000)
        if pc == DONE:
            return r["a0"], ev
        if pc == CMD5:
            ev.append(("cmd5", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == TIMER:
            ev.append(("timer",)); regs = dict(r, a0=next(it_t)); pc = r["ra"]
        elif pc == READ:
            ev.append(("read", r["a0"], r["a1"])); regs = dict(r, a0=next(it_r)); pc = r["ra"]


def model(which, want, timers, reads):
    ev = [("cmd5", which, 15, 224, want)]
    it_t = iter(timers); it_r = iter(reads)
    t0 = next(it_t); ev.append(("timer",))
    while True:
        t = next(it_t); ev.append(("timer",))
        if (t - t0) & M32 > 5:
            return 1, ev
        r = next(it_r); ev.append(("read", which, 14))
        if (r & 224) == (want & M32):
            return 0, ev


random.seed(0x169dc & 0xffff)
n = 0
for _ in range(20000):
    which = random.randrange(1 << 32)
    want = random.choice([random.randrange(0, 256) & 224, random.randrange(1 << 32)])
    t0 = random.randrange(1 << 32)
    timers = [t0]
    reads = []
    # build a terminating stream
    for k in range(20):
        # sometimes advance timer past window to force timeout
        if random.random() < 0.3:
            timers.append((t0 + random.randint(6, 100)) & M32)
            break
        timers.append((t0 + random.randint(0, 5)) & M32)
        rd = want if random.random() < 0.4 else random.randrange(1 << 32)
        reads.append(rd)
        if (rd & 224) == (want & M32):
            break
    else:
        timers.append((t0 + 50) & M32)   # ensure timeout if no match
    ret, ev = drive(which, want, timers, reads)
    m_ret, m_ev = model(which, want, timers, reads)
    assert ret == m_ret and ev == m_ev, (which, want, ret, m_ret, ev[-3:], m_ev[-3:])
    n += 1
res = {"cases": n, "cmd": "io_cmd5(which,15,224,want)", "poll": "read&224==want, timeout>5"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
