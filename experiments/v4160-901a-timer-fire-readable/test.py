import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
TABLE = 0x2000BE08
STRIDE = 12
CB_STUB = 0xC0CA


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def run_901a(pending, slots):
    # slots: dict idx -> (flag, cb, ctx)
    mem = {}
    for i, (flag, cb, ctx) in slots.items():
        base = TABLE + i * STRIDE
        mem[base & M] = flag & 0xff
        wr(mem, base + 4, cb)
        wr(mem, base + 8, ctx)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0x12345678, "a1": pending}
    stops = {CB_STUB, DONE}
    pc = 0x901a
    cb_event = None
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=3000)
        guard += 1
        assert guard < 10
        if pc == DONE:
            return regs["a0"] & M, cb_event, mem
        if pc == CB_STUB:
            cb_event = regs["a0"] & M     # ctx passed
            pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))


def model(pending, slots, mem_after):
    for i in range(15):
        if (pending >> i) & 1:
            flag, cb, ctx = slots[i]
            ret = (pending ^ (1 << i)) & 0xFFFF
            ev = None
            cleared = (cb != 0 and flag == 0)
            if cb != 0:
                ev = ctx & M
            return ret, ev, (i, cleared)
    return 0, None, None


random.seed(0x901a)
n = 0
for _ in range(20000):
    pending = random.randrange(0, 1 << 16)
    slots = {}
    for i in range(15):
        has = random.random() < 0.6
        cb = CB_STUB if has else 0
        flag = random.choice([0, 1, random.randrange(256)])
        ctx = random.randrange(1 << 32)
        slots[i] = (flag, cb, ctx)
    ret, ev, mem = run_901a(pending, slots)
    exp_ret, exp_ev, cleared_info = model(pending, slots, mem)
    assert ret == exp_ret, ("ret", hex(pending), hex(ret), hex(exp_ret))
    assert ev == exp_ev, ("cb", hex(pending), ev, exp_ev)
    # verify entry clearing for the fired slot
    if cleared_info is not None:
        i, cleared = cleared_info
        base = TABLE + i * STRIDE
        if cleared:
            assert rw(mem, base + 4) == 0 and rw(mem, base + 8) == 0, ("clear", i)
        else:
            # not cleared: cb/ctx unchanged (if it had a cb)
            flag, cb, ctx = slots[i]
            if cb != 0:
                assert rw(mem, base + 4) == cb and rw(mem, base + 8) == (ctx & M), ("keep", i)
    n += 1

res = {"cases": n,
       "0x901A": "timer-fire over 0x2000BE08 (stride 12, 15 entries {flag@0, cb@4, ctx@8}): "
                 "fire lowest set bit of mask; if cb!=0 and flag==0 clear cb/ctx (one-shot) then "
                 "cb(ctx); return mask^(1<<i) (16-bit); mask==0 -> 0; arg0 unused"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
