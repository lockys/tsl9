import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CED00 = 0xed00; CEBAC = 0xebac; C828C = 0x828c
GP84 = GP + 84
PTR = 0x20006400; SPTR = 0x20006500
G_EBAC = 0x2000BFBC   # auipc(0x106ce) - 1810
CTR = 0x2000BFB4      # auipc(0x106f2) - 1854  (== write target)
STOPS = {CED00, CEBAC, C828C, DONE}


# ---- 0x1069E: (ptr[10] == 0xED00(ptr,7)) ----
def drive_1069e(p10, r_ed00):
    mem = {PTR + 10: p10 & 0xff}
    ev = []
    pc, regs = 0x1069e, {"sp": SP, "gp": GP, "ra": DONE, "a0": PTR}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=100)
        if pc == DONE:
            return ev, r["a0"] & M
        if pc == CED00:
            ev.append(("ed00", r["a0"], r["a1"])); regs = dict(r, a0=r_ed00); pc = r["ra"]


# ---- 0x106C0(code): if struct[8]>=0 tail 0xEBAC(code,82,G) ----
def drive_106c0(entry, code, s8):
    mem = {}
    for i in range(4):
        mem[(GP84 + i) & M] = (SPTR >> (8 * i)) & 0xff
    mem[SPTR + 8] = s8 & 0xff
    ev = []
    pc, regs = entry, {"sp": SP, "gp": GP, "ra": DONE, "a0": code}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=100)
        if pc == DONE:
            return ("ret",), ev
        if pc == CEBAC:
            ev.append(("ebac", r["a0"], r["a1"], r["a2"])); return ("tailebac",), ev


# ---- 0x106E8: if 0x828C()==0 -> [CTR]++ ----
def drive_106e8(r828, ctr0):
    mem = {CTR: ctr0 & 0xff}
    ev = []
    pc, regs = 0x106e8, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=100)
        if pc == DONE:
            return ev, mem.get(CTR, 0) & 0xff
        if pc == C828C:
            ev.append(("828c",)); regs = dict(r, a0=r828); pc = r["ra"]


random.seed(0x1069e & 0xffff)
n = 0
for _ in range(20000):
    p10 = random.randrange(256)
    r_ed00 = random.choice([p10, random.randrange(1 << 32)])
    ev, ret = drive_1069e(p10, r_ed00)
    assert ev == [("ed00", PTR, 7)], ev
    assert ret == (1 if p10 == (r_ed00 & M) else 0), (p10, r_ed00, ret)

    s8 = random.randrange(256)
    code = random.randrange(1 << 32)
    end, ev = drive_106c0(0x106c0, code, s8)
    if s8 & 0x80:
        assert end == ("ret",) and ev == [], (s8, end, ev)
    else:
        assert end == ("tailebac",) and ev == [("ebac", code, 82, G_EBAC)], (s8, ev)
    # 0x106E0: 0x106C0(82)
    end2, ev2 = drive_106c0(0x106e0, 999, s8)
    if s8 & 0x80:
        assert ev2 == []
    else:
        assert ev2 == [("ebac", 82, 82, G_EBAC)], ev2

    r828 = random.choice([0, random.randrange(1, 1 << 32)])
    ctr0 = random.randrange(256)
    ev3, ctr1 = drive_106e8(r828, ctr0)
    assert ev3 == [("828c",)], ev3
    assert ctr1 == ((ctr0 + 1) & 0xff if r828 == 0 else ctr0 & 0xff), (r828, ctr0, ctr1)
    n += 1

res = {"cases": n,
       "0x1069E": "return (ptr[10] == 0xED00(ptr,7))",
       "0x106C0": "if struct[8]>=0: tailcall 0xEBAC(code, 82, &0x2000BFBC); else return",
       "0x106E0": "0x106C0(82)",
       "0x106E8": "if 0x828C()==0: [0x2000BFB4]++"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
