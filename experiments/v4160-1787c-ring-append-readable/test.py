import random, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from rv import run, M
here = pathlib.Path(__file__).resolve().parent
GP = 0x20004000; DONE = 0xdead; SP = 0x30000000; PROV = 0x40000
P76 = PROV + 76; P76FN = 0x50076
C17666 = 0x17666
BASE = 0x2000C8AC
IDX = BASE + 1    # 0x2000C8AD  write index
STATE = BASE + 2  # 0x2000C8AE  count/state (also the guard byte)
PADDR = {P76: P76FN}
STOPS = {P76FN, C17666, DONE}


def drive(record, state, idx2):
    mem = dict(PADDR)
    mem[IDX] = idx2 & 0xff
    mem[STATE] = state & 0xff
    ev = []
    pc, regs = 0x1787c, {"sp": SP, "gp": GP, "ra": DONE, "a0": record}
    while True:
        pc, r, _ = run(pc, regs, mem, stops=STOPS, limit=200)
        if pc == DONE:
            return ("ret",), ev, mem.get(IDX, 0) & 0xff, mem.get(STATE, 0) & 0xff
        if pc == P76FN:
            ev.append(("p76", r["a0"], r["a1"], r["a2"])); regs = dict(r, a0=r["a0"]); pc = r["ra"]
        elif pc == C17666:
            ev.append(("17666", r["a0"])); return ("tail17666",), ev, mem.get(IDX, 0) & 0xff, mem.get(STATE, 0) & 0xff


random.seed(0x1787c & 0xffff)
n = 0
for _ in range(20000):
    record = random.randrange(1 << 32)
    state = random.choice([0, random.randrange(1, 16), random.randrange(16, 256)])
    idx2 = random.randrange(16)
    end, ev, new_idx, new_state = drive(record, state, idx2)

    exp_ev = []
    exp_idx, exp_state = idx2 & 0xff, state & 0xff
    if state <= 15:
        dst = BASE + 3 + 7 * idx2
        exp_ev.append(("p76", dst, record, 7))
        exp_idx = (idx2 + 1) & 15
        exp_state = (state + 1) & 0xff
    if state == 0:
        exp_ev.append(("17666", 255))
        exp_end = ("tail17666",)
    else:
        exp_end = ("ret",)
    assert ev == exp_ev and end == exp_end, (record, state, idx2, ev, exp_ev, end, exp_end)
    assert new_idx == exp_idx and new_state == exp_state, (state, idx2, new_idx, new_state, exp_idx, exp_state)
    n += 1

res = {"cases": n,
       "base": "0x2000C8AC: [+1]=write idx, [+2]=count/state, records at +3 (7 bytes each, 16 slots)",
       "body(state<=15)": "prov76(&base[3+7*idx], record, 7); idx=(idx+1)&15; state++",
       "arm(state==0)": "tailcall 0x17666(255)"}
(here / "verification.json").write_text(json.dumps(res, indent=1) + chr(10))
print(res)
