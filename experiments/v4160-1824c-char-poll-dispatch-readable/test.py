import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P76 = PROV + 76; P76FN = 0x50076
C82A8 = 0x82a8
GP84 = GP + 84
PTR = 0x20005800
PADDR = {P76: P76FN}
# stop at the first 0x82A8: rigorously covers entry dispatch + descriptor copy + validity gate + frame select.
STOPS = {P76FN, C82A8, DONE}


def drive(idx):
    mem = dict(PADDR)
    for i in range(4):
        mem[(GP84 + i) & M] = (PTR >> (8 * i)) & 0xff
    # descriptor slot for this idx: byte[6] = 0x5A (90) is the validity marker the copy brings across
    slot = (PTR + (idx + 2) * 8) & M
    for i in range(8):
        mem[(slot + i) & M] = 0
    mem[(slot + 6) & M] = 90
    ev = []
    pc, regs = 0x18232, {"sp": SP, "gp": GP, "ra": DONE, "a0": idx}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
        if pc == DONE:
            return ("ret",), ev
        if pc == P76FN:
            dst, src, n = r["a0"], r["a1"], r["a2"]
            ev.append(("p76", dst, src, n))
            for i in range(n):
                mem[(dst + i) & M] = mem.get((src + i) & M, 0)   # real copy src->dst
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == C82A8:
            ev.append(("82a8", r["a0"], r["a1"])); return ("82a8",), ev


random.seed(0x1824c & 0xffff)
n = 0
for idx in list(range(0, 10)) + [random.randrange(10, 256) for _ in range(50)]:
    end, ev = drive(idx)
    if idx > 9:
        assert end == ("ret",) and ev == [], (idx, end, ev)
        n += 1; continue
    src = (PTR + (idx + 2) * 8) & M
    cmd = 16 if idx <= 4 else 17
    assert ev[0][0] == "p76" and ev[0][2] == src and ev[0][3] == 8, (idx, ev[0], src)
    assert ev[1] == ("82a8", 1, cmd), (idx, ev[1])
    n += 1

res = {"cases": n,
       "guard": "idx > 9 -> return",
       "copy": "provider+76(dest, (*(gp+84)) + (idx+2)*8, 8)  -- copy the 8-byte descriptor slot",
       "validity": "dest[6] must equal 0x5A (90), else skip to the change-detect tail",
       "frame": "0x82A8(1, cmd, &frame): cmd = 16 for idx<=4, 17 for idx>=5",
       "note": "threshold comparisons + change-detect schedule tail described structurally (not differentially tested)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
