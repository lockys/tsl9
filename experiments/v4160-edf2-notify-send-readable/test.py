import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
BF8C = 0x2000BF8C
A82A8 = 0x82a8
A12A08 = 0x12a08


def run_edf2(slot_bytes, bf8c):
    mem = {BF8C & M: bf8c & 0xff}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    stops = {A82A8, A12A08, DONE}
    pc = 0xedf2
    sent = [None]
    dst_seen = [None]
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            break
        if pc == A82A8:
            # slot_copy(dir=a0, idx=a1, buf=a2); write slot bytes into the dst buffer
            assert regs["a0"] & M == 1 and regs["a1"] & M == 9
            dst = regs["a2"] & M
            dst_seen[0] = dst
            for i, bb in enumerate(slot_bytes):
                mem[(dst + i) & M] = bb & 0xff
            regs["a0"] = 0; pc = regs["ra"]
        elif pc == A12A08:
            buf = regs["a0"] & M
            sent[0] = [mem.get((buf + i) & M, 0) for i in range(12)]
            break
        else:
            raise AssertionError(hex(pc))
    return sent[0], mem.get(BF8C & M, 0)


random.seed(0xedf2)
n = 0
for _ in range(20000):
    slot = [random.randrange(256) for _ in range(12)]
    bf8c = random.randrange(256)
    sent, bf8c_new = run_edf2(slot, bf8c)
    seq = (bf8c ^ 1) & 1
    exp = list(slot)
    exp[3] = (slot[3] & ~4) | (seq << 2)
    assert sent == exp, (slot, bf8c, sent, exp)
    assert bf8c_new == ((bf8c ^ 1) & 0xff)
    n += 1

res = {"cases": n,
       "0xEDF2": "slot_copy_82a8(1,9,buf); [0x2000BF8C]^=1; buf[3]=(buf[3]&~4)|((seq&1)<<2); send_12a08(buf)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
