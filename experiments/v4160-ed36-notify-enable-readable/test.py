import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP84 = GP + 84
GP264 = GP + 264
CONN = 0x20005000
ABD5A = 0xbd5a; A82A8 = 0x82a8; A12A08 = 0x12a08


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def run_ed36(sub, conn8, g264, slot_bytes):
    mem = {}
    wr(mem, GP84, CONN)
    mem[(CONN + 8) & M] = conn8 & 0xff
    mem[GP264 & M] = g264 & 0xff
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": sub}
    stops = {ABD5A, A82A8, A12A08, DONE}
    pc = 0xed36
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            break
        if pc == ABD5A:
            events.append(("bd5a", regs["a0"] & M)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A82A8:
            assert regs["a0"] & M == 1 and regs["a1"] & M == 9
            dst = regs["a2"] & M
            for i, bb in enumerate(slot_bytes):
                mem[(dst + i) & M] = bb & 0xff
            events.append(("copy",)); regs["a0"] = 0; pc = regs["ra"]
        elif pc == A12A08:
            buf = regs["a0"] & M
            events.append(("send", [mem.get((buf + i) & M, 0) for i in range(12)]))
            regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    return events, mem.get(GP264 & M, 0)


def model(sub, conn8, g264, slot_bytes):
    g264 &= 0xff; s = sub & 0xff
    if (conn8 & 64) == 0:
        return [], g264
    if g264 == s:
        return [], g264
    events = []
    transition = (g264 == 1 and sub == 0) or (g264 == 0 and sub == 1)
    if transition:
        events.append(("bd5a", 1 if sub != 0 else 0))
        events.append(("copy",))
        buf = list(slot_bytes)
        buf[3] = (buf[3] & ~4) | ((sub & 1) << 2)
        if buf[2] != 0:
            events.append(("send", buf))
    return events, s


random.seed(0xed36)
n = 0
for _ in range(40000):
    sub = random.choice([0, 1, 2, random.randrange(256)])
    conn8 = random.randrange(256)
    g264 = random.choice([0, 1, 2, random.randrange(256)])
    slot = [random.randrange(256) for _ in range(12)]
    if random.random() < 0.3:
        slot[2] = 0   # exercise the no-send branch
    got = run_ed36(sub, conn8, g264, slot)
    exp = model(sub, conn8, g264, slot)
    assert got == exp, (sub, conn8, g264, slot, got, exp)
    n += 1

res = {"cases": n,
       "0xED36": "if !(conn[8]&64) ret; if gp[264]==sub ret; on 0<->1 transition: 0xBD5A(sub?1:0), "
                 "slot_copy(1,9,buf), buf[3] bit2=sub&1, if buf[2] send_12a08(buf); gp[264]=sub"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
