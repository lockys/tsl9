import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P92 = PROV + 92; P92FN = 0x50092
FN = 0x6000   # completion callback pointer value stored at 0x2000C7A4
A_ID  = 0x2000C7A0   # id byte (provider +92 arg)
A_CB  = 0x2000C7A4   # completion callback pointer (word); zeroed before call
A_F8  = 0x2000C7A8   # flag byte -> 0
A_F9  = 0x2000C7A9   # flag byte -> 0
PADDR = {P92: P92FN}
STOPS = {P92FN, FN, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def drive(handle, idb, cb, f8, f9):
    mem = dict(PADDR)
    mem[A_ID] = idb & 0xff
    wr(mem, A_CB, cb)
    mem[A_F8] = f8 & 0xff
    mem[A_F9] = f9 & 0xff
    ev = []
    pc, regs = 0x173ee, {"sp": SP, "gp": GP, "ra": DONE, "a0": handle}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret",), ev, mem
        if pc == FN:
            ev.append(("fn", r["a0"])); return ("tailfn",), ev, mem
        if pc == P92FN:
            ev.append(("p92", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x173ee & 0xffff)
n = 0
for _ in range(20000):
    handle = random.randrange(1 << 32)
    idb = random.randrange(256)
    cb = random.choice([0, FN])
    f8 = random.randrange(1, 256)
    f9 = random.randrange(1, 256)
    end, ev, mem = drive(handle, idb, cb, f8, f9)

    assert ev[0] == ("p92", idb, 2), ev
    assert mem.get(A_F8, 0xff) == 0 and mem.get(A_F9, 0xff) == 0, (mem.get(A_F8), mem.get(A_F9))
    if cb != 0:
        assert end == ("tailfn",) and ev == [("p92", idb, 2), ("fn", handle)], (end, ev)
        assert rw(mem, A_CB) == 0, hex(rw(mem, A_CB))   # callback cleared before call
    else:
        assert end == ("ret",) and ev == [("p92", idb, 2)], (end, ev)
    n += 1

res = {"cases": n,
       "seq": "prov92([0x2000C7A0],2); [0x2000C7A8]=0; [0x2000C7A9]=0; cb=[0x2000C7A4]; if cb: [0x2000C7A4]=0; tailcall cb(handle)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
