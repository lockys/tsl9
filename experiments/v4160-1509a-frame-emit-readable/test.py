import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
EMIT = 0x82a8; RET = 0x14da2
FRAMEP = 0x20060000
UNCOND = {258: (0x15068, 0), 306: (0x15096, 1), 658: (0x15114, 3), 692: (0x15126, 4),
          947: (0x151b6, 8), 978: (0x1521c, 11), 991: (0x1525c, 12), 1001: (0x1522e, 13),
          1657: (0x152ba, 18)}
# conditional on frame[3]&3: type -> (entry, {m: outcome}); outcome is ("emit",code) / ("ret",) / ("proc",)
COND = {
    850:  (0x14f30, {0: ("emit", 6), 1: ("emit", 7), 2: ("ret",), 3: ("ret",)}),
}
STOPS = {EMIT, RET, DONE}


def drive(entry, frame_type, frame3):
    mem = {FRAMEP: frame_type & 0xff, FRAMEP + 1: (frame_type >> 8) & 0xff, FRAMEP + 3: frame3}
    for i in range(4):
        mem[SP + 12 + i] = (DONE >> (8 * i)) & 0xff
    pc, r, _ = run(entry, {"sp": SP, "gp": GP, "ra": DONE, "s0": FRAMEP, "a5": frame_type},
                   mem, stops=STOPS, limit=400)
    if pc == EMIT:
        return ("emit", r["a0"], r["a1"], r["a2"] - FRAMEP)
    return ("ret",) if pc == RET else ("other", hex(pc))


random.seed(150900)
n = 0
for _ in range(20000):
    for ft, (entry, code) in UNCOND.items():
        got = drive(entry, ft, random.randrange(256))
        assert got == ("emit", 0, code, 0), (ft, got)
    for ft, (entry, cm) in COND.items():
        b = random.randrange(256)
        got = drive(entry, ft, b)
        oc = cm[b & 3]
        if oc[0] == "emit":
            assert got == ("emit", 0, oc[1], 0), (ft, b, got)
        elif oc == ("ret",):
            assert got == ("ret",), (ft, b, got)
        else:  # ("proc",): tail-calls a processor, returns to ra (DONE)
            assert got == ("other", hex(DONE)), (ft, b, got)
    n += 1
res = {"cases": n, "unconditional": {str(k): v[1] for k, v in UNCOND.items()},
       "conditional": {str(k): v[1] for k, v in COND.items()}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
