import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P556 = PROV + 556; P92 = PROV + 92
P556FN, P92FN = 0x4022c, 0x4005c
GP363 = GP + 363
PADDR = {P556: P556FN, P92: P92FN}
STOPS = {P556FN, P92FN, DONE}
BUF = [0x00, 0x00, 0x02, 0x00, 0x04, 0x00]


def drive(idx, sel, gp363):
    mem = dict(PADDR)
    mem[GP363] = gp363
    for i in range(32):
        mem[SP - 16 + i] = 0   # zero local scratch so out-of-range reads are deterministic
    pc, r, _ = run(0x16858, {"sp": SP, "gp": GP, "ra": DONE, "a0": idx, "a1": sel},
                   mem, stops=STOPS, limit=200)
    if pc == P556FN:
        return ("p556", r["a0"], r["a1"], r["a2"])
    if pc == P92FN:
        return ("p92", r["a0"], r["a1"])
    return ("done",)


n = 0
for _ in range(20000):
    idx = random.randrange(3)
    sel = 0 if random.random() < 0.5 else random.randrange(1, 256)
    gp363 = random.randrange(256)
    got = drive(idx, sel, gp363)
    hw = BUF[idx * 2] | (BUF[idx * 2 + 1] << 8)
    if sel != 0:
        assert got == ("p556", gp363, hw, 1600), (idx, sel, got)
    else:
        assert got == ("p92", gp363, hw), (idx, sel, got)
    n += 1
res = {"cases": n, "hw": "{0,2,4}[idx]", "sel": "!=0 -> prov556(.,.,1600), else prov92"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
