import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP169 = GP + 169
A9E84 = 0x9e84; A9E5C = 0x9e5c; A937E = 0x937e


def drive(entry, a0, w0, w1):
    """Run entry with 0x9E84/0x9E5C/0x937E as boundaries over a config model."""
    cfg = {"w0": w0, "w1": w1}
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0}
    stops = {A9E84, A9E5C, A937E, DONE}
    pc = entry
    events = []
    written = None
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1; assert guard < 30
        if pc == DONE:
            return events, written, mem
        if pc == A9E84:
            regs["a0"] = cfg["w0"]; regs["a1"] = cfg["w1"]; events.append("read"); pc = regs["ra"]
        elif pc == A9E5C:
            src = regs["a0"] & M
            buf = [mem.get((src + i) & M, 0) for i in range(8)]
            written = (sum(buf[i] << (8 * i) for i in range(4)) & M,
                       sum(buf[4 + i] << (8 * i) for i in range(4)) & M)
            events.append("write"); pc = regs["ra"]
        elif pc == A937E:
            events.append("validate"); pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


random.seed(0x9ef0)
n = 0
# --- 0x9EF0(sig) ---
for _ in range(10000):
    sig = random.randrange(1 << 16)
    w0 = random.randrange(1 << 32); w1 = random.randrange(1 << 32)
    events, written, _ = drive(0x9ef0, sig, w0, w1)
    assert events == ["read", "write", "validate"], events
    exp_w0 = (w0 & 0x0000FFFF) | ((sig & 0xFFFF) << 16)
    assert written == (exp_w0, w1), (hex(sig), written, hex(exp_w0))
    n += 1

# --- 0x9F12() ---
for _ in range(10000):
    w0 = random.randrange(1 << 32); w1 = random.randrange(1 << 32)
    # bias toward the normalized state sometimes
    if random.random() < 0.3:
        w0 = (w0 & ~0xFF00) | (16 << 8); w1 = w1 & ~0xFF
    events, written, mem = drive(0x9f12, 0, w0, w1)
    byte9 = (w0 >> 8) & 0xFF
    wlow = w1 & 0xFF
    do_write = not (byte9 == 16 and wlow == 0)
    exp_events = ["read"] + (["write"] if do_write else []) + ["validate"]
    assert events == exp_events, (hex(w0), hex(w1), events, exp_events)
    if do_write:
        exp_w0 = (w0 & ~0xFF00) | (16 << 8)
        exp_w1 = w1 & ~0xFF
        assert written == (exp_w0 & M, exp_w1 & M), (hex(w0), hex(w1), written)
    assert mem.get(GP169 & M, 0xAB) == 0        # gp[169] cleared
    n += 1

res = {"cases": n,
       "0x9EF0": "read cfg; word0 high half = sig; write; validate (0x937E)",
       "0x9F12": "gp[169]=0; read cfg; unless (word0 byte1==16 && word1 byte0==0) set them & write; validate"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
