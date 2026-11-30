import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C10402 = 0x10402; CF414 = 0xf414; C1040E = 0x1040e
GP84 = GP + 84; GP317 = GP + 317; GP320 = GP + 320
FPTR = 0x20006000; SPTR = 0x20006100
STOPS = {C10402, CF414, C1040E, DONE}


def s16(u):
    u &= 0xFFFF
    return u - 0x10000 if u >= 0x8000 else u


def drive(f5, f6, s7, state, r10402):
    mem = {}
    for i in range(4):
        mem[(GP84 + i) & M] = (SPTR >> (8 * i)) & 0xff
    mem[FPTR + 5] = f5 & 0xff
    mem[FPTR + 6] = f6 & 0xff
    mem[SPTR + 7] = s7 & 0xff
    mem[GP317] = state & 0xff
    ev = []
    pc, regs = 0x10440, {"sp": SP, "gp": GP, "ra": DONE, "a0": FPTR}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ev, mem.get(GP317, 0) & 0xff, s16(mem.get(GP320, 0) | (mem.get(GP320 + 1, 0) << 8))
        if pc == C10402:
            ev.append(("10402",)); regs = dict(r, a0=r10402); pc = r["ra"]
        elif pc == CF414:
            ev.append(("f414",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C1040E:
            ev.append(("1040e", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


def model(f5, f6, s7, state, r10402):
    raw = (((f6 & 63) << 8) | (f5 & 0xff))
    val = s16(raw - 0x2000)
    val_u16 = (raw - 0x2000) & 0xFFFF
    ev = []
    # pre-check gate
    if (s7 & 0x80):  # struct[7] signed < 0
        ev.append(("10402",))
        if (r10402 & M) <= 30:
            if ((val_u16 + 249) & 0xFFFF) > 498:
                ev.append(("f414",))
    st = state & 0xff

    def recheck():
        nonlocal st
        if st != 2:
            return
        if val < -900:
            st = 3; ev.append(("1040e", 173))
        elif val > 900:
            st = 3; ev.append(("1040e", 176))

    deadband = (-60 <= val <= 60)
    if deadband:
        if st == 0:
            return ev, st
        st = 0; ev.append(("1040e", 170)); recheck()
    else:
        if st == 0:
            if val < -200:
                st = 1; ev.append(("1040e", 171)); recheck()
            elif val > 200:
                st = 1; ev.append(("1040e", 174)); recheck()
            # else: no transition
        elif st == 1:
            if val < -450:
                st = 2; ev.append(("1040e", 172)); recheck()
            elif val > 450:
                st = 2; ev.append(("1040e", 175)); recheck()
            # else: no transition
        else:  # st 2 or 3
            recheck()
    return ev, st


random.seed(0x10440 & 0xffff)
n = 0
for _ in range(20000):
    f5 = random.randrange(256)
    f6 = random.randrange(256)
    s7 = random.randrange(256)
    state = random.randrange(4)
    r10402 = random.choice([0, 30, 31, random.randrange(1 << 32)])
    gev, gst, gval = drive(f5, f6, s7, state, r10402)
    eev, est = model(f5, f6, s7, state, r10402)
    assert gev == eev and gst == est, (f5, f6, s7, state, r10402, gval, gev, eev, gst, est)
    n += 1

res = {"cases": n,
       "measure": "gp[320] = (((f[6]&63)<<8)|f[5]) - 0x2000  (signed 16-bit)",
       "precheck": "if struct[7]<0 && 0x10402()<=30 && (val+249)&0xFFFF>498: 0xF414()",
       "ladder": "4-state hysteresis; deadband +/-60; thresholds +/-200(s0),+/-450(s1),+/-900(s2); codes 170-176 via 0x1040E"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
