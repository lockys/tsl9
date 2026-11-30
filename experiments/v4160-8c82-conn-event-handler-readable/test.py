import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
GP140 = GP + 140; GP145 = GP + 145; GP146 = GP + 146
GP150 = GP + 150; GP154 = GP + 154
PROV = 0x40000
P88 = PROV + 88; P340 = PROV + 340; P372 = PROV + 372
S88 = 0xC0088; S340 = 0xC0340; S372 = 0xC0372; A8B6E = 0x8b6e
HANDLE = 0x55AA1234
FREE = 0xFFFE
BEACON_PTR = 0x19dec   # auipc a2,0x11 @0x8db4 (+56)

EXPECT_REC = [0x02, 0x01, 0x06, 0x10, 0xFF, 0x54, 0x45, None, None, 0xBF,
              0xAA, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF,
              0x05, 0x09, 0x54, 0x53, 0x4C, 0x39]  # 26 bytes; [7]=gp140,[8]=gp145


def wr(mem, a, v, n=4):
    for i in range(n):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def setup(gp140, gp145, gp146, gp150, gp154):
    mem = {}
    wr(mem, P88, S88); wr(mem, P340, S340); wr(mem, P372, S372)
    mem[GP140 & M] = gp140 & 0xff
    mem[GP145 & M] = gp145 & 0xff
    mem[GP146 & M] = gp146 & 0xff
    wr(mem, GP150, gp150, 2); wr(mem, GP154, gp154, 2)
    return mem


def run_8c82(ev, gp140, gp145, gp146, gp150, gp154):
    mem = setup(gp140, gp145, gp146, gp150, gp154)
    regs = {"sp": SP, "gp": GP, "ra": DONE, "a0": HANDLE, "a1": ev}
    stops = {S88, S340, S372, A8B6E, DONE}
    pc = 0x8c82
    events = []
    rec = None
    guard = 0
    while True:
        pc, regs, _ = run(pc, regs, mem, stops=stops, limit=6000)
        guard += 1
        assert guard < 40
        if pc == DONE:
            break
        if pc == S88:
            events.append(("p88", regs["a0"] & M, regs["a1"] & M, regs["a2"] & M))
        elif pc == S340:
            events.append(("p340", regs["a0"] & M, regs["a1"] & M))
        elif pc == S372:
            a2 = regs["a2"] & M
            events.append(("p372", regs["a0"] & M, regs["a1"] & M, a2))
            if (regs["a1"] & M) == 26:
                rec = [mem.get((a2 + i) & M, 0) for i in range(26)]
        elif pc == A8B6E:
            events.append(("8b6e", regs["a0"] & M))
        else:
            raise AssertionError(hex(pc))
        regs["a0"] = 0
        pc = regs["ra"]
    return regs_ret(regs), events, rec, mem.get(GP140 & M, 0)


def regs_ret(regs):
    return regs["a0"] & M


def model(ev, gp140, gp145, gp146, gp150, gp154):
    events = []
    rec = None
    gp140_out = gp140 & 0xff
    ret = 0
    if ev & 1:
        events.append(("8b6e", 0)); events.append(("p88", HANDLE, 2, 2)); ret = ev ^ 1
    elif ev & 2:
        rec = list(EXPECT_REC); rec[7] = gp140 & 0xff; rec[8] = gp145 & 0xff
        gp140_out = (gp140 + 1) & 0xff
        events.append(("p372", 774, 26, SP - 48 + 4))
        events.append(("p340", 3, 40)); events.append(("p340", 4, 40))
        events.append(("p88", HANDLE, 4, 2)); ret = ev ^ 2
    elif ev & 4:
        a2 = 800 if (gp146 & 0xff) == 0 else 3200
        events.append(("8b6e", 1)); events.append(("p88", HANDLE, 8, a2)); ret = ev ^ 4
    elif ev & 8:
        events.append(("8b6e", 0)); events.append(("p88", HANDLE, 16, 2)); ret = ev ^ 8
    elif ev & 16:
        events.append(("p372", 774, 13, BEACON_PTR))
        events.append(("p340", 3, 160)); events.append(("p340", 4, 160))
        events.append(("p88", HANDLE, 32, 2)); ret = ev ^ 16
    elif ev & 32:
        if gp150 == FREE or gp154 == FREE:
            events.append(("8b6e", 1))
        ret = ev ^ 32
    else:
        ret = 0
    return ret, events, rec, gp140_out


random.seed(0x8c82)
n = 0
for _ in range(15000):
    ev = random.randrange(0, 128)
    gp140 = random.randrange(256); gp145 = random.randrange(256)
    gp146 = random.choice([0, random.randrange(1, 256)])
    gp150 = random.choice([FREE, random.randrange(0x10000)])
    gp154 = random.choice([FREE, random.randrange(0x10000)])
    gr, ge, grec, g140 = run_8c82(ev, gp140, gp145, gp146, gp150, gp154)
    er, ee, erec, e140 = model(ev, gp140, gp145, gp146, gp150, gp154)
    assert gr == er, ("ret", ev, hex(gr), hex(er))
    assert ge == ee, ("ev", ev, ge, ee)
    assert grec == erec, ("rec", ev, grec, erec)
    assert g140 == e140, ("gp140", ev, g140, e140)
    n += 1

res = {"cases": n,
       "0x8C82": "connection/adv event handler: processes lowest set bit of a1 (handle=a0); "
                 "bit0:8B6E(0)+p88(h,2,2)^1; bit1:build26 beacon+p372(774,26)+p340(3,40)+p340(4,40)+"
                 "p88(h,4,2)^2; bit2:8B6E(1)+p88(h,8, gp146?3200:800)^4; bit3:8B6E(0)+p88(h,16,2)^8; "
                 "bit4:p372(774,13,@0x19dec)+p340(3,160)+p340(4,160)+p88(h,32,2)^16; "
                 "bit5:if gp150|gp154==0xFFFE 8B6E(1), ^32; none->0; returns a1 with handled bit cleared"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
