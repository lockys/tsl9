import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
ALLOC = PROV + 112; COPY = PROV + 76; FIN = PROV + 104
SEND = 0x8a56
ALLOCFN, COPYFN, FINFN = 0xa110c, 0xc0bbc, 0xf1a0c
OBJP = 0x20040000; SRCP = 0x20060000
PADDR = {ALLOC: ALLOCFN, COPY: COPYFN, FIN: FINFN}
STOPS = {ALLOCFN, COPYFN, FINFN, SEND, DONE}


def drive(ident, channel, src_bytes, length, alloc_ret, fin_ret):
    mem = dict(PADDR)
    for i, b in enumerate(src_bytes):
        mem[SRCP + i] = b
    events = []
    pc, regs = 0x13b4c, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": ident, "a1": channel, "a2": SRCP, "a3": length}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], events, mem
        if pc == ALLOCFN:
            events.append(("alloc", r["a0"])); regs = dict(r, a0=alloc_ret); pc = r["ra"]
        elif pc == COPYFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            events.append(("copy", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == SEND:
            buf = tuple(mem.get(r["a2"] + j, 0) for j in range(r["a3"]))
            events.append(("send", r["a0"], r["a1"], r["a3"], buf)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == FINFN:
            events.append(("finalize", r["a0"])); regs = dict(r, a0=fin_ret); pc = r["ra"]


random.seed(13844)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    channel = random.randrange(1 << 32)
    length = random.randrange(1, 65)
    src = [random.randrange(256) for _ in range(length)]
    fin_ret = random.randrange(1 << 32)
    fail = random.random() < 0.25
    alloc_ret = 0 if fail else OBJP

    ret, ev, mem = drive(ident, channel, src, length, alloc_ret, fin_ret)

    if fail:
        assert ev == [("alloc", length)] and ret == 0, ev
    else:
        assert ev[0] == ("alloc", length)
        assert ev[1] == ("copy", OBJP, SRCP, length)
        assert ev[2] == ("send", ident, channel, length, tuple(src)), ev[2]
        assert ev[3] == ("finalize", OBJP)
        assert ret == fin_ret
        assert [mem[OBJP + i] for i in range(length)] == src
    n += 1
res = {"cases": n, "send": "0x8A56(id, channel, obj, len)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
