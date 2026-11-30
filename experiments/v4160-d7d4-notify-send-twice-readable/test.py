import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
A82A8 = 0x82a8; A12A08 = 0x12a08


def run_d7d4(flag, slot):
    mem = {}
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": flag}
    stops = {A82A8, A12A08, DONE}
    pc = 0xd7d4
    sends = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=1000)
        guard += 1; assert guard < 15
        if pc == DONE:
            break
        if pc == A82A8:
            assert regs["a0"] & M == 1 and regs["a1"] & M == 8
            dst = regs["a2"] & M
            for i, b in enumerate(slot):
                mem[(dst + i) & M] = b & 0xff
            regs["a0"] = 0; pc = regs["ra"]
        elif pc == A12A08:
            buf = regs["a0"] & M
            sends.append([mem.get((buf + i) & M, 0) for i in range(12)])
            regs["a0"] = 0; pc = regs["ra"]
        else:
            raise AssertionError(hex(pc))
    return sends


random.seed(0xd7d4)
n = 0
for _ in range(30000):
    flag = random.choice([0, 1, random.randrange(256)])
    slot = [random.randrange(256) for _ in range(12)]
    if random.random() < 0.3:
        slot[2] = 0
    sends = run_d7d4(flag, slot)
    if slot[2] == 0:
        assert sends == []
    else:
        exp = list(slot)
        exp[3] = (slot[3] | (2 if flag == 0 else 1)) & 0xff
        assert sends == [exp, exp], (flag, slot, sends, exp)
    n += 1

res = {"cases": n,
       "0xD7D4": "slot_copy(1,8,buf); if buf[2]==0 ret; buf[3]|=(flag==0?2:1); send(buf); send(buf)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
