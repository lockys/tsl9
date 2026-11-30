import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
STATUS4 = 0x14cc8; COPYSEND = 0x13b4c; ACT155D0 = 0x155d0; SENDBYTE = 0x13f66
FRAMEP = 0x20060000
STOPS = {STATUS4, COPYSEND, ACT155D0, SENDBYTE, DONE}


def drive_193(ident, status_ret):
    mem = {}
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    pc = 0x1499a
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 193, "s0": FRAMEP, "s1": ident, "s2": 1}
    events = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            return events + [("done",)], mem
        if pc == STATUS4:
            events.append(("status4",)); regs = dict(r, a0=status_ret); pc = r["ra"]
        elif pc == COPYSEND:
            buf = sum(mem.get(r["a2"] + j, 0) << (8 * j) for j in range(r["a3"]))
            events.append(("copysend", r["a0"], r["a1"], r["a3"], buf)); regs = dict(r, a0=0); pc = r["ra"]


def drive_187(ident, frame0):
    mem = {}
    mem[FRAMEP] = frame0
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    pc = 0x149b0
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 187, "s0": FRAMEP, "s1": ident, "s2": 1}
    events = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=800)
        if pc == DONE:
            return events + [("done",)]
        if pc == ACT155D0:
            events.append(("act", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SENDBYTE:
            events.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return events


random.seed(193187)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    status_ret = random.randrange(1 << 32)
    ev, mem = drive_193(ident, status_ret)
    assert ev == [("status4",), ("copysend", ident, 193, 4, status_ret & 0xffffffff), ("done",)], ev

    frame0 = random.randrange(256)
    ev2 = drive_187(ident, frame0)
    assert ev2 == [("act", frame0), ("sendbyte", ident, 187, 1)], ev2
    n += 1
res = {"cases": n * 2, "op193": "0x14CC8 -> copy_and_send 193 len4", "op187": "0x155D0 -> send_byte 187 1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
