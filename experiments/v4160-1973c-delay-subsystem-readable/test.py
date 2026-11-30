import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
SYSCLK = GP + 108      # 0x2000406C
CYC = GP + 382         # 0x2000417E (byte)
CYCK = GP + 380        # 0x2000417C (halfword)
T = 0xE000F000
T_CTRL = T + 0; T_STAT = T + 4; T_RELOAD = T + 16; T_AUX = T + 20


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rw(mem, a):
    return sum(mem.get((a + i) & M, 0) << (8 * i) for i in range(4)) & M


def rh(mem, a):
    return (mem.get(a & M, 0) | (mem.get((a + 1) & M, 0) << 8)) & 0xFFFF


# --- 0x1973C : delay calibration (full, deterministic) ---
random.seed(0x1973c & 0xffff)
n1 = 0
for _ in range(20000):
    # realistic clock values plus fuzz
    freq = random.choice([8000000, 16000000, 32000000, 48000000, 64000000,
                           random.randrange(1 << 32)])
    mem = {}
    wr(mem, SYSCLK, freq)
    pc, r, _ = run(0x1973c, {"sp": SP, "gp": GP, "ra": DONE}, mem, stops={DONE}, limit=200)
    assert pc == DONE, hex(pc)
    mhz = (freq // 8000000) & 0xFF
    assert mem.get(CYC & M, 0) == mhz, (freq, mem.get(CYC & M, 0), mhz)
    assert rh(mem, CYCK) == (mhz * 1000) & 0xFFFF, (freq, rh(mem, CYCK))
    n1 += 1

# --- 0x19764 : delay_us (bounded: verify setup path; poll+stop is hardware-timed) ---
random.seed(0x19764 & 0xffff)
n2 = 0
POLL = {0x1978c, 0x1978e, 0x19790}   # the wait loop reads STATUS&1
for _ in range(20000):
    cyc = random.randrange(1, 256)
    us = random.randrange(1 << 16)
    ctrl0 = random.randrange(1 << 32)
    stat0 = random.randrange(1 << 32) & ~1   # expiry flag clear -> poll will spin
    mem = {}
    mem[CYC & M] = cyc                        # seed cycles-per-us byte
    wr(mem, T_CTRL, ctrl0)
    wr(mem, T_STAT, stat0)
    pc, r, _ = run(0x19764, {"sp": SP, "gp": GP, "ra": DONE, "a0": us},
                   mem, stops={DONE} | POLL, limit=400)
    # execution must reach the hardware wait loop (flag never set in static memory)
    assert pc in POLL, hex(pc)
    # setup path writes: reload = cyc*us, aux = 0, ctrl bits 0x10 and 0x21 set
    assert rw(mem, T_RELOAD) == (cyc * us) & M, (cyc, us, hex(rw(mem, T_RELOAD)))
    assert rw(mem, T_AUX) == 0
    exp_ctrl = (((ctrl0) | 0x10) | 0x21) & M
    assert rw(mem, T_CTRL) == exp_ctrl, (hex(ctrl0), hex(rw(mem, T_CTRL)), hex(exp_ctrl))
    # STATUS disable: bit0 cleared on entry
    assert (rw(mem, T_STAT) & 1) == 0
    n2 += 1

res = {"cases_1973c": n1, "cases_19764": n2,
       "0x1973C": "gp[382]=(gp[108]/8000000)&0xFF; gp[380]=(that*1000)&0xFFFF",
       "0x19764": "delay_us: [0xE000F000] timer reload=gp[382]*us, CTRL|=0x10 then 0x21, "
                  "wait STATUS&1, stop (poll+stop hardware-timed, bounded verification of setup)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
