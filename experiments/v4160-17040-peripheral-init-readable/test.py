import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P72, P128, P80 = PROV + 72, PROV + 128, PROV + 80
P72FN, P128FN, P80FN = 0x50072, 0x50128, 0x50080
C9A24 = 0x9a24; C1904A = 0x1904a; C18E1C = 0x18e1c; C196C4 = 0x196c4; C1971E = 0x1971e
HANDLER = 0x16F00         # auipc(0x1705e) - 350
GP108 = GP + 108
DIV_REG = 0x4000082C      # a3(0x40001000) - 2004
DIV2_REG = 0x4000083C     # a3 - 1988
BAUD_BASE = 0x7A1200      # lui 0x7a1 + 512
PADDR = {P72: P72FN, P128: P128FN, P80: P80FN}
STOPS = {P72FN, P128FN, P80FN, C9A24, C1904A, C18E1C, C196C4, C1971E, DONE}


def wr(mem, a, v):
    for i in range(4):
        mem[(a + i) & M] = (v >> (8 * i)) & 0xff


def rh(mem, a):
    return (mem.get(a, 0) | (mem.get(a + 1, 0) << 8)) & 0xFFFF


def drive(gp108, reg_id):
    mem = dict(PADDR)
    wr(mem, GP108, gp108)
    ev = []
    pc, regs = 0x17040, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=2000)
        if pc == DONE:
            return ev, mem
        if pc == P72FN:
            ev.append(("p72", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == P128FN:
            ev.append(("p128", r["a0"])); regs = dict(r, a0=reg_id); pc = r["ra"]
        elif pc == P80FN:
            ev.append(("p80", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C9A24:
            ev.append(("9a24", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C1904A:
            ev.append(("1904a", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C18E1C:
            ev.append(("18e1c", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C196C4:
            ev.append(("196c4", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C1971E:
            ev.append(("1971e", r["a0"], r["a1"])); regs = dict(r, a0=0); pc = r["ra"]


random.seed(0x17040 & 0xffff)
n = 0
for _ in range(2000):
    gp108 = random.randrange(BAUD_BASE, 1 << 32)   # ensure divisor >= 1
    reg_id = random.randrange(256)
    ev, mem = drive(gp108, reg_id)

    tags = [e[0] for e in ev]
    assert tags == ["p72", "p128", "9a24", "9a24", "9a24", "1904a", "1904a", "18e1c",
                    "9a24", "9a24", "9a24", "9a24", "9a24", "196c4", "1971e", "p80"], tags
    assert ev[0] == ("p72", GP + 360, 0, 3), ev[0]
    assert ev[1] == ("p128", HANDLER), ev[1]
    assert ev[2] == ("9a24", 0x40010C00, 256, 24), ev[2]
    assert ev[3] == ("9a24", 0x40011000, 64, 72), ev[3]
    assert ev[4] == ("9a24", 0x40011000, 128, 72), ev[4]
    assert ev[5] == ("1904a", 2, 6), ev[5]
    assert ev[6] == ("1904a", 2, 7), ev[6]
    assert ev[7][0] == "18e1c", ev[7]
    assert ev[8] == ("9a24", 0x40010800, 16, 16), ev[8]
    assert ev[9] == ("9a24", 0x40010800, 1, 16), ev[9]
    assert ev[10] == ("9a24", 0x40010800, 32, 24), ev[10]
    assert ev[11] == ("9a24", 0x40010800, 64, 72), ev[11]
    assert ev[12] == ("9a24", 0x40010800, 128, 24), ev[12]
    assert ev[13][0] == "196c4" and ev[13][1] == 0x40013000, ev[13]
    assert ev[14] == ("1971e", 0x40013000, 1), ev[14]
    assert ev[15] == ("p80", reg_id, 1), ev[15]

    # baud divisor: [0x4000082C] = (gp108 / 0x7A1200 - 1) & 0xFFFF ; [0x4000083C] = divisor >> 1
    div = ((gp108 // BAUD_BASE - 1) & 0xFFFF)
    assert rh(mem, DIV_REG) == div, (gp108, rh(mem, DIV_REG), div)
    assert rh(mem, DIV2_REG) == (div >> 1), (rh(mem, DIV2_REG), div >> 1)
    n += 1

res = {"cases": n,
       "init": "fill gp[360..362]; gp[363]=prov128(&0x16F00); 7x 0x9A24 memsets; 2x 0x1904A; 0x18E1C; 0x196C4(0x40013000); 0x1971E; prov80(gp[363],1)",
       "baud": "[0x4000082C] = gp[108]/0x7A1200 - 1 (16-bit); [0x4000083C] = that >> 1"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
