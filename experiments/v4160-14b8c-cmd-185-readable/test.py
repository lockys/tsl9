import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
Q17B92 = 0x17b92; ARM3 = 0x13740; SENDBYTE = 0x13f66; SENDBYTE189 = 0x13f7e
COPY = PROV + 76; COPYFN = 0xe04c
T13052 = 0x13052; A12F48 = 0x12f48; P13084 = 0x13084; P12F7A = 0x12f7a
SCHED = 0x9124; A1798A = 0x1798a; CB960E = 0x960e
FRAMEP = 0x20060000; S100 = 0x20070000; S104 = 0x20071000
PADDR = {COPY: COPYFN}
STOPS = {Q17B92, ARM3, SENDBYTE, SENDBYTE189, COPYFN, T13052, A12F48,
         P13084, P12F7A, SCHED, A1798A, DONE}


def drive(ident, frame, val, q17_ret):
    mem = dict(PADDR)
    for i, b in enumerate(frame):
        mem[FRAMEP + i] = b
    mem[GP + 100] = S100; mem[GP + 104] = S104
    for i in range(4):
        mem[SP + 188 + i] = (DONE >> (8 * i)) & 0xff
    ev = []
    pc = 0x14b8c
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a1": 185, "s0": FRAMEP, "s1": ident, "s2": val}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=1500)
        if pc == DONE:
            return ev + [("done",)], mem
        if pc == Q17B92:
            ev.append(("q17b92",)); regs = dict(r, a0=q17_ret); pc = r["ra"]
        elif pc == ARM3:
            ev.append(("arm3", r["a0"], r["a1"], r["a2"])); return ev, mem
        elif pc == SENDBYTE:
            ev.append(("sendbyte", r["a0"], r["a1"], r["a2"])); return ev, mem
        elif pc == SENDBYTE189:
            ev.append(("sendbyte189", r["a0"], r["a1"])); return ev, mem
        elif pc == COPYFN:
            for j in range(r["a2"]):
                mem[r["a0"] + j] = mem.get(r["a1"] + j, 0)
            ev.append(("copy", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == T13052:
            ev.append(("t13052",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == A12F48:
            ev.append(("a12f48",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P13084:
            ev.append(("p13084",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P12F7A:
            ev.append(("p12f7a",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == SCHED:
            ev.append(("sched", r["a0"], r["a1"], r["a2"], r["a3"])); regs = dict(r, a0=1); pc = r["ra"]
        elif pc == A1798A:
            ev.append(("a1798a", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


def model(ident, frame, val, q17):
    if val <= 1:
        return [("done",)]
    f0 = frame[0]; f1 = frame[1]
    if f0 == 0:
        return [("q17b92",), ("arm3", ident, f1, 0)]
    if f0 == 1:
        ev = [("q17b92",)]
        if q17 == 0:
            return ev + [("sendbyte", ident, 185, 255)]
        if val != 258:
            return ev + [("done",)]
        if frame[257] != 90:
            return ev + [("sendbyte189", ident, 0)]
        if f1 != 0:
            ev += [("copy", S104, FRAMEP + 2, 256), ("t13052",)]
        else:
            ev += [("copy", S100, FRAMEP + 2, 256), ("a12f48",)]
        ev += [("sched", CB960E, 0, 100, 0), ("arm3", ident, f1, 0)]
        return ev
    if f0 == 2:
        ev = [("q17b92",)]
        if q17 == 0:
            return ev + [("sendbyte", ident, 185, 255)]
        if frame[2] > 35:
            return ev + [("done",)]
        return ev + [("a1798a", f1), ("sendbyte", ident, 187, 1)]
    if f0 == 3:
        ev = [("q17b92",)]
        ev += [("p13084",)] if f1 != 0 else [("p12f7a",)]
        ev += [("sched", CB960E, 0, 100, 0), ("arm3", ident, f1, 0)]
        return ev
    return [("done",)]


random.seed(185185)
n = 0
for _ in range(20000):
    ident = random.randrange(1 << 32)
    frame = [random.randrange(256) for _ in range(258)]
    if random.random() < 0.5:
        frame[257] = 90
    frame[0] = random.choice([0, 1, 2, 3, random.randrange(256)])
    val = random.choice([258, 2, 0, 1, 258, random.randrange(300)])
    q17 = 0 if random.random() < 0.4 else random.randrange(1, 1 << 32)
    ev, mem = drive(ident, frame, val, q17)
    exp = model(ident, frame, val, q17)
    assert ev == exp, (frame[0], val, q17, ev, exp)
    # verify preset save content on the accepted case-1 path
    if val > 1 and frame[0] == 1 and q17 != 0 and val == 258 and frame[257] == 90:
        dst = S104 if frame[1] != 0 else S100
        assert [mem[dst + k] for k in range(256)] == frame[2:258]
    n += 1
res = {"cases": n, "ops": "185 frame[0] 0/1/2/3"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
