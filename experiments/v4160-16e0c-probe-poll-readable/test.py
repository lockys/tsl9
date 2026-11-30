import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
IO = 0x16896; TIMER = 0x81b0; READ = 0x16994
REG_A = 0x40010814; REG_B = 0x40010810
STOPS = {IO, TIMER, READ, DONE}
M32 = 0xffffffff


def rdw(mem, a):
    return sum(mem.get(a + i, 0) << (8 * i) for i in range(4))


def drive(which, timers, reads):
    mem = {}
    for i in range(4):
        mem[SP + 28 + i] = (DONE >> (8 * i)) & 0xff
    it_t = iter(timers); it_r = iter(reads)
    ev = []
    pc, regs = 0x16e0c, {"sp": SP, "gp": GP, "ra": DONE, "a0": which}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=2000)
        if pc == DONE:
            return r["a0"], ev, mem
        if pc == IO:
            ev.append(("io", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == TIMER:
            ev.append(("timer",)); regs = dict(r, a0=next(it_t)); pc = r["ra"]
        elif pc == READ:
            ev.append(("read", r["a0"], r["a1"])); regs = dict(r, a0=next(it_r)); pc = r["ra"]


def model(which, timers, reads):
    ev = [("io", 192)]
    it_t = iter(timers); it_r = iter(reads)
    t0 = next(it_t); ev.append(("timer",))
    while True:
        t = next(it_t); ev.append(("timer",))
        if (t - t0) & M32 > 2:
            return 1, ev
        r = next(it_r); ev.append(("read", which, 14))
        if (r & 224) == 128:
            return 0, ev


random.seed(0x16e0c & 0xffff)
n = 0
for _ in range(20000):
    which = random.randrange(1 << 32)
    t0 = random.randrange(1 << 32)
    timers = [t0]; reads = []
    for k in range(20):
        if random.random() < 0.3:
            timers.append((t0 + random.randint(3, 100)) & M32); break
        timers.append((t0 + random.randint(0, 2)) & M32)
        rd = (random.choice([128]) | (random.randrange(8) << 0)) if random.random() < 0.4 else random.randrange(1 << 32)
        reads.append(rd)
        if (rd & 224) == 128:
            break
    else:
        timers.append((t0 + 50) & M32)
    ret, ev, mem = drive(which, timers, reads)
    m_ret, m_ev = model(which, timers, reads)
    assert ret == m_ret and ev == m_ev, (which, ret, m_ret, ev[-3:], m_ev[-3:])
    assert rdw(mem, REG_B) == 17
    if which & 2:
        assert rdw(mem, REG_A) == 1
    elif which & 1:
        assert rdw(mem, REG_A) == 16
    n += 1
res = {"cases": n, "cmd": 192, "want": 128, "timeout": 2}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
