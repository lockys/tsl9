import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CFG = 0x8077B00
P76 = 0x40000 + 76
S76 = 0xC0076
A9C0A = 0x9c0a
SRC = 0x20010000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


# --- 0x9E84 : read config ---
def run_9e84(w0, w1):
    mem = {}
    wr(mem, P76, S76)
    wr(mem, CFG, w0); wr(mem, CFG + 4, w1)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {S76, DONE}
    pc = 0x9e84
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=2000)
        guard += 1; assert guard < 10
        if pc == DONE:
            return regs["a0"] & M, regs["a1"] & M
        if pc == S76:
            dst = regs["a0"] & M; src = regs["a1"] & M; ln = regs["a2"] & M
            for i in range(ln):
                mem[(dst + i) & M] = mem.get((src + i) & M, 0)
            regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


random.seed(0x9e84)
n = 0
for _ in range(8000):
    w0 = random.randrange(1 << 32); w1 = random.randrange(1 << 32)
    assert run_9e84(w0, w1) == (w0, w1)
    n += 1


# --- 0x9E5C : write config (copy src -> page, flash_write_9c0a(CFG, page)) ---
def run_9e5c(src_bytes):
    mem = {}
    wr(mem, P76, S76)
    for i, b in enumerate(src_bytes):
        mem[(SRC + i) & M] = b & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": SRC}
    stops = {S76, A9C0A, DONE}
    pc = 0x9e5c
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1; assert guard < 10
        if pc == DONE:
            return events
        if pc == S76:
            dst = regs["a0"] & M; sr = regs["a1"] & M; ln = regs["a2"] & M
            for i in range(ln):
                mem[(dst + i) & M] = mem.get((sr + i) & M, 0)
            events.append(("copy", dst, sr, ln))
            regs["a0"] = 0; pc = regs["ra"]
        elif pc == A9C0A:
            addr = regs["a0"] & M; buf = regs["a1"] & M
            got = [mem.get((buf + i) & M, 0) for i in range(8)]
            events.append(("flash", addr, got))
            regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


for _ in range(8000):
    src = [random.randrange(256) for _ in range(8)]
    ev = run_9e5c(src)
    # one copy (page<-src,8) then flash write of those 8 bytes to CFG
    assert len(ev) == 2 and ev[0][0] == "copy" and ev[0][3] == 8
    assert ev[1][0] == "flash" and ev[1][1] == CFG and ev[1][2] == src, ev
    n += 1


# --- 0x9EA6 : verified retry writer (0x9E84 / 0x9E5C as config-model boundaries) ---
A9E84 = 0x9e84; A9E5C = 0x9e5c


def run_9ea6(val, w0, w1, write_effective):
    cfg = {"w0": w0, "w1": w1}
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": val}
    stops = {A9E84, A9E5C, DONE}
    pc = 0x9ea6
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1; assert guard < 40
        if pc == DONE:
            return regs["a0"] & M, cfg
        if pc == A9E84:
            regs["a0"] = cfg["w0"]; regs["a1"] = cfg["w1"]; pc = regs["ra"]
        elif pc == A9E5C:
            src = regs["a0"] & M
            buf = [mem.get((src + i) & M, 0) for i in range(8)]
            if write_effective:
                cfg["w0"] = sum(buf[i] << (8 * i) for i in range(4)) & M
                cfg["w1"] = sum(buf[4 + i] << (8 * i) for i in range(4)) & M
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


for _ in range(8000):
    val = random.randrange(256)
    w0 = random.randrange(1 << 32); w1 = random.randrange(1 << 32)
    eff = random.random() < 0.7
    ret, cfg = run_9ea6(val, w0, w1, eff)
    init_byte = w1 & 0xFF
    if val == init_byte:
        exp = 0
    elif eff:
        exp = 0
    else:
        exp = 1
    assert ret == exp, (val, hex(w1), eff, ret, exp)
    if exp == 0 and val != init_byte and eff:
        assert (cfg["w1"] & 0xFF) == val and cfg["w0"] == w0
    n += 1

# --- 0x9EE0 : 0x9EA6(1); tail 0x99E8(0) ---
A99E8 = 0x99e8
for _ in range(2000):
    w0 = random.randrange(1 << 32); w1 = random.randrange(1 << 32)
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE}
    stops = {A9E84, A9E5C, A99E8, DONE}
    pc = 0x9ee0
    cfg = {"w0": w0, "w1": w1}
    reached_99e8 = False
    tail_arg = None
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1; assert guard < 40
        if pc == DONE:
            break
        if pc == A9E84:
            regs["a0"] = cfg["w0"]; regs["a1"] = cfg["w1"]; pc = regs["ra"]
        elif pc == A9E5C:
            src = regs["a0"] & M
            cfg["w1"] = (cfg["w1"] & ~0xFF) | mem.get((src + 4) & M, 0)
            pc = regs["ra"]
        elif pc == A99E8:
            reached_99e8 = True
            tail_arg = regs["a0"] & M
            break
    # 0x9EE0 drives config byte4 toward 1, then tail-calls 0x99E8(0)
    assert reached_99e8 and tail_arg == 0
    assert (cfg["w1"] & 0xFF) == 1
    n += 1

res = {"cases": n,
       "0x9E84": "read 8-byte config @0x8077B00 -> (word0, word1)",
       "0x9E5C": "copy 8 bytes src->page; flash_write_9c0a(0x8077B00, page)",
       "0x9EA6": "ensure config byte@4 == val, retry up to 5x with read-back; 0 ok / 1 fail",
       "0x9EE0": "0x9EA6(1); tail 0x99E8(0)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
