import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
C82A8 = 0x82a8; C17CB2 = 0x17cb2; C17C4E = 0x17c4e; C90B0 = 0x90b0
GATE1 = 0x2000C932   # auipc(0x17cfe) - 972
GATE2 = 0x2000C944   # auipc(0x17e0e) - 1226
SELF = 0x17CF4       # auipc(0x17f6a) - 630
STOPS = {C82A8, C17CB2, C17C4E, C90B0, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


# the 4-field extraction shared by both frames (w4=frame[0:4], w8=frame[4:8], w12=frame[8:12])
def fields(w4, w8, w12):
    f1 = (((w8 & 0x7F) << 5) | (w4 >> 27)) & M
    f2 = (w8 >> 8) & 0xFFF
    f3 = (w8 >> 20) & M
    f4 = w12 & 0xFFF
    return [f1, f2, f3, f4]


# constant (a3=mask_hi, a4=mask_lo) per comparator call, frame A then frame B
CONSTS = [(4, 8), (128, 64), (0x4000, 0x8000), (1024, 0x800),
          (1, 2), (32, 16), (0x1000, 0x2000), (256, 512)]


def drive(fa, fb):
    mem = {GATE1: 1, GATE2: 1}
    frames = {16: fa, 17: fb}
    ev = []
    pc, regs = 0x17cf4, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000)
        if pc == DONE:
            return ev
        if pc == C82A8:
            cmd = r["a1"]; dst = r["a2"]
            fr = frames[cmd]
            for i, b in enumerate(fr):
                mem[(dst + i) & M] = b
            ev.append(("82a8", cmd)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C17CB2:
            ev.append(("cb2", r["a3"], r["a4"], r["a6"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C17C4E:
            ev.append(("17c4e",)); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C90B0:
            ev.append(("90b0", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x17cf4 & 0xffff)
n = 0
for _ in range(5000):
    fa = [random.randrange(256) for _ in range(16)]
    fb = [random.randrange(256) for _ in range(16)]
    ev = drive(fa, fb)

    def w(fr, off):
        return sum(fr[off + i] << (8 * i) for i in range(4)) & M
    fa_fields = fields(w(fa, 0), w(fa, 4), w(fa, 8))
    fb_fields = fields(w(fb, 0), w(fb, 4), w(fb, 8))

    exp = [("82a8", 16)]
    for i in range(4):
        exp.append(("cb2", CONSTS[i][0], CONSTS[i][1], fa_fields[i]))
    exp.append(("82a8", 17))
    for i in range(4):
        exp.append(("cb2", CONSTS[4 + i][0], CONSTS[4 + i][1], fb_fields[i]))
    exp.append(("17c4e",))
    exp.append(("90b0", SELF))
    assert ev == exp, (ev, exp)
    n += 1

res = {"cases": n,
       "decode": "0x82A8(cmd16)->4x comparator; 0x82A8(cmd17)->4x comparator; 0x17C4E send; 0x90B0(self) arm",
       "fields": "f1=((w8&0x7F)<<5)|(w4>>27); f2=(w8>>8)&0xFFF; f3=w8>>20; f4=w12&0xFFF",
       "gates": "0x2000C932 (frame1), 0x2000C944 (frame2)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
