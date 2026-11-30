import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
SETFLAG = 0x13ba6; A1070A = 0x1070a; SEL6E = 0x12a6e; SELA0 = 0x12aa0
SENDBYTE = 0x13f66; FAR1491A = 0x1491a; GEN14848 = 0x14848
FILL = PROV + 72; FILLFN = 0xe048
FRAMEP = 0x20060000
PADDR = {FILL: FILLFN}
STOPS = {SETFLAG, A1070A, SEL6E, SELA0, SENDBYTE, FAR1491A, GEN14848, DONE}


def drive(ident, frame, val):
    mem = dict(PADDR)
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc = 0x14486
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 192, "s0": FRAMEP, "s1": ident, "s2": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=1000)
        if pc == DONE:
            return ev + [("done",)]
        if pc == SETFLAG:
            ev.append(("setflag", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == A1070A:
            ev.append(("1070a",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SEL6E:
            ev.append(("sel6e", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SELA0:
            ev.append(("sela0", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SENDBYTE:
            ev.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return ev
        elif pc == FAR1491A:
            ev.append(("far1491a",)); return ev
        elif pc == GEN14848:
            ev.append(("general",)); return ev


random.seed(1920147)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    frame = [random.randrange(256) for _ in range(8)]
    # bias to frame[0]=frame[1]=255 and f23 in the special set
    if random.random() < 0.7:
        frame[0] = 255; frame[1] = 255
    if random.random() < 0.6:
        f23 = random.choice([0x0000, 0x1000, 0x2000])
        frame[2] = f23 & 0xff; frame[3] = (f23 >> 8) & 0xff
    val = random.choice([0, 2, 5, random.randrange(300)])
    while val == 1:
        val = random.randrange(300)
    ev = drive(ident, frame, val)

    if frame[0] != 255 or frame[1] != 255:
        exp = [("far1491a",)]
    else:
        f23 = frame[2] | (frame[3] << 8)
        base = [("setflag", ident, 2), ("1070a",)]
        if f23 == 0:
            exp = base + [("sel6e", 0), ("sela0", 1), ("sela0", 2), ("sendbyte", ident, 188, 1)]
        elif f23 == 0x1000:
            exp = base + [("sel6e", 1), ("sela0", 0), ("sela0", 2), ("sendbyte", ident, 188, 1)]
        elif f23 == 0x2000:
            exp = base + [("sel6e", 2), ("sela0", 0), ("sela0", 1), ("sendbyte", ident, 188, 1)]
        else:
            exp = base + [("general",)]
    assert ev == exp, (frame[:4], val, ev, exp)
    n += 1
res = {"cases": n, "req": "frame[0]==frame[1]==255", "dispatch": "frame[2..3]"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
