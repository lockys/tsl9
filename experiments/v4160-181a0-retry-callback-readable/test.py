import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000
CB664 = 0xb664; C90B0 = 0x90b0; C18110 = 0x18110
SELF = 0x181A0   # auipc(0x181aa) - 10
STOPS = {CB664, C90B0, C18110, DONE}


def drive(r_b664):
    mem = {}
    ev = []
    pc, regs = 0x181a0, {"sp": SP, "gp": GP, "ra": DONE, "a0": 0}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret",), ev
        if pc == CB664:
            ev.append(("b664",)); regs = dict(r, a0=r_b664); pc = r["ra"]
        elif pc == C90B0:
            ev.append(("90b0", r["a0"])); regs = dict(r, a0=0); pc = r["ra"]
        elif pc == C18110:
            ev.append(("18110",)); return ("tail18110",), ev


random.seed(0x181a0 & 0xffff)
n = 0
for _ in range(20000):
    r_b664 = random.choice([0, 1, random.randrange(1 << 32)])
    end, ev = drive(r_b664)
    if r_b664 != 0:
        assert end == ("ret",) and ev == [("b664",)], (r_b664, end, ev)
    else:
        assert end == ("tail18110",) and ev == [("b664",), ("90b0", SELF), ("18110",)], (r_b664, end, ev)
    n += 1

res = {"cases": n,
       "b664!=0": "return",
       "b664==0": "0x90B0(&0x181A0) (re-arm self); tailcall 0x18110()"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
