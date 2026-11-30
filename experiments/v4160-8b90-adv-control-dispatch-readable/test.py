import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP148 = GP + 148
GP150 = GP + 150
GP154 = GP + 154
PROV = 0x40000
P380 = PROV + 380; P80 = PROV + 80; P216 = PROV + 216
S380 = 0xC0380; S80 = 0xC0080; S216 = 0xC0216
A8B6E = 0x8b6e; A13E0E = 0x13e0e
PARAM = 0x20013000


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rh(mem, a):
    return (mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)) & 0xFFFF


def setup(a0, param, gp150, gp154, h0, h4):
    mem = {}
    wr(mem, P380, S380); wr(mem, P80, S80); wr(mem, P216, S216)
    mem[GP148 & M] = h0 & 0xff          # handle for idx 0 (gp[148])
    mem[(GP148 + 4) & M] = h4 & 0xff    # handle for idx 1 (gp[152])
    wr(mem, GP150, gp150, 2); wr(mem, GP154, gp154, 2)
    mem[(PARAM + 2) & M] = param["b2"] & 0xff
    wr(mem, PARAM + 4, param["h4"], 2)
    wr(mem, PARAM + 10, param["h10"], 2)
    return mem


def run_8b90(a0, param, gp150, gp154, h0, h4):
    mem = setup(a0, param, gp150, gp154, h0, h4)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": a0, "a1": PARAM}
    stops = {S380, S80, S216, A8B6E, A13E0E, DONE}
    pc = 0x8b90
    events = []
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=5000)
        guard += 1
        assert guard < 40
        if pc == DONE:
            break
        if pc == S380:
            events.append(("p380", regs["a0"] & M, regs["a1"] & M))
        elif pc == S80:
            events.append(("p80", regs["a0"] & M, regs["a1"] & M))
        elif pc == S216:
            events.append(("p216", regs["a0"] & M, rh(mem, regs["a1"] & M), regs["a2"] & M))
        elif pc == A8B6E:
            events.append(("8b6e", regs["a0"] & M))
        elif pc == A13E0E:
            events.append(("13e0e", regs["a0"] & M, regs["a1"] & M))
        else:
            raise AssertionError(hex(pc))
        regs["a0"] = 0          # returns unused by control flow
        pc = regs["ra"]
    return events, (rh(mem, GP150), rh(mem, GP154))


def model(a0, param, gp150, gp154, h0, h4):
    events = []
    g150, g154 = gp150, gp154
    if a0 < 2 or a0 > 4:
        return events, (g150, g154)
    if a0 in (2, 3):                       # stop/remove
        if param["b2"] != 6:
            return events, (g150, g154)
        key = param["h4"]
        if g150 == key:
            idx = 0
        elif g154 == key:
            idx = 1
        else:
            return events, (g150, g154)
        if idx == 0:
            g150 = 0xFFFE
        else:
            g154 = 0xFFFE
        events.append(("8b6e", 1))
        events.append(("13e0e", param["h4"], 0))
        return events, (g150, g154)
    # a0 == 4 : start/add
    if param["b2"] != 5:
        return events, (g150, g154)
    key = param["h10"]
    if g150 == 0xFFFE:
        idx = 0
    elif g154 == 0xFFFE:
        idx = 1
    else:
        events.append(("p380", key, PARAM))
        return events, (g150, g154)
    handle = h0 if idx == 0 else h4
    if idx == 0:
        g150 = key
    else:
        g154 = key
    events.append(("p80", handle & 0xff, 4))
    events.append(("p216", key, 247, handle & 0xff))
    t = 0 if g150 == 0xFFFE else (1 if g154 == 0xFFFE else 2)
    flag = 1 if t < 2 else 0
    events.append(("8b6e", flag))
    return events, (g150, g154)


random.seed(0x8b90)
n = 0
for _ in range(15000):
    a0 = random.choice([0, 1, 2, 3, 4, 5, 6])
    keypool = [0xFFFE, 0x1111, 0x2222, random.randrange(0x10000)]
    gp150 = random.choice(keypool)
    gp154 = random.choice(keypool)
    param = {"b2": random.choice([5, 6, random.randrange(256)]),
             "h4": random.choice(keypool + [random.randrange(0x10000)]),
             "h10": random.choice(keypool + [random.randrange(0x10000)])}
    h0 = random.randrange(256); h4 = random.randrange(256)
    got_ev, got_keys = run_8b90(a0, param, gp150, gp154, h0, h4)
    exp_ev, exp_keys = model(a0, param, gp150, gp154, h0, h4)
    assert got_ev == exp_ev, ("ev", a0, param, hex(gp150), hex(gp154), got_ev, exp_ev)
    assert got_keys == exp_keys, ("keys", a0, param, got_keys, exp_keys)
    n += 1

res = {"cases": n,
       "0x8B90": "adv/scanrsp control: a0<2|>4 nop; a0 in {2,3} stop (param[2]==6, key=param[4], "
                 "find channel by key, clear key=0xFFFE, 8B6E(1), 13E0E(key,0)); a0==4 start "
                 "(param[2]==5, key=param[10], pick free channel by gp150/gp154==0xFFFE else "
                 "provider+380(key); store key, provider+80(handle,4), provider+216(key,&247,handle), "
                 "8B6E(remaining-free?1:0))"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
