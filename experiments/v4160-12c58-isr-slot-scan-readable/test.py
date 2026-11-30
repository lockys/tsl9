import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P76 = PROV + 76; P76FN = 0x50076
C82D2 = 0x82d2
H_B = 0x12d0e; H_C = 0x12d4c; H_A = 0x12d78
TABLE = 0x2000C038   # auipc(0x12c6e) + 970
BUF = SP - 80 + 8
PADDR = {P76: P76FN}
STOPS = {P76FN, C82D2, H_B, H_C, H_A, DONE}


def drive(entry, r82):
    mem = dict(PADDR)
    for i, b in enumerate(entry):
        mem[TABLE + i] = b & 0xff   # slot 0; other slots left zero (empty)
    ev = []
    pc, regs = 0x12c58, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=4000, csr={})
        if pc == DONE:
            return ev, mem
        if pc == P76FN:
            dst, src, n = r["a0"], r["a1"], r["a2"]
            ev.append(("p76", dst, src, n))
            for i in range(n):
                mem[(dst + i) & M] = mem.get((src + i) & M, 0)
            regs = dict(r, a0=dst); pc = r["ra"]
        elif pc == C82D2:
            ev.append(("82d2", r["a0"])); regs = dict(r, a0=r82); pc = r["ra"]
        elif pc in (H_B, H_C, H_A):
            ev.append({H_B: "handlerB", H_C: "handlerC", H_A: "handlerA"}[pc]); return ev, mem


random.seed(0x12c58 & 0xffff)
n = 0
for _ in range(10000):
    # entry[0..1]=hw (nonzero so slot is non-empty), [2..5] magic/selector
    hw = random.choice([1, random.randrange(2, 0x10000)])
    b2 = random.choice([4, random.randrange(256)])
    b3 = random.choice([181, random.randrange(256)])
    b4 = random.choice([98, random.randrange(256)])
    b5 = random.choice([0, 90, random.randrange(256)])
    entry = [hw & 0xff, (hw >> 8) & 0xff, b2, b3, b4, b5] + [random.randrange(256) for _ in range(6)]
    if hw == 0:
        continue
    r82 = random.choice([0, random.randrange(1, 1 << 32)])
    ev, mem = drive(entry, r82)

    # the scan copies slot0 to buf, clears slot0, validates via 0x82d2
    assert ev[0] == ("p76", BUF, TABLE, 12), ev[0]
    assert (mem.get(TABLE, 0) | (mem.get(TABLE + 1, 0) << 8)) == 0, "slot id not cleared"
    assert ev[1] == ("82d2", BUF), ev[1]

    if r82 != 0:
        # invalid -> skip; remaining 31 slots empty -> returns, no handler
        assert len(ev) == 2, ev
    else:
        if hw != 1:
            assert ev[2] == "handlerA", ev
        elif b2 == 4 and b3 == 181 and b4 == 98:
            if b5 == 0:
                assert ev[2] == "handlerB", ev
            elif b5 == 90:
                assert ev[2] == "handlerC", ev
            else:
                assert len(ev) == 2, ev   # magic ok but selector unknown -> skip
        else:
            assert len(ev) == 2, ev       # hw==1 but magic mismatch -> skip
    n += 1

res = {"cases": n,
       "scan": "32 slots (0x2000C038, stride 12); non-empty slot: csrc; provider+76(buf, slot, 12); clear slot; csrs; 0x82D2(buf)",
       "decode": "if 0x82D2==0: hw!=1 -> handlerA(0x12D78); hw==1 && [2,3,4]==(4,181,98): [5]==0->handlerB(0x12D0E), 90->handlerC(0x12D4C), else skip"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
