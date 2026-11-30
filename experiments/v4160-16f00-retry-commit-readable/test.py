import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
CHECK = 0x16e88; COMMIT = 0x16dd4; Q9AF0 = 0x9af0; EFFECT = 0x12b24
PROV88 = PROV + 88; PROV88FN = 0x40058
C1 = GP + 361; C2 = GP + 362
PADDR = {PROV88: PROV88FN}
STOPS = {CHECK, COMMIT, Q9AF0, EFFECT, PROV88FN, DONE}


def drive(which, flags, c1, c2, check_rets):
    mem = dict(PADDR)
    mem[C1] = c1; mem[C2] = c2
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    it = iter(check_rets)
    ev = []
    pc, regs = 0x16f00, {"sp": SP, "gp": GP, "ra": DONE, "a0": which, "a1": flags}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return r["a0"], ev, mem
        if pc == CHECK:
            ev.append(("check", r["a0"])); regs = dict(r, a0=next(it)); pc = r["ra"]
        elif pc == COMMIT:
            ev.append(("commit", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == Q9AF0:
            ev.append(("9af0",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == EFFECT:
            ev.append(("effect", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == PROV88FN:
            ev.append(("prov88", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x16f00 & 0xffff)
n = 0
for _ in range(20000):
    which = random.randrange(1 << 32)
    flags = random.randrange(256)
    c1 = random.randrange(256); c2 = random.randrange(256)
    chk = [0 if random.random() < 0.5 else random.randrange(1, 256) for _ in range(2)]
    ret, ev, mem = drive(which, flags, c1, c2, list(chk))

    exp_ev = []
    if flags & 2:
        c = (c1 + 1) & 0xff
        if c > 2:
            exp_ev.append(("check", 1))
            if chk[0] == 0:
                exp_ev.append(("commit", 1))
            exp_c1 = 0
        else:
            exp_c1 = c
        exp_ret = flags ^ 2; exp_c2 = c2
        assert mem[C1] == exp_c1
    elif flags & 4:
        c = (c2 + 1) & 0xff
        if c > 2:
            exp_ev.append(("check", 2))
            if chk[0] == 0:
                exp_ev.append(("commit", 2))
            exp_c2 = 0
        else:
            exp_c2 = c
        exp_ret = flags ^ 4
        assert mem[C2] == exp_c2
    elif flags & 1:
        exp_ev.append(("check", 1))
        if chk[0] != 0:
            exp_ev.append(("prov88", which, 1, 48))
        else:
            exp_ev.append(("check", 2))
            if chk[1] != 0:
                exp_ev.append(("prov88", which, 1, 48))
            else:
                exp_ev.append(("9af0",)); exp_ev.append(("effect", 0))
        exp_ret = flags ^ 1
    else:
        exp_ret = 0
    assert ret == exp_ret and ev == exp_ev, (flags, ret, exp_ret, ev, exp_ev)
    n += 1
res = {"cases": n, "bits": "2->gp361, 4->gp362, 1->commit/send"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
