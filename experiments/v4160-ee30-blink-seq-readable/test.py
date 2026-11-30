import random, json, pathlib, sys, re, struct
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; CFG = 0x20500000; S = 0x2000bf84; PID = 0x20600000; BUSY = 0x20600010; FILL = 0x4c000
TBL = 0x20700000
IMG = (here.parents[1] / 'firmware-downloads/legacy-options-2026-10-20/BINs/ID-2966-V4.1.60-decoded.bin').read_bytes()
TOG, BD50, BD46, TMR, CAN = 0xedf2, 0xbd50, 0xbd46, 0x9124, 0x90b0
STOPS = {TOG, BD50, BD46, TMR, CAN, FILL}

# ROM tables vs the arrays written in blink_seq.c
src = (here / "blink_seq.c").read_text()
for name, addr, n in (("BS_TABLE_1", 0x1a430, 18), ("BS_TABLE_2", 0x1a454, 18), ("BS_TABLE_3", 0x1a478, 54)):
    body = re.search(r"const uint16_t " + name + r"\[\d+\] = \{([^}]*)\}", src)[1]
    assert [int(x) for x in body.split(",")] == list(struct.unpack_from("<%dH" % n, IMG, addr - 0x8000)), name


def g(m, a, k=1):
    return sum(m.get(a + j, 0) << (8 * j) for j in range(k))


def put(m, a, v, k):
    for j in range(k):
        m[a + j] = (v >> (8 * j)) & 0xff


def drive(pc, regs, mem):
    evs = []
    while True:
        pc, r, _ = run(pc, regs, mem, stops={DONE, *STOPS}, limit=3000)
        if pc == DONE:
            return evs, r
        a = [r[x] for x in ("a0", "a1", "a2", "a3")]
        ret = 0x5a5a
        if pc == TOG: evs.append(("tog",))
        elif pc == BD50: ret = PID
        elif pc == BD46: ret = BUSY
        elif pc == TMR: evs.append(("timer", *a))
        elif pc == CAN: evs.append(("cancel", a[0]))
        else: evs.append(("fill", a[0], a[1], a[2]))
        regs = dict(r, a0=ret)
        pc = r["ra"]


random.seed(59)
n = 0
kinds = set()
for _ in range(120000):
    mem = {0x40048: FILL & 255, 0x40049: (FILL >> 8) & 255, 0x4004a: 4, 0x4004b: 0}
    put(mem, GP + 84, CFG, 4)
    for i in range(8):
        mem[CFG + i] = random.randrange(256)
    tbl = [random.randrange(1, 60000) for _ in range(8)]
    for i, v in enumerate(tbl):
        put(mem, TBL + 2 * i, v, 2)
    st = {"idx": random.choice([0, 1, 3, 7, 8, 9]), "cnt": random.choice([0, 4, 8]), "tab": TBL,
          "lvl": random.choice([0, 1]), "fast": random.choice([0, 1, 5]), "rem": random.choice([0, 1, 2, 3, 200]), "pad": random.randrange(256)}
    put(mem, S, st["idx"], 2); put(mem, S + 2, st["cnt"], 2); put(mem, S + 4, TBL, 4)
    mem[S + 8], mem[S + 9], mem[S + 10], mem[S + 11] = st["lvl"], st["fast"], st["rem"], st["pad"]
    pid = random.choice([0, 0, 1, 2, 3])
    busy = random.choice([0, 1])
    bf96 = random.randrange(256)
    mem[PID], mem[BUSY], mem[0x2000bf96] = pid, busy, bf96
    kind = random.choice(["step", "step", "stop", "pulse", "pulse", "level", "play", "play", "pulses", "free", "clear", "c96"])
    kinds.add(kind)
    a0 = random.choice([0, 0, 1, 2, 3, 255, 7])
    a1 = random.choice([0, 1, 9])
    c3 = mem[CFG + 3]
    exp = []
    ret = None

    def stop():
        global pid
        if not pid:
            return 0
        pid = 0
        st["idx"] = st["cnt"] = 0
        exp.append(("cancel", 0xee30))
        st["lvl"] = 1
        exp.append(("tog",))
        return 1

    if kind == "step":
        entry = 0xee30
        exp.append(("tog",))
        if st["idx"] >= st["cnt"]:
            st["cnt"] = 0
            pid = 0
        else:
            exp.append(("timer", 0xee30, 0, tbl[st["idx"]], 0))
        st["idx"] += 1
    elif kind == "stop":
        entry = 0xee9a
        ret = stop()
    elif kind == "pulse":
        entry = 0xeee0
        if a0:
            busy = 0
        else:
            st["lvl"] = 0
            w = 11 if st["fast"] else 50
            exp += [("tog",), ("timer", 0xedf2, 0, w, 0)]
            st["rem"] = (st["rem"] - 1) & 255
            exp.append(("timer", 0xeee0, 0, 100 if st["fast"] else 200, 0) if st["rem"] else ("timer", 0xeee0, 0, w, 1))
    elif kind == "level":
        entry = 0xef6c
        ret = st["lvl"]
    elif kind == "play":
        entry = 0xef76
        if not stop():
            pid = (a0 + 1) & 255
            if pid in (1, 2, 3):
                st["tab"] = {1: 0x1a430, 2: 0x1a454, 3: 0x1a478}[pid]
                st["cnt"] = 53 if pid == 3 else 17
                st["idx"] = 0
                st["lvl"] = 0
                exp.append(("timer", 0xee30, 0, 20, 0))
    elif kind == "pulses":
        entry = 0xf016
        st["fast"] = a1
        stop()
        st["rem"] = a0
        busy = 1
        exp.append(("timer", 0xeee0, 0, 20, 0))
    elif kind == "free":
        entry = 0xf058
        if a0:
            sel = c3 >> 6
            exp.append(("timer", 0xedf2, 1, 25 if sel == 1 else 40 if sel == 3 else 32, 0))
        else:
            exp += [("cancel", 0xedf2)]
            st["lvl"] = 1
            exp.append(("tog",))
    elif kind == "clear":
        entry = 0xf0b0
        exp.append(("fill", S, 0, 12))
    else:
        entry = 0xf0c6
        bf96 = 0
    evs, r = drive(entry, {"a0": a0, "a1": a1, "sp": 0x30000000, "gp": GP, "ra": DONE}, mem)
    assert evs == exp, (kind, evs, exp)
    if ret is not None:
        assert r["a0"] == ret, kind
    got = {"idx": g(mem, S, 2), "cnt": g(mem, S + 2, 2), "tab": g(mem, S + 4, 4), "lvl": mem[S + 8], "fast": mem[S + 9],
           "rem": mem[S + 10], "pad": mem[S + 11]}
    assert got == st, (kind, got, st)
    assert (mem[PID], mem[BUSY], mem[0x2000bf96]) == (pid, busy, bf96), kind
    n += 1
res = {"cases": n, "kinds": sorted(kinds), "rom_tables_match_c": True}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
