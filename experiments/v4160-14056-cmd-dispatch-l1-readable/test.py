import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
FORWARD = 0x9c4a
H168, H173, H174, HDEF = 0x14122, 0x1417a, 0x140ec, 0x140ba
# first-level handler entry addresses are the classification result
STOPS = {FORWARD, H168, H173, H174, HDEF, DONE}
FWD_OPS = {69, 82, 83, 85, 87}


def model(opcode):
    if opcode in FWD_OPS:
        return "forward"
    if opcode == 168:
        return "h168"
    if opcode == 173:
        return "h173"
    if opcode == 174:
        return "h174"
    return "default"


def drive(ident, opcode, ptr, val):
    mem = {}
    pc, regs = 0x14056, {"sp": SP, "gp": GP, "ra": DONE,
                         "a0": ident, "a1": opcode, "a2": ptr, "a3": val}
    pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=400)
    if pc == FORWARD:
        return ("forward", r["a0"], r["a1"], r["a2"], r["a3"])
    if pc == H168:
        return ("h168",)
    if pc == H173:
        return ("h173",)
    if pc == H174:
        return ("h174",)
    if pc == HDEF:
        return ("default",)
    return ("done",)


random.seed(14056)
n = 0
# exhaustively cover every opcode value, many times with random other args
for _ in range(80):
    for opcode in range(256):
        ident = random.randrange(1 << 32)
        ptr = random.randrange(1 << 32)
        val = random.randrange(1 << 32)
        got = drive(ident, opcode, ptr, val)
        exp = model(opcode)
        assert got[0] == exp, (opcode, got, exp)
        if exp == "forward":
            assert got == ("forward", ident, opcode, ptr, val), got
        n += 1
res = {"cases": n, "opcodes": 256, "forward_ops": sorted(FWD_OPS),
       "handlers": {"168": "0x14122", "173": "0x1417A", "174": "0x140EC", "default": "0x140BA"}}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
